#!/usr/bin/env python3
"""
Configuration validation script for FetchMeIfYouCan.
Run this to verify your setup before running the main application.
"""

import os
import sys
import yaml
from pathlib import Path

# Add color support for better readability
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✓{Colors.END} {msg}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠{Colors.END} {msg}")

def print_error(msg):
    print(f"{Colors.RED}✗{Colors.END} {msg}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ{Colors.END} {msg}")

def print_header(msg):
    print(f"\n{Colors.BOLD}{msg}{Colors.END}")

def check_python_version():
    """Check if Python version is 3.10 or higher."""
    print_header("Checking Python Version")
    version = sys.version_info
    if version >= (3, 10):
        print_success(f"Python {version.major}.{version.minor}.{version.micro} (required: 3.10+)")
        return True
    else:
        print_error(f"Python {version.major}.{version.minor}.{version.micro} (required: 3.10+)")
        return False

def check_dependencies():
    """Check if required dependencies are installed."""
    print_header("Checking Dependencies")
    
    required_packages = [
        "feedparser",
        "openai",
        "pydantic",
        "dotenv",
        "requests",
        "yaml",
        "bs4"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            if package == "dotenv":
                __import__("dotenv")
            elif package == "yaml":
                __import__("yaml")
            elif package == "bs4":
                __import__("bs4")
            else:
                __import__(package)
            print_success(f"{package} installed")
        except ImportError:
            print_error(f"{package} not found")
            missing_packages.append(package)
    
    if missing_packages:
        print_warning("\nTo install missing packages, run:")
        print_info("  pip install -r requirements.txt")
        return False
    
    return True

def check_env_file():
    """Check if .env file exists."""
    print_header("Checking Environment Configuration")
    
    env_path = Path(".env")
    if not env_path.exists():
        print_error(".env file not found")
        print_info("Run: cp .env.example .env")
        print_info("Then edit .env with your API keys")
        return False
    
    print_success(".env file exists")
    return True

def check_env_variables():
    """Check if required environment variables are set."""
    from dotenv import load_dotenv
    load_dotenv()
    
    print_header("Checking Environment Variables")
    
    # Check LLM provider
    llm_provider = os.getenv("LLM_PROVIDER", "openai").lower()
    print_info(f"LLM Provider: {llm_provider}")
    
    all_set = True
    
    # Check provider-specific variables
    if llm_provider == "huggingface":
        if os.getenv("HUGGINGFACE_TOKEN"):
            print_success("HUGGINGFACE_TOKEN is set")
        else:
            print_error("HUGGINGFACE_TOKEN is not set")
            all_set = False
        
        model = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.2-3B-Instruct")
        print_info(f"Model: {model}")
    
    else:  # openai or default
        if os.getenv("LLM_API_KEY"):
            # Mask the API key for security
            key = os.getenv("LLM_API_KEY")
            masked_key = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
            print_success(f"LLM_API_KEY is set ({masked_key})")
        else:
            print_error("LLM_API_KEY is not set")
            all_set = False
        
        base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        print_info(f"Base URL: {base_url}")
        
        model = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
        print_info(f"Model: {model}")
    
    # Check Todoist token
    if os.getenv("TODOIST_API_TOKEN"):
        token = os.getenv("TODOIST_API_TOKEN")
        masked_token = token[:8] + "..." + token[-4:] if len(token) > 12 else "***"
        print_success(f"TODOIST_API_TOKEN is set ({masked_token})")
    else:
        print_error("TODOIST_API_TOKEN is not set")
        all_set = False
    
    return all_set

def check_config_files():
    """Check if configuration files exist."""
    print_header("Checking Configuration Files")
    
    configs_ok = True
    
    # Check feeds.yaml
    feeds_path = Path("configs/feeds.yaml")
    if feeds_path.exists():
        print_success("configs/feeds.yaml exists")
        try:
            with open(feeds_path, 'r') as f:
                feeds_config = yaml.safe_load(f)
                num_feeds = len(feeds_config.get('rss_feeds', []))
                print_info(f"  {num_feeds} RSS feed(s) configured")
        except (yaml.YAMLError, FileNotFoundError, KeyError) as e:
            print_warning(f"  Could not parse feeds.yaml: {e}")
            configs_ok = False
    else:
        print_warning("configs/feeds.yaml not found")
        if Path("configs/feeds.yaml.example").exists():
            print_info("  You can copy feeds.yaml.example to feeds.yaml as a starting point")
    
    # Check categories.yaml
    categories_path = Path("configs/categories.yaml")
    if categories_path.exists():
        print_success("configs/categories.yaml exists")
        try:
            with open(categories_path, 'r') as f:
                categories_config = yaml.safe_load(f)
                num_categories = len(categories_config.get('categories', {}))
                print_info(f"  {num_categories} category(ies) configured")
        except (yaml.YAMLError, FileNotFoundError, KeyError) as e:
            print_warning(f"  Could not parse categories.yaml: {e}")
            configs_ok = False
    else:
        print_warning("configs/categories.yaml not found")
        if Path("configs/categories.yaml.example").exists():
            print_info("  You can copy categories.yaml.example to categories.yaml as a starting point")
    
    return configs_ok

def main():
    """Run all validation checks."""
    print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}FetchMeIfYouCan - Configuration Validator{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}")
    
    results = []
    
    # Run checks
    results.append(("Python Version", check_python_version()))
    results.append(("Dependencies", check_dependencies()))
    results.append((".env file", check_env_file()))
    
    # Only check env variables if .env exists
    if results[-1][1]:
        results.append(("Environment Variables", check_env_variables()))
    
    results.append(("Configuration Files", check_config_files()))
    
    # Summary
    print_header("Summary")
    
    all_passed = all(result[1] for result in results)
    
    for check_name, passed in results:
        if passed:
            print_success(f"{check_name}: OK")
        else:
            print_error(f"{check_name}: Failed")
    
    print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
    
    if all_passed:
        print_success("All checks passed! You're ready to run the application.")
        print_info("\nNext steps:")
        print_info("  1. Customize configs/feeds.yaml with your RSS feeds")
        print_info("  2. Customize configs/categories.yaml with your interests")
        print_info("  3. Run: python main.py")
        return 0
    else:
        print_error("Some checks failed. Please fix the issues above.")
        print_info("\nFor help, see:")
        print_info("  - README.md for detailed setup instructions")
        print_info("  - QUICKSTART.md for a quick setup guide")
        print_info("  - CONTRIBUTING.md if you want to contribute")
        return 1

if __name__ == "__main__":
    sys.exit(main())
