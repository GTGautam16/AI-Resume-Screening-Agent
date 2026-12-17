import os
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "API_URL",
    "https://ai-resume-screening-agent-api.onrender.com"
)
