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
    config_path = Path(__file__).parent / "configs/feeds.yaml"
    try:
        with open(config_path, 'r') as f:
            feeds_config = yaml.safe_load(f)
            rss_feeds = feeds_config.get('rss_feeds', [])
            biorxiv_enabled = feeds_config.get('biorxiv', True)

            # Build a mapping from feed name to feed config for easy lookup
            feed_configs = {}
            for feed in rss_feeds:
                # Default filter to true if not specified
                if 'filter' not in feed:
                    feed['filter'] = True
                feed_configs[feed['name']] = feed

            crossref_feeds = feeds_config.get('crossref_feeds', [])
            for feed in crossref_feeds:
                if 'filter' not in feed:
                    feed['filter'] = True
                feed_configs[feed['name']] = feed

            chemrxiv_enabled = feeds_config.get('chemrxiv', True)
            openreview_venues = feeds_config.get('openreview_venues', [])
            for v in openreview_venues:
                if 'filter' not in v:
                    v['filter'] = True

            return rss_feeds, feed_configs, biorxiv_enabled, crossref_feeds, chemrxiv_enabled, openreview_venues
    except (FileNotFoundError, yaml.YAMLError, PermissionError) as e:
        print(f"Warning: Error loading feeds.yaml: {e}")
        default_feed = {
            'url': "https://www.nature.com/subjects/chemistry/natcomputsci.rss",
            'name': 'default',
            'filter': True
        }
        return [default_feed], {'default': default_feed}, True, [], True, []

RSS_FEEDS, FEED_CONFIGS, BIORXIV_ENABLED, CROSSREF_FEEDS, CHEMRXIV_ENABLED, OPENREVIEW_VENUES = _load_feeds_config()

# Load category definitions from YAML configuration file
def _load_categories():
    """Load category definitions from categories.yaml
    
    Returns:
        dict: Category definitions with descriptions
    """
    config_path = Path(__file__).parent / "configs/categories.yaml"
    try:
        with open(config_path, 'r') as f:
            categories_config = yaml.safe_load(f)
            return categories_config.get('categories', {})
    except (FileNotFoundError, yaml.YAMLError, PermissionError) as e:
        print(f"Warning: Error loading categories.yaml: {e}")
        # Fallback to default categories
        return {
            "machine learning chemistry": {
                "description": "Articles applying machine learning or AI methods to chemistry problems."
            }
        }

CATEGORIES = _load_categories()

# Derive user interests from category names for backward compatibility
# This list is automatically generated from CATEGORIES keys
USER_INTERESTS = list(CATEGORIES.keys())

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # Options: openai
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")  # Default to OpenAI, can be DeepSeek/Gemini
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")

# Detailed Analysis LLM Configuration (for literature review matrix)
# If not set, uses the same configuration as the main LLM
DETAILED_LLM_API_KEY = os.getenv("DETAILED_LLM_API_KEY", LLM_API_KEY)
DETAILED_LLM_BASE_URL = os.getenv("DETAILED_LLM_BASE_URL", LLM_BASE_URL)
DETAILED_LLM_MODEL = os.getenv("DETAILED_LLM_MODEL", os.getenv("LLM_MODEL", "gpt-4"))
