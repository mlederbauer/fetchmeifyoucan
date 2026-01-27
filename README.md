<div align="center">
  <img src="assets/banner.png" width="70%" />
  <br />
  <em>created by Nano Banana 🍌</em>
</div>

A modular RSS feed aggregator that uses AI to filter articles based on your interests and creates Todoist tasks for reading.

**📚 New to this project? Start with the [Quick Start Guide](QUICKSTART.md) for a condensed 10-minute setup!**

## Table of Contents

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Running with GitHub Actions](#running-with-github-actions)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Prerequisites

Before you begin, ensure you have the following:

- **Python 3.10 or higher** - Check with `python --version`
- **uv** (recommended) or pip for dependency management
  - Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh` or `pip install uv`
- **API Keys:**
  - **LLM Provider** (choose one):
    - OpenAI API key from [platform.openai.com](https://platform.openai.com/api-keys)
    - DeepSeek API key from [platform.deepseek.com](https://platform.deepseek.com)
    - Hugging Face token from [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) (free tier available)
  - **Todoist API token** from [todoist.com/app/settings/integrations/developer](https://todoist.com/app/settings/integrations/developer)

## Quick Start

Get up and running in 5 minutes:

```bash
# 1. Clone or fork the repository
git clone https://github.com/mlederbauer/fetchmeifyoucan.git
cd fetchmeifyoucan

# 2. Install dependencies
uv sync

# 3. Set up your environment variables
cp .env.example .env
# Edit .env and add your API keys

# 4. Customize your RSS feeds and interests
# Edit configs/feeds.yaml and configs/categories.yaml

# 5. Validate your setup (optional but recommended)
python check_setup.py

# 6. Run the application
uv run main.py
```

That's it! The script will fetch articles, filter them using AI, and create Todoist tasks for relevant ones.

## Features

- Fetch articles from multiple RSS feeds using feedparser
- AI-powered filtering using LLM APIs:
  - OpenAI-compatible APIs (OpenAI, DeepSeek, Gemini)
  - Hugging Face Inference API (free tier with 300 requests/hour)
- Smart categorization and tagging:
  - Automatically assigns category tags based on article content
  - Supports multiple categories per article
  - Includes feed name as a tag
  - Strict matching using AI analysis
- Literature Review Matrix:
  - Fetches full article content from webpages
  - Uses a separate LLM for detailed analysis
  - Creates comprehensive literature review analysis
  - Posts analysis as comments on Todoist tasks
- Creates Todoist tasks with "Reading" label for relevant articles
- Secure configuration using python-dotenv
- Structured JSON responses validated with Pydantic
- Weekly scheduling with timestamp tracking
- API Cost Tracking:
  - Automatic tracking of token usage for all LLM API calls
  - Real-time cost calculation based on model pricing
  - Separate cost breakdown for filtering and detailed analysis
  - Summary report at the end of each run

## Project Structure

```
fetchmeifyoucan/
├── configs/feeds.yaml             # RSS feeds configuration
├── configs/categories.yaml        # Category definitions for filtering and tagging
├── config.py              # Configuration loader and API keys
├── fetcher.py             # RSS feed fetching using feedparser
├── llm_client.py          # LLM integration with OpenAI API (supports custom base_url)
├── web_content_fetcher.py # Web scraping for full article content
├── todoist_client.py      # Todoist API integration for task creation and comments
├── cost_tracker.py        # API cost tracking and calculation
├── main.py                # Main orchestration script
├── timestamp_tracker.py   # Timestamp tracking for weekly scheduling
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
└── .github/workflows/
    └── weekly-digest.yml  # GitHub Actions workflow for automation
```

## Installation

### For Personal Use (Recommended for Beginners)

If you just want to use this tool for yourself:

1. **Fork the repository** (if you want to use GitHub Actions) or **clone it** (for local use only):
   
   **Option A: Fork (for GitHub Actions automation)**
   - Go to [github.com/mlederbauer/fetchmeifyoucan](https://github.com/mlederbauer/fetchmeifyoucan)
   - Click the "Fork" button in the top-right corner
   - Clone your fork:
     ```bash
     git clone https://github.com/YOUR-USERNAME/fetchmeifyoucan.git
     cd fetchmeifyoucan
     ```
   
   **Option B: Clone (for local use only)**
   ```bash
   git clone https://github.com/mlederbauer/fetchmeifyoucan.git
   cd fetchmeifyoucan
   ```

2. **Install dependencies:**
   
   Using uv (recommended):
   ```bash
   uv sync
   ```
   
   Or using pip:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and Todoist token
   # Use any text editor: nano .env, vim .env, or code .env
   ```

### For Contributors

If you want to contribute to the project, see [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

## Configuration

### Environment Variables (.env)

#### LLM Provider Selection

Choose your LLM provider by setting `LLM_PROVIDER` to either `openai` or `huggingface`.

#### Option 1: OpenAI-Compatible APIs (OpenAI, DeepSeek, Gemini)

Set `LLM_PROVIDER=openai` and configure:

**For Initial Filtering (First LLM):**
- **LLM_API_KEY**: Your API key for the LLM service
- **LLM_BASE_URL**: Base URL for the LLM API
  - OpenAI: `https://api.openai.com/v1`
  - DeepSeek: `https://api.deepseek.com/v1`
  - Gemini: Configure accordingly
- **LLM_MODEL**: Model name (e.g., `gpt-3.5-turbo`, `deepseek-chat`)

**For Detailed Analysis (Second LLM - Optional):**
- **DETAILED_LLM_API_KEY**: API key for detailed analysis (defaults to LLM_API_KEY if not set)
- **DETAILED_LLM_BASE_URL**: Base URL for detailed analysis (defaults to LLM_BASE_URL if not set)
- **DETAILED_LLM_MODEL**: Model for detailed analysis (defaults to `gpt-4` for better quality analysis)

**Recommendation**: Use a faster, cheaper model like `gpt-3.5-turbo` for initial filtering, and a more powerful model like `gpt-4` for detailed literature review analysis.

#### Option 2: Hugging Face Inference API (Free Tier)

Set `LLM_PROVIDER=huggingface` and configure:

**For Initial Filtering (First LLM):**
- **HUGGINGFACE_TOKEN**: Your Hugging Face API token
  - Get it from: https://huggingface.co/settings/tokens
  - Free tier: 300 requests per hour
- **HUGGINGFACE_MODEL**: Model name (e.g., `meta-llama/Llama-3.2-3B-Instruct`)
  - Available models: https://huggingface.co/models?pipeline_tag=text-generation&sort=trending

**For Detailed Analysis (Second LLM - Optional):**
- **DETAILED_HUGGINGFACE_TOKEN**: Token for detailed analysis (defaults to HUGGINGFACE_TOKEN if not set)
- **DETAILED_HUGGINGFACE_MODEL**: Model for detailed analysis (defaults to HUGGINGFACE_MODEL if not set)

#### Todoist Configuration

- **TODOIST_API_TOKEN**: Your Todoist API token
  - Get it from: https://todoist.com/app/settings/integrations
  - Click on "Developer" tab and copy your API token

### Customize RSS Feeds and Categories

#### RSS Feeds Configuration

Edit `feeds.yaml` to add your RSS feeds and configure filtering behavior:

```yaml
# List of RSS feeds to monitor
# Each feed has:
#   - url: The RSS feed URL
#   - name: A user-defined identifier for the feed
#   - filter: Set to false to bypass LLM filtering (saves all articles), true or omit to enable filtering
rss_feeds:
  - url: "https://news.ycombinator.com/rss"
    name: "hacker-news"
    filter: true  # Use LLM filtering
  - url: "https://www.nature.com/subjects/chemistry/natcomputsci.rss"
    name: "natcs-chem"
    filter: false  # Auto-save all articles without LLM filtering
  # Add more feeds here
```

Benefits:
- Centralized configuration in one place
- Per-feed filtering control
- User-defined feed names
- Easy to add, remove, or update feeds
- Configuration separated from code logic

Filtering behavior:
- filter: false - all articles saved without LLM analysis
- filter: true or omitted - articles analyzed by LLM, only relevant ones saved

#### Categories Configuration

Edit `categories.yaml` to define categories for filtering and tagging:

```yaml
categories:
  "structure elucidation, analytical chemistry":
    description: "Articles about determining the molecular structure of compounds using analytical techniques. Must involve chemical structure determination, spectroscopic analysis, or analytical methods for characterizing molecular composition and configuration."
  
  "mass spectrometry":
    description: "Articles specifically focused on mass spectrometry techniques, instrumentation, or applications. Must explicitly discuss MS methods, ionization techniques, mass analyzers, or MS-based analysis."
  
  "machine learning chemistry":
    description: "Articles applying machine learning or AI methods to chemistry problems. Must involve specific ML/AI techniques (neural networks, deep learning, etc.) applied to chemical tasks like prediction, classification, or discovery."
  
  # Add more categories here
```

How it works:
- Categories define topics of interest and article tagging
- USER_INTERESTS is automatically generated from category names
- Articles are filtered based on relevance to any category
- Categories assigned only if article clearly matches requirements
- Articles can receive multiple category tags
- Each task includes: "Reading" label + feed name + category tags

Benefits:
- Configuration in YAML format
- Easy to customize without editing code
- Clear descriptions for precise filtering
- Modular design separated from feed configuration

## Usage

### Manual Execution

Run the main script manually:
```bash
uv run main.py
```

The script will:
1. Check when the last run was
2. Fetch articles from configured RSS feeds published since last run
3. Use AI to filter articles based on your interests
4. Create Todoist tasks with "Reading" label for relevant articles
5. Save the current timestamp for the next run
6. Display a cost summary showing API usage and costs

### API Cost Tracking

The application automatically tracks token usage and calculates costs for all LLM API calls. At the end of each run, a cost summary is displayed showing:
- Filtering LLM calls, tokens, and cost
- Detailed Analysis LLM calls, tokens, and cost
- Total API usage and cost

Supported Models:
- OpenAI: gpt-4, gpt-4-turbo, gpt-4o, gpt-4o-mini, gpt-3.5-turbo
- DeepSeek: deepseek-chat, deepseek-coder
- Google Gemini: gemini-pro, gemini-1.5-pro, gemini-1.5-flash
- Hugging Face: All models

### Automated Weekly Scheduling

You have two options for automating weekly task creation:

#### Option 1: GitHub Actions (Recommended - No Server Required)

**Important:** To use GitHub Actions, you must **fork the repository** to your own GitHub account. GitHub Actions will not run on a cloned repository unless it's in your account.

The repository includes a GitHub Actions workflow that runs automatically every Monday and Thursday at 9:00 AM UTC.

Setup steps:

1. **Fork the repository:**
   - Go to [github.com/mlederbauer/fetchmeifyoucan](https://github.com/mlederbauer/fetchmeifyoucan)
   - Click the "Fork" button in the top-right corner
   - This creates a copy in your GitHub account

2. **Configure GitHub Actions secrets:**
   - Go to your forked repository on GitHub
   - Navigate to: **Settings** > **Secrets and variables** > **Actions**
   - Click **New repository secret** and add the following secrets:
   
   **Required secrets:**
   - `LLM_PROVIDER`: Your LLM provider (`openai` or `huggingface`)
   - `TODOIST_API_TOKEN`: Your Todoist API token
   
   **For OpenAI/DeepSeek/Gemini (if LLM_PROVIDER=openai):**
   - `LLM_API_KEY`: Your API key
   - `LLM_BASE_URL`: API base URL (e.g., `https://api.openai.com/v1`)
   - `LLM_MODEL`: Model name (e.g., `gpt-3.5-turbo`)
   
   **Optional - For better detailed analysis:**
   - `DETAILED_LLM_API_KEY`: API key for detailed analysis
   - `DETAILED_LLM_BASE_URL`: Base URL for detailed analysis
   - `DETAILED_LLM_MODEL`: Model for detailed analysis (e.g., `gpt-4`)
   
   **For Hugging Face (if LLM_PROVIDER=huggingface):**
   - `HUGGINGFACE_TOKEN`: Your Hugging Face API token
   - `HUGGINGFACE_MODEL`: Model name (e.g., `meta-llama/Llama-3.2-3B-Instruct`)
   
   **Optional - For Hugging Face detailed analysis:**
   - `DETAILED_HUGGINGFACE_TOKEN`: Token for detailed analysis
   - `DETAILED_HUGGINGFACE_MODEL`: Model for detailed analysis

3. **Enable GitHub Actions in your fork:**
   - Go to the **Actions** tab in your forked repository
   - If prompted, click **I understand my workflows, go ahead and enable them**

4. **Customize the schedule (optional):**
   - Edit `.github/workflows/weekly-digest.yml` in your fork
   - Modify the cron expression (default: `0 9 * * 1,4` = Mondays and Thursdays at 9 AM UTC)
   - Commit and push the changes to your fork

5. **Test the workflow:**
   - Go to **Actions** tab in your repository
   - Click on "RSS Digest with Todoist" workflow
   - Click **Run workflow** > **Run workflow** to trigger manually
   - Check the workflow logs to ensure it runs successfully

The workflow will now run automatically on the schedule and can also be triggered manually anytime!

**Note:** The workflow automatically commits `last_run.json` back to your repository to track when it last ran, preventing duplicate tasks.

#### Option 2: Cron Job (Self-Hosted - Requires Your Own Server)

Set up a cron job on your own server or computer.

Setup:

1. Open your crontab:
   ```bash
   crontab -e
   ```

2. Add a weekly schedule (example: every Monday at 9 AM):
   ```cron
   0 9 * * 1 cd /path/to/fetchmeifyoucan && /usr/bin/python3 main.py >> /var/log/rss-digest.log 2>&1
   ```

Note: Ensure your .env file is properly configured with all required credentials.

## How It Works

1. **Timestamp Tracking**: `timestamp_tracker.py` maintains a `last_run.json` file that stores when tasks were last successfully created
2. **Fetching**: `fetcher.py` uses `feedparser` to retrieve articles from RSS feeds, filtering for articles published since the last run
3. **Filtering (First LLM Pass)**: `llm_client.py` sends article title and abstract to the first LLM with a system prompt that filters based on user interests
4. **Categorization**: The LLM analyzes the article and assigns appropriate category tags based on the category definitions in `config.py`
5. **Response Validation**: LLM returns JSON response with relevance, summary, categories, and feed name - validated with Pydantic
6. **Web Content Fetching**: `web_content_fetcher.py` fetches full article content from the webpage URL for relevant articles
7. **Detailed Analysis (Second LLM Pass)**: A second LLM (can be a different, more powerful model) performs detailed analysis creating a literature review matrix with:
   - TL;DR summary
   - Relevance to your specific interests
   - Contribution type (theoretical/conceptual/empirical)
   - Problem or purpose of the research
   - Key findings
   - Methods and evaluations used
   - Broader implications and translational impact
   - Limitations of the study
8. **Todoist Task Creation**: `todoist_client.py` creates tasks in Todoist with multiple labels (Reading + feed name + categories), article summary in description, and due date set to "today"
9. **Comment Addition**: The detailed literature review analysis is posted as a comment on each Todoist task for easy reference
10. **Update Timestamp**: After successful task creation, the current timestamp is saved for the next run

## LLM Response Format

The LLM is configured to return structured JSON responses:

```json
{
  "relevant": true,
  "summary": "Brief summary of why this article is relevant to your interests",
  "categories": ["mass spectrometry", "machine learning chemistry"],
  "feed_name": "Nature Computational Science"
}
```

This is validated using Pydantic's `ArticleRelevance` model. The `categories` field contains an array of category names that were assigned based on the article content, and `feed_name` contains the source feed for tagging.



## Weekly Scheduling Details

### Timestamp Tracking

The application uses a last_run.json file to track when tasks were last created:

1. First Run: Fetches all available articles
2. Subsequent Runs: Fetches only articles published after the last run timestamp
3. The timestamp file is automatically created and updated on successful task creation

Benefits:
- No duplicate tasks
- Flexible scheduling intervals
- Resume after failure
- Manual reset by deleting last_run.json

## Troubleshooting

### Common Issues

**1. Import errors or "module not found"**
```bash
# Make sure dependencies are installed
uv sync
# or
pip install -r requirements.txt
```

**2. "LLM_API_KEY not set" error**
- Ensure your `.env` file exists and contains the required API keys
- Check that the variable names match exactly (case-sensitive)
- Make sure there are no extra spaces around the `=` sign

**3. No articles being fetched**
- Check if the RSS feed URLs in `configs/feeds.yaml` are valid and accessible
- Verify that the feeds have published articles since your `last_run.json` timestamp
- Delete `last_run.json` to fetch all available articles on the next run

**4. Todoist tasks not being created**
- Verify your `TODOIST_API_TOKEN` is correct
- Check that you have permission to create tasks in Todoist
- Ensure the "Reading" label exists in your Todoist account (the script will try to create it if it doesn't exist)

**5. GitHub Actions workflow not running**
- Make sure you **forked** the repository (workflows don't run on cloned repos)
- Check that GitHub Actions is enabled in your fork (Actions tab)
- Verify all required secrets are set in Settings > Secrets and variables > Actions
- Check the Actions tab for error logs

**6. Rate limiting errors**
- For Hugging Face free tier: Maximum 300 requests/hour
- For OpenAI: Check your usage limits and billing
- Consider reducing the number of feeds or using a cheaper/faster model for initial filtering

**7. Python version issues**
- Ensure you have Python 3.10 or higher: `python --version`
- If using multiple Python versions, try `python3.10` or `python3.11` explicitly

**8. uv command not found**
- Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Or use pip instead: `pip install -r requirements.txt`
- Restart your terminal after installing uv

### Getting Help

If you encounter issues not listed here:
1. Check the [Issues](https://github.com/mlederbauer/fetchmeifyoucan/issues) page for similar problems
2. Create a new issue with:
   - Your Python version
   - Error message (full traceback)
   - Steps to reproduce
   - Your environment (OS, how you installed dependencies)

## Contributing

We welcome contributions! Whether you want to:
- Fix a bug
- Add a new feature
- Improve documentation
- Add support for new LLM providers

Please see [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines on how to contribute to this project.

## License

See LICENSE file for details.
