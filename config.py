import os
from dotenv import load_dotenv

# Load all variables from .env file into environment
load_dotenv()

# GitHub App credentials
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
GITHUB_INSTALLATION_ID = os.getenv("GITHUB_INSTALLATION_ID")
GITHUB_PRIVATE_KEY_PATH = os.getenv("GITHUB_PRIVATE_KEY_PATH", "private_key.pem")

# The repo and PR we want to test with
TEST_REPO_OWNER = os.getenv("TEST_REPO_OWNER")
TEST_REPO_NAME = os.getenv("TEST_REPO_NAME")
TEST_PR_NUMBER = int(os.getenv("TEST_PR_NUMBER", "1"))

# LLM API keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")