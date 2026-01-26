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

# Category definitions for smart tagging
# Each category requires ALL criteria to be met for assignment
CATEGORIES = {
    "structure elucidation, analytical chemistry": {
        "description": "Articles about determining the molecular structure of compounds using analytical techniques. Must involve chemical structure determination, spectroscopic analysis, or analytical methods for characterizing molecular composition and configuration.",
        "keywords": ["structure", "elucidation", "analytical", "spectroscopy", "characterization", "molecular structure"]
    },
    "mass spectrometry": {
        "description": "Articles specifically focused on mass spectrometry techniques, instrumentation, or applications. Must explicitly discuss MS methods, ionization techniques, mass analyzers, or MS-based analysis.",
        "keywords": ["mass spectrometry", "MS", "MS/MS", "tandem mass", "ionization", "mass analyzer"]
    },
    "automated structure elucidation": {
        "description": "Articles about automated or computational approaches to determining molecular structures. Must involve automation, computational algorithms, or software tools for structure determination, not just manual analytical methods.",
        "keywords": ["automated", "computational", "algorithm", "software", "prediction", "structure elucidation"]
    },
    "machine learning chemistry": {
        "description": "Articles applying machine learning or AI methods to chemistry problems. Must involve specific ML/AI techniques (neural networks, deep learning, etc.) applied to chemical tasks like prediction, classification, or discovery. Not just mentioning 'chemistry' or 'data analysis'.",
        "keywords": ["machine learning", "deep learning", "neural network", "AI", "artificial intelligence", "chemistry"]
    }
}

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
