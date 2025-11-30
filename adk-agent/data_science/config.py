import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    google_cloud_project = os.getenv("GOOGLE_CLOUD_PROJECT")
    google_cloud_location = os.getenv("GOOGLE_CLOUD_LOCATION")
    agent_name = os.getenv("AGENT_NAME", "data-science-agent")
    agent_description = os.getenv("AGENT_DESCRIPTION", "Data Science Agent")
    staging_bucket_name = os.getenv("STAGING_BUCKET_NAME")
    artifacts_bucket_name = os.getenv("ARTIFACTS_BUCKET_NAME")
    service_account = os.getenv("SERVICE_ACCOUNT")

config = Config()
