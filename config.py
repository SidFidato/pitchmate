import os
from dotenv import load_dotenv

# Local development ke liye .env file load karna
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", os.urandom(24))
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    if not OPENAI_API_KEY:
        raise RuntimeError("Environment variable OPENAI_API_KEY is required but not set.")
