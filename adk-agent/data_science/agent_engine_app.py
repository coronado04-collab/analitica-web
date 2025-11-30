# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# mypy: disable-error-code="attr-defined,arg-type"
import copy
import datetime
import json
import logging
from typing import Any

import vertexai
from google.adk.artifacts import GcsArtifactService
from google.cloud import logging as google_cloud_logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider, export
from vertexai import agent_engines
from vertexai.preview.reasoning_engines import AdkApp

from agent import root_agent
from utils.gcs import create_bucket_if_not_exists
from utils.tracing import CloudTraceLoggingSpanExporter
from utils.typing import Feedback
from config import config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AgentEngineApp(AdkApp):
    def set_up(self) -> None:
        """Set up logging and tracing for the agent engine app."""
        super().set_up()
        logging_client = google_cloud_logging.Client()
        self.logger = logging_client.logger(__name__)
        provider = TracerProvider()
        processor = export.BatchSpanProcessor(
            CloudTraceLoggingSpanExporter(
                project_id=config.google_cloud_project
            )
        )
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)

    def register_feedback(self, feedback: dict[str, Any]) -> None:
        """Collect and log feedback."""
        feedback_obj = Feedback.model_validate(feedback)
        self.logger.log_struct(feedback_obj.model_dump(), severity="INFO")

    def register_operations(self) -> dict[str, list[str]]:
        """Registers the operations of the Agent.

        Extends the base operations to include feedback registration functionality.
        """
        operations = super().register_operations()
        operations[""] = operations[""] + ["register_feedback"]
        return operations

    def clone(self) -> "AgentEngineApp":
        """Returns a clone of the ADK application."""
        template_attributes = self._tmpl_attrs

        return self.__class__(
            agent=copy.deepcopy(template_attributes["agent"]),
            enable_tracing=bool(template_attributes.get("enable_tracing", False)),
            session_service_builder=template_attributes.get("session_service_builder"),
            artifact_service_builder=template_attributes.get(
                "artifact_service_builder"
            ),
            env_vars=template_attributes.get("env_vars"),
        )


def deploy_agent_engine_app(
    project: str | None = None,
    location: str | None = None,
    agent_name: str | None = None,
    agent_description: str | None = None,
    staging_bucket_name: str | None = None,
    artifacts_bucket_name: str | None = None,
    requirements_file: str = "requirements.txt",
    extra_packages: list[str] = None,
    env_vars: dict[str, str] = None,
    service_account: str | None = None,
) -> agent_engines.AgentEngine:
    """Deploy the agent engine app to Vertex AI.
    
    All parameters default to values from environment variables (config).
    Raises ValueError if required config values are missing.
    
    Args:
        project: GCP project ID (defaults to config.google_cloud_project)
        location: GCP location (defaults to config.google_cloud_location)
        agent_name: Name for the agent (defaults to config.agent_name)
        agent_description: Description of the agent (defaults to config.agent_description)
        staging_bucket_name: GCS staging bucket (defaults to config.staging_bucket_name)
        artifacts_bucket_name: GCS artifacts bucket (defaults to config.artifacts_bucket_name)
        requirements_file: Path to requirements.txt
        extra_packages: Additional packages to include
        env_vars: Environment variables for the agent
        service_account: Service account email (defaults to config.service_account)
    
    Returns:
        agent_engines.AgentEngine: The deployed agent engine instance
    """
    
    # Use config values as defaults
    if project is None:
        project = config.google_cloud_project
        if not project:
            raise ValueError("❌ CRITICAL: GOOGLE_CLOUD_PROJECT is required but not set in environment variables!")
        logger.info(f"✅ Using project from config: {project}")
    
    if location is None:
        location = config.google_cloud_location
        if not location:
            raise ValueError("❌ CRITICAL: GOOGLE_CLOUD_LOCATION is required but not set in environment variables!")
        logger.info(f"✅ Using location from config: {location}")
    
    if agent_name is None:
        agent_name = config.agent_name
        logger.info(f"✅ Using agent name from config: {agent_name}")
    
    if agent_description is None:
        agent_description = config.agent_description
        logger.info(f"✅ Using agent description from config: {agent_description}")
    
    if staging_bucket_name is None:
        staging_bucket_name = config.staging_bucket_name
        logger.info(f"✅ Using staging bucket from config: {staging_bucket_name}")
    
    if artifacts_bucket_name is None:
        artifacts_bucket_name = config.artifacts_bucket_name
        logger.info(f"✅ Using artifacts bucket from config: {artifacts_bucket_name}")
    
    if service_account is None:
        service_account = config.service_account
        if service_account:
            logger.info(f"✅ Using service account from config: {service_account}")
        else:
            logger.warning(f"⚠️  WARNING: No service account specified, using default compute service account")
    
    if extra_packages is None:
        extra_packages = ["."]
    
    if env_vars is None:
        env_vars = {}

    # Prepare bucket URIs
    staging_bucket_uri = f"gs://{staging_bucket_name}"
    
    # Create buckets if they don't exist
    logger.info(f"🪣 Checking and creating GCS buckets if needed...")
    
    # Check and create staging bucket
    # The function create_bucket_if_not_exists already logs if bucket exists or is created
    create_bucket_if_not_exists(
        bucket_name=staging_bucket_name, 
        project=project, 
        location=location
    )
    logger.info(f"✅ Staging bucket ready: {staging_bucket_uri}")
    
    # Check and create artifacts bucket
    # The function create_bucket_if_not_exists already logs if bucket exists or is created
    create_bucket_if_not_exists(
        bucket_name=artifacts_bucket_name, 
        project=project, 
        location=location
    )
    logger.info(f"✅ Artifacts bucket ready: gs://{artifacts_bucket_name}")

    # Initialize Vertex AI
    logger.info(f"🚀 Initializing Vertex AI...")
    vertexai.init(project=project, location=location, staging_bucket=staging_bucket_uri)

    # Read or generate requirements
    logger.info(f"📦 Preparing requirements...")
    import os
    import subprocess
    
    if not os.path.exists(requirements_file):
        logger.warning(f"⚠️  Requirements file not found: {requirements_file}")
        logger.info(f"🔧 Generating requirements from pyproject.toml using Poetry...")
        
        try:
            # Generate requirements.txt from pyproject.toml
            result = subprocess.run(
                ["poetry", "export", "-f", "requirements.txt", "--without-hashes", "--without", "dev", "-o", requirements_file],
                check=True,
                capture_output=True,
                text=True
            )
            logger.info(f"✅ Successfully generated {requirements_file} from pyproject.toml")
        except subprocess.CalledProcessError as e:
            error_msg = f"❌ ERROR: Failed to generate requirements file: {e.stderr}"
            logger.error(error_msg)
            logger.error("💡 TIP: Make sure Poetry is installed and run 'poetry install' first")
            raise RuntimeError(error_msg) from e
        except FileNotFoundError:
            error_msg = "❌ ERROR: Poetry command not found. Please install Poetry first."
            logger.error(error_msg)
            logger.error("💡 TIP: Install Poetry with: curl -sSL https://install.python-poetry.org | python3 -")
            raise RuntimeError(error_msg)
    
    try:
        with open(requirements_file) as f:
            requirements = f.read().strip().split("\n")
        logger.info(f"✅ Found {len(requirements)} requirements in {requirements_file}")
    except Exception as e:
        error_msg = f"❌ ERROR: Failed to read requirements file: {e}"
        logger.error(error_msg)
        raise

    # Create agent engine app
    agent_engine = AgentEngineApp(
        agent=root_agent,
        artifact_service_builder=lambda: GcsArtifactService(
            bucket_name=artifacts_bucket_name
        ),
    )

    # Set worker parallelism to 1
    env_vars["NUM_WORKERS"] = "1"

    # Common configuration for both create and update operations
    agent_config = {
        "agent_engine": agent_engine,
        "display_name": agent_name,
        "description": agent_description,
        "extra_packages": extra_packages,
        "requirements": requirements,
        "env_vars": env_vars,
        "service_account": service_account,
    }
    
    logger.info(f"📋 Agent configuration:")
    logger.info(f"  - Name: {agent_name}")
    logger.info(f"  - Description: {agent_description}")
    logger.info(f"  - Project: {project}")
    logger.info(f"  - Location: {location}")
    logger.info(f"  - Service Account: {service_account or 'default'}")
    logger.info(f"  - Extra Packages: {extra_packages}")
    logger.info(f"  - Environment Variables: {list(env_vars.keys())}")

    # Check if an agent with this name already exists
    logger.info(f"🔍 Checking for existing agent: {agent_name}")
    existing_agents = list(agent_engines.list(filter=f"display_name={agent_name}"))
    
    if existing_agents:
        # Update the existing agent with new configuration
        logger.info(f"🔄 Updating existing agent: {agent_name}")
        remote_agent = existing_agents[0].update(**agent_config)
        logger.info(f"✅ Agent updated successfully!")
    else:
        # Create a new agent if none exists
        logger.info(f"🆕 Creating new agent: {agent_name}")
        remote_agent = agent_engines.create(**agent_config)
        logger.info(f"✅ Agent created successfully!")

    # Save deployment metadata
    deployment_config = {
        "remote_agent_engine_id": remote_agent.resource_name,
        "deployment_timestamp": datetime.datetime.now().isoformat(),
        "project": project,
        "location": location,
        "agent_name": agent_name,
        "staging_bucket": staging_bucket_uri,
        "artifacts_bucket": f"gs://{artifacts_bucket_name}",
    }
    config_file = "deployment_metadata.json"

    with open(config_file, "w") as f:
        json.dump(deployment_config, f, indent=2)

    logger.info(f"💾 Deployment metadata saved to: {config_file}")
    logger.info(f"🎉 Deployment complete!")
    logger.info(f"📍 Agent Resource Name: {remote_agent.resource_name}")

    return remote_agent


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Deploy agent engine app to Vertex AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Deploy with all defaults from .env
  python agent_engine_app.py
  
  # Deploy with custom project
  python agent_engine_app.py --project my-project-id
  
  # Deploy with custom agent name and service account
  python agent_engine_app.py --agent-name my-agent --service-account sa@project.iam.gserviceaccount.com
  
  # Set additional environment variables
  python agent_engine_app.py --set-env-vars "DEBUG=1,LOG_LEVEL=INFO"
        """
    )
    
    # All arguments are optional and default to config values
    parser.add_argument(
        "--project",
        default=None,
        help=f"GCP project ID (defaults to env var: {config.google_cloud_project})",
    )
    parser.add_argument(
        "--location",
        default=None,
        help=f"GCP region (defaults to env var: {config.google_cloud_location})",
    )
    parser.add_argument(
        "--agent-name",
        default=None,
        help=f"Name for the agent engine (defaults to env var: {config.agent_name})",
    )
    parser.add_argument(
        "--agent-description",
        default=None,
        help=f"Description of the agent (defaults to env var: {config.agent_description})",
    )
    parser.add_argument(
        "--staging-bucket",
        default=None,
        help=f"GCS staging bucket name (defaults to env var: {config.staging_bucket_name})",
    )
    parser.add_argument(
        "--artifacts-bucket",
        default=None,
        help=f"GCS artifacts bucket name (defaults to env var: {config.artifacts_bucket_name})",
    )
    parser.add_argument(
        "--requirements-file",
        default="requirements.txt",
        help="Path to requirements.txt file",
    )
    parser.add_argument(
        "--extra-packages",
        nargs="+",
        default=None,
        help="Additional packages to include (defaults to ['./network_incident_agent'])",
    )
    parser.add_argument(
        "--set-env-vars",
        help="Comma-separated list of environment variables in KEY=VALUE format",
    )
    parser.add_argument(
        "--service-account",
        default=None,
        help=f"Service account email (defaults to env var: {config.service_account or 'compute default'})",
    )
    
    args = parser.parse_args()

    # Parse environment variables if provided
    env_vars = {}
    if args.set_env_vars:
        logger.info("📝 Parsing custom environment variables...")
        for pair in args.set_env_vars.split(","):
            try:
                key, value = pair.split("=", 1)
                env_vars[key.strip()] = value.strip()
                logger.info(f"  ✅ {key.strip()} = {value.strip()}")
            except ValueError:
                logger.error(f"❌ Invalid env var format: {pair} (expected KEY=VALUE)")
                raise

    # Validate that required config values are available
    logger.info("🔍 Validating configuration...")
    
    try:
        # These will raise ValueError if not set
        project = args.project or config.google_cloud_project
        location = args.location or config.google_cloud_location
        
        if not project:
            raise ValueError("❌ CRITICAL: --project is required or set GOOGLE_CLOUD_PROJECT in .env")
        if not location:
            raise ValueError("❌ CRITICAL: --location is required or set GOOGLE_CLOUD_LOCATION in .env")
        
        logger.info(f"✅ Configuration validated successfully")
        logger.info(f"  📍 Project: {project}")
        logger.info(f"  🌍 Location: {location}")
        
    except ValueError as e:
        logger.error(str(e))
        logger.error("💡 TIP: Make sure your .env file is properly configured")
        raise

    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🤖 DEPLOYING AGENT TO VERTEX AI AGENT ENGINE 🤖         ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    try:
        deploy_agent_engine_app(
            project=args.project,
            location=args.location,
            agent_name=args.agent_name,
            agent_description=args.agent_description,
            staging_bucket_name=args.staging_bucket,
            artifacts_bucket_name=args.artifacts_bucket,
            requirements_file=args.requirements_file,
            extra_packages=args.extra_packages,
            env_vars=env_vars,
            service_account=args.service_account,
        )
        print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   ✅ DEPLOYMENT SUCCESSFUL! ✅                             ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
        """)
    except Exception as e:
        logger.error(f"❌ Deployment failed: {str(e)}")
        print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   ❌ DEPLOYMENT FAILED ❌                                  ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
        """)
        raise
