"""Configuration for RSS feed aggregator."""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Load RSS feeds from YAML configuration file
def _load_feeds_config():
    """Load RSS feeds configuration from feeds.yaml
    
    Returns:
        tuple: (list of feed configs, dict mapping feed name to config)
    """
    config_path = Path(__file__).parent / "feeds.yaml"
    try:
        with open(config_path, 'r') as f:
            feeds_config = yaml.safe_load(f)
            rss_feeds = feeds_config.get('rss_feeds', [])
            
            # Build a mapping from feed name to feed config for easy lookup
            feed_configs = {}
            for feed in rss_feeds:
                # Default filter to true if not specified
                if 'filter' not in feed:
                    feed['filter'] = True
                # Default categories to empty list if not specified
                if 'categories' not in feed:
                    feed['categories'] = []
                feed_configs[feed['name']] = feed
            
            return rss_feeds, feed_configs
    except (FileNotFoundError, yaml.YAMLError, PermissionError) as e:
        print(f"Warning: Error loading feeds.yaml: {e}")
        # Fallback to default feed
        default_feed = {
            'url': "https://www.nature.com/subjects/chemistry/natcomputsci.rss",
            'name': 'default',
            'filter': True,
            'categories': []
        }
        return [default_feed], {'default': default_feed}

RSS_FEEDS, FEED_CONFIGS = _load_feeds_config()

# Category definitions for smart tagging and filtering
# Each category requires ALL criteria to be met for assignment
CATEGORIES = {
    "structure elucidation, analytical chemistry": {
        "description": "Articles about determining the molecular structure of compounds using analytical techniques. Must involve chemical structure determination, spectroscopic analysis, or analytical methods for characterizing molecular composition and configuration."
    },
    "mass spectrometry": {
        "description": "Articles specifically focused on mass spectrometry techniques, instrumentation, or applications. Must explicitly discuss MS methods, ionization techniques, mass analyzers, or MS-based analysis."
    },
    "automated structure elucidation": {
        "description": "Articles about automated or computational approaches to determining molecular structures. Must involve automation, computational algorithms, or software tools for structure determination, not just manual analytical methods."
    },
    "machine learning chemistry": {
        "description": "Articles applying machine learning or AI methods to chemistry problems. Must involve specific ML/AI techniques (neural networks, deep learning, etc.) applied to chemical tasks like prediction, classification, or discovery. Not just mentioning 'chemistry' or 'data analysis'."
    }
}

# Derive user interests from category names for backward compatibility
# This list is automatically generated from CATEGORIES keys
USER_INTERESTS = list(CATEGORIES.keys())

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # Options: openai, huggingface
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")  # Default to OpenAI, can be DeepSeek/Gemini
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

# Detailed Analysis LLM Configuration (for literature review matrix)
# If not set, uses the same configuration as the main LLM
DETAILED_LLM_API_KEY = os.getenv("DETAILED_LLM_API_KEY", LLM_API_KEY)
DETAILED_LLM_BASE_URL = os.getenv("DETAILED_LLM_BASE_URL", LLM_BASE_URL)
DETAILED_LLM_MODEL = os.getenv("DETAILED_LLM_MODEL", os.getenv("LLM_MODEL", "gpt-4"))

# Hugging Face Configuration (only used if LLM_PROVIDER=huggingface)
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
HUGGINGFACE_MODEL = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.2-3B-Instruct")

# Detailed Analysis Hugging Face Configuration
DETAILED_HUGGINGFACE_TOKEN = os.getenv("DETAILED_HUGGINGFACE_TOKEN", HUGGINGFACE_TOKEN)
DETAILED_HUGGINGFACE_MODEL = os.getenv("DETAILED_HUGGINGFACE_MODEL", HUGGINGFACE_MODEL)

# Todoist Configuration
# Get your API token from: https://todoist.com/app/settings/integrations
TODOIST_API_TOKEN = os.getenv("TODOIST_API_TOKEN")
