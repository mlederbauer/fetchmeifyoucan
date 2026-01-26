"""Configuration for RSS feed aggregator."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# RSS Feeds to monitor
RSS_FEEDS = [
    "https://www.nature.com/subjects/chemistry/natcomputsci.rss",
]

# User interests for LLM filtering
USER_INTERESTS = [
    "artificial intelligence",
    "machine learning",
    "programming",
    "software development",
    "structure elucidation",
]

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # Options: openai, huggingface
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")  # Default to OpenAI, can be DeepSeek/Gemini
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

# Hugging Face Configuration (only used if LLM_PROVIDER=huggingface)
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
HUGGINGFACE_MODEL = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.2-3B-Instruct")

# Todoist Configuration
# Get your API token from: https://todoist.com/app/settings/integrations
TODOIST_API_TOKEN = os.getenv("TODOIST_API_TOKEN")
