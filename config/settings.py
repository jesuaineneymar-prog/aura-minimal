import os
from dotenv import load_dotenv

load_dotenv()

# NVIDIA LLM
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-8b-instruct")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ALLOWED_USERS = [u.strip() for u in os.getenv("ALLOWED_USERS", "").split(",") if u.strip()]

# Instagram
IG_USERNAME = os.getenv("IG_USERNAME", "")
IG_PASSWORD = os.getenv("IG_PASSWORD", "")
IG_SESSION_FILE = os.getenv("IG_SESSION_FILE", "data/ig_session.json")
IG_PROXY = os.getenv("IG_PROXY", "")

# Facebook
FB_EMAIL = os.getenv("FB_EMAIL", "")
FB_PASSWORD = os.getenv("FB_PASSWORD", "")
FB_PAGE_URL = os.getenv("FB_PAGE_URL", "")

# Limits
DAILY_LIMITS = {
    "posts": int(os.getenv("LIMIT_POSTS", "10")),
    "comments": int(os.getenv("LIMIT_COMMENTS", "50")),
    "likes": int(os.getenv("LIMIT_LIKES", "100")),
    "follows": int(os.getenv("LIMIT_FOLLOWS", "30")),
    "dms": int(os.getenv("LIMIT_DMS", "30")),
    "stories": int(os.getenv("LIMIT_STORIES", "5")),
}

# Agent
MAX_TOOL_ITERATIONS = int(os.getenv("MAX_TOOL_ITERATIONS", "5"))
AGENT_TEMPERATURE = float(os.getenv("AGENT_TEMPERATURE", "0.7"))

# Autonomy & System
AUTONOMY_MODE = os.getenv("AUTONOMY_MODE", "manual")
TIMEZONE = os.getenv("TIMEZONE", "Africa/Luanda")
DATA_DIR = os.getenv("DATA_DIR", "data")
