import os
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
GAODE_API_KEY = os.getenv("GAODE_API_KEY", "")
