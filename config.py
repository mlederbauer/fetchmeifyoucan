"""Configuration for RSS feed aggregator."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# RSS Feeds to monitor
RSS_FEEDS = [
    "https://news.ycombinator.com/rss",
    "https://www.reddit.com/r/technology/.rss",
    # Add more RSS feeds here
]

# User interests for LLM filtering
USER_INTERESTS = [
    "artificial intelligence",
    "machine learning",
    "programming",
    "software development",
    "technology trends",
]

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # Options: openai, huggingface
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")  # Default to OpenAI, can be DeepSeek/Gemini
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

# Hugging Face Configuration (only used if LLM_PROVIDER=huggingface)
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
HUGGINGFACE_MODEL = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.2-3B-Instruct")

# Email Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
try:
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
except (ValueError, TypeError):
    SMTP_PORT = 587  # Default to standard TLS port
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_TO = os.getenv("EMAIL_TO")
