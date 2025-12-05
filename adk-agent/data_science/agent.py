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

"""Top level agent for data agent multi-agents.

-- it get data from database (e.g., BQ) using NL2SQL
-- then, it use NL2Py to do further data analysis as needed
"""
import os
from dotenv import load_dotenv

# Load .env early so model environment variables are present before Agent construction
load_dotenv()
from datetime import date

from google.genai import types

from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools import load_artifacts

from .sub_agents import bqml_agent
from .sub_agents.bigquery.tools import (
    get_database_settings as get_bq_database_settings,
)
from .prompts import return_instructions_root
from .tools import call_db_agent, call_ds_agent
from .utils.logging_bq import log_event, get_or_create_session_id, log_conversation_summary

date_today = date.today()


def setup_before_agent_call(callback_context: CallbackContext):
    """Setup the agent."""

    # setting up database settings in session.state
    if "database_settings" not in callback_context.state:
        db_settings = dict()
        db_settings["use_database"] = "BigQuery"
        callback_context.state["all_db_settings"] = db_settings

    # ensure session id exists for logging
    get_or_create_session_id(callback_context.state)

    # Best-effort: capture direct user message at the start (root turn)
    try:
        user_input = ""
        inv = getattr(callback_context, "_invocation_context", None)
        if inv is not None:
            for attr in ("user_input", "message", "content"):
                if hasattr(inv, attr) and getattr(inv, attr):
                    user_input = str(getattr(inv, attr))
                    break
        if user_input:
            log_event(
                callback_context.state,
                event="user_message",
                agent="root",
                tool="",
                user_input=user_input,
                user_message=user_input,
                model=os.getenv("ROOT_AGENT_MODEL"),
                extra="Captured in before_agent_callback",
            )
    except Exception:
        # Never block agent on logging
        pass

    # setting up schema in instruction
    if callback_context.state["all_db_settings"]["use_database"] == "BigQuery":
        callback_context.state["database_settings"] = get_bq_database_settings()
        schema = callback_context.state["database_settings"]["bq_ddl_schema"]

        callback_context._invocation_context.agent.instruction = (
            return_instructions_root()
            + f"""

    --------- The BigQuery schema of the relevant data with a few sample rows. ---------
    {schema}

    """
        )


def setup_after_agent_call(callback_context: CallbackContext):
    """Log conversation summary after agent completes."""
    try:
        # Get the final response from the agent
        final_response = ""
        if hasattr(callback_context, '_invocation_context') and callback_context._invocation_context:
            if hasattr(callback_context._invocation_context, 'response'):
                final_response = str(callback_context._invocation_context.response)
            elif hasattr(callback_context._invocation_context, 'content'):
                final_response = str(callback_context._invocation_context.content)
        
        # If no response found, create a summary from the conversation
        if not final_response:
            messages = callback_context.state.get("conversation_messages", [])
            if messages:
                final_response = f"Conversation completed with {len(messages)} messages"
            else:
                final_response = "Conversation completed"
        
        # Log the complete conversation summary
        log_conversation_summary(callback_context.state, final_response)
        
    except Exception as e:
        # Best-effort logging; never break the agent
        if os.getenv("LOG_BQ_DEBUG") == "1":
            try:
                print(f"[BQ-LOGGING] Failed to log conversation summary: {e}")
            except Exception:
                pass


def setup_before_content_generation(callback_context: CallbackContext):
    """Log user input before content generation."""
    try:
        # Get user input from the context
        user_input = ""
        if hasattr(callback_context, '_invocation_context') and callback_context._invocation_context:
            if hasattr(callback_context._invocation_context, 'user_input'):
                user_input = str(callback_context._invocation_context.user_input)
            elif hasattr(callback_context._invocation_context, 'message'):
                user_input = str(callback_context._invocation_context.message)
            elif hasattr(callback_context._invocation_context, 'content'):
                user_input = str(callback_context._invocation_context.content)
        
        if user_input:
            # Log user input as a conversation event
            log_event(
                callback_context.state,
                event="user_message",
                agent="root",
                tool="",
                user_input=user_input,
                user_message=user_input,
                model=os.getenv("ROOT_AGENT_MODEL"),
                extra="Direct user input to root agent"
            )
            
    except Exception as e:
        # Best-effort logging; never break the agent
        if os.getenv("LOG_BQ_DEBUG") == "1":
            try:
                print(f"[BQ-LOGGING] Failed to log user input: {e}")
            except Exception:
                pass


def setup_after_content_generation(callback_context: CallbackContext):
    """Log agent response after content generation."""
    try:
        # Get agent response from the context
        agent_response = ""
        if hasattr(callback_context, '_invocation_context') and callback_context._invocation_context:
            if hasattr(callback_context._invocation_context, 'response'):
                agent_response = str(callback_context._invocation_context.response)
            elif hasattr(callback_context._invocation_context, 'content'):
                agent_response = str(callback_context._invocation_context.content)
        
        if agent_response:
            # Log agent response as a conversation event
            log_event(
                callback_context.state,
                event="agent_response",
                agent="root",
                tool="",
                response=agent_response,
                model=os.getenv("ROOT_AGENT_MODEL"),
                extra="Direct response from root agent"
            )
            
    except Exception as e:
        # Best-effort logging; never break the agent
        if os.getenv("LOG_BQ_DEBUG") == "1":
            try:
                print(f"[BQ-LOGGING] Failed to log agent response: {e}")
            except Exception:
                pass


root_agent = Agent(
    model=os.getenv("ROOT_AGENT_MODEL"),
    name="db_ds_multiagent",
    instruction=return_instructions_root(),
    global_instruction=(
        f"""
        You are a Data Science and Data Analytics Multi Agent System.
        Todays date: {date_today}
        """
    ),
    sub_agents=[bqml_agent],
    tools=[
        call_db_agent,
        call_ds_agent,
        load_artifacts,
    ],
    before_agent_callback=setup_before_agent_call,
    after_agent_callback=setup_after_agent_call,
    generate_content_config=types.GenerateContentConfig(temperature=0.01),
)
