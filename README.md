<div align="center">
  <img src="assets/banner.png" width="70%" />
  <br />
  <em>created by Nano Banana 🍌</em>
</div>

A modular RSS feed aggregator that uses AI to filter articles based on your interests and creates Todoist tasks for reading.

## Features

- 📰 Fetch articles from multiple RSS feeds using `feedparser`
- 🧪 Fetch articles from ChemRxiv preprint server using Python API wrapper
- 🤖 AI-powered filtering using LLM APIs:
  - OpenAI-compatible APIs (OpenAI, DeepSeek, Gemini)
  - Hugging Face Inference API (free tier with 300 requests/hour)
- 🏷️ Smart categorization and tagging:
  - Automatically assigns category tags based on article content
  - Supports multiple categories per article
  - Includes feed name as a tag
  - Strict matching (not just keyword-based) using AI analysis
- 📚 **Literature Review Matrix** (NEW):
  - Fetches full article content from webpages
  - Uses a separate LLM for detailed analysis
  - Creates comprehensive literature review analysis including:
    - TL;DR summary
    - Relevance to your interests
    - Theoretical/conceptual/empirical contribution
    - Problem or Purpose
    - Key findings
    - Methods & evaluations
    - Broader implications / translational impact
    - Limitations
  - Posts analysis as comments on Todoist tasks
- ✅ Creates Todoist tasks with "Reading" label for relevant articles
- 🔒 Secure configuration using `python-dotenv`
- 📋 Structured JSON responses validated with Pydantic
- ⏰ Weekly scheduling with timestamp tracking (creates tasks only for new articles since last run)

## Project Structure

```
fetchmeifyoucan/
├── feeds.yaml             # RSS and ChemRxiv feeds configuration
├── categories.yaml        # Category definitions for filtering and tagging
├── config.py              # Configuration loader and API keys
├── fetcher.py             # RSS feed fetching using feedparser
├── chemrxiv_fetcher.py    # ChemRxiv article fetching using chemrxiv API
├── llm_client.py          # LLM integration with OpenAI API (supports custom base_url)
├── web_content_fetcher.py # Web scraping for full article content
├── todoist_client.py      # Todoist API integration for task creation and comments
├── main.py                # Main orchestration script
├── timestamp_tracker.py   # Timestamp tracking for weekly scheduling
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
└── .github/workflows/
    └── weekly-digest.yml  # GitHub Actions workflow for automation
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/mlederbauer/fetchmeifyoucan.git
cd fetchmeifyoucan
```

2. Install dependencies:
```bash
uv sync
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and Todoist token
```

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

**Benefits of the `feeds.yaml` structure:**
- **Centralized configuration**: All feed settings in one place - no need to search through Python code
- **Per-feed filtering control**: Set `filter: false` to automatically save all articles from high-quality journals, or `filter: true` to use LLM filtering
- **User-defined feed names**: Use meaningful names like "natcs-chem" instead of relying on RSS feed titles
- **Easy to add, remove, or update**: RSS feeds can be managed without touching any Python code
- **Clean separation**: Configuration is separated from code logic

**How filtering works:**
- When `filter: false` - all articles from that feed are automatically saved to Todoist without LLM analysis
- When `filter: true` or omitted - articles are analyzed by the LLM and only relevant ones are saved
- Useful for trusted journals where you want to read everything published

#### ChemRxiv Feeds Configuration

In addition to RSS feeds, you can also fetch articles from the ChemRxiv preprint server using the Python API wrapper. Add ChemRxiv feeds to `feeds.yaml`:

```yaml
# List of ChemRxiv feeds to monitor (uses Python API instead of RSS)
# Each feed has:
#   - name: A user-defined identifier for the feed
#   - search_term: Search keywords for ChemRxiv API (optional, empty string or omit to fetch all)
#   - limit: Maximum number of articles to fetch (default: 10)
#   - filter: Set to false to bypass LLM filtering (saves all articles), true or omit to enable filtering
#   - cutoff_date: Optional ISO format date to fetch articles from (e.g., "2024-01-01T00:00:00.000Z")
chemrxiv_feeds:
  # Fetch ALL recent ChemRxiv articles (no category/topic filtering)
  - name: "chemrxiv-all"
    search_term: ""  # Empty = fetch all recent articles
    limit: 20
    filter: true
    cutoff_date: "2024-01-01T00:00:00.000Z"
  # Example: Fetch specific topic articles
  # - name: "chemrxiv-catalysis"
  #   search_term: "catalysis"
  #   limit: 10
  #   filter: true
  #   cutoff_date: "2024-01-01T00:00:00.000Z"
```

**ChemRxiv-specific features:**
- **search_term**: Keyword search for ChemRxiv articles. **Leave empty or use `""` to fetch ALL recent articles without category filtering**
- **limit**: Controls how many articles to fetch per run (useful for API rate limiting)
- **cutoff_date**: Optional date filter for the ChemRxiv API
  - Used for API-level filtering to fetch articles from this date onwards
  - The `last_run.json` timestamp is applied as local filtering after fetching
  - Recommended to prevent 403 errors when `last_run` is very recent and ChemRxiv has no new articles
  - Format: ISO 8601 string (e.g., `"2024-01-01T00:00:00.000Z"`)
- **filter**: Same behavior as RSS feeds - set to `false` to auto-save all ChemRxiv articles without LLM filtering

**Why use ChemRxiv feeds?**
- ChemRxiv doesn't provide RSS feeds, but this integration uses their official Python API
- Get early access to chemistry research before peer review
- **Fetch the entire ChemRxiv database** by using empty `search_term` (subject to `limit` and date filters)
- Or search and filter by specific chemistry topics using keywords
- Control fetch volume with the `limit` parameter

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

**How it works:**
- Categories define both what topics you're interested in AND how articles should be tagged
- `USER_INTERESTS` is automatically generated from your category names in `config.py`
- Articles are filtered based on relevance to any category
- Categories are assigned only if the article clearly matches ALL requirements in the category description
- The AI performs strict matching, not just keyword detection
- Articles can receive multiple category tags if they match multiple categories
- Each task in Todoist will have: "Reading" label + feed name + category tags

**Benefits of `categories.yaml`:**
- **All configuration in YAML**: No need to edit Python code to change your interests
- **Easy to customize**: Add, remove, or modify categories without touching code
- **Clear descriptions**: Each category has a detailed description for precise LLM filtering
- **Modular design**: Categories are separate from feed configuration for better organization

**No-Filter Feeds:**
- Feeds with `filter: false` bypass LLM filtering entirely
- All articles from these feeds are automatically saved to Todoist
- Useful for high-quality journals where you want to read everything published
- The feed name is still added as a tag for organization

## Usage

### Manual Execution

Run the main script manually:
```bash
uv run main.py
```

The script will:
1. Check when the last run was (stored in `last_run.json`)
2. Fetch articles from configured RSS feeds published since the last run
3. Use AI to filter articles based on your interests
4. Create Todoist tasks with "Reading" label for relevant articles (due date: today)
5. Save the current timestamp for the next run

### Automated Weekly Scheduling

You have two options for automating weekly task creation:

#### Option 1: GitHub Actions (Recommended)

The repository includes a GitHub Actions workflow that runs automatically every Monday at 9:00 AM UTC.

**Setup:**

1. Go to your GitHub repository Settings → Secrets and variables → Actions
2. Add the following repository secrets:
   - `LLM_API_KEY`: Your LLM API key
   - `LLM_BASE_URL`: LLM API base URL (e.g., `https://api.openai.com/v1`)
   - `LLM_MODEL`: Model name (e.g., `gpt-3.5-turbo`)
   - `TODOIST_API_TOKEN`: Your Todoist API token

3. The workflow will run automatically every Monday, or you can trigger it manually from the Actions tab

**To customize the schedule:**
- Edit `.github/workflows/weekly-digest.yml`
- Modify the cron expression (default: `0 9 * * 1` = Mondays at 9 AM UTC)
- Examples:
  - `0 9 * * 0`: Sundays at 9 AM UTC
  - `0 6 * * 3`: Wednesdays at 6 AM UTC
  - `0 18 * * 5`: Fridays at 6 PM UTC

#### Option 2: Cron Job (Self-Hosted)

Set up a cron job on your own server or computer.

**Setup:**

1. Open your crontab:
   ```bash
   crontab -e
   ```

2. Add a weekly schedule (example: every Monday at 9 AM):
   ```cron
   0 9 * * 1 cd /path/to/fetchmeifyoucan && /usr/bin/python3 main.py >> /var/log/rss-digest.log 2>&1
   ```

3. Adjust the schedule as needed:
   - `0 9 * * 1`: Mondays at 9 AM
   - `0 9 * * 0`: Sundays at 9 AM
   - `0 18 * * 5`: Fridays at 6 PM

**Note:** Ensure your `.env` file is properly configured with all required credentials.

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

## Example Output

```
============================================================
RSS Feed Aggregator with LLM Filtering and Todoist
============================================================

Last run: 2026-01-19 09:00:00
Fetching articles published since then...

Step 1: Fetching RSS feeds...
Fetching feed: https://news.ycombinator.com/rss
Total articles fetched: 15

Step 2: Filtering 15 articles using LLM...
Processing article 1/15: New AI breakthrough in natural language...
  ✓ Relevant (categories: machine learning chemistry)
Processing article 2/15: Local restaurant opens downtown...
  ✗ Not relevant
...
Found 5 relevant articles out of 15

Step 3: Creating Todoist tasks...
Ensuring 8 labels exist...
Label 'Reading' already exists
Creating label 'Hacker News'...
  ✓ Label 'Hacker News' created successfully
Creating label 'machine learning chemistry'...
  ✓ Label 'machine learning chemistry' created successfully
...
  ✓ Created task: New AI breakthrough in natural language... (labels: Reading, Hacker News, machine learning chemistry)
  ✓ Created task: Machine learning model optimization... (labels: Reading, Hacker News, automated structure elucidation)
  ✓ Created task: Software development best practices... (labels: Reading, Hacker News)
  ✓ Created task: AI safety research update... (labels: Reading, Reddit, machine learning chemistry)
  ✓ Created task: Programming language trends... (labels: Reading, Hacker News)

Todoist tasks created: 5 succeeded, 0 failed
Saved last run timestamp: 2026-01-26T09:00:00+00:00

============================================================
✓ Todoist tasks created successfully!
============================================================
```

## Weekly Scheduling Details

### How Timestamp Tracking Works

The application uses a `last_run.json` file to track when tasks were last created successfully:

1. **First Run**: When you run the script for the first time, no `last_run.json` exists, so all available articles from the RSS feeds are fetched.

2. **Subsequent Runs**: On future runs, the script:
   - Reads the timestamp from `last_run.json`
   - Fetches only articles published after that timestamp
   - Filters articles using AI
   - Creates Todoist tasks for relevant articles
   - Updates `last_run.json` with the current timestamp (only on successful task creation)

3. **Timestamp File Location**: The `last_run.json` file is stored in the project root directory and is automatically created/updated by the script. It's excluded from git via `.gitignore`.

### Benefits of This Approach

- **No Duplicate Tasks**: You'll only create tasks for articles that haven't been processed before
- **Flexible Scheduling**: Run the script daily, weekly, or at any interval - it will always create tasks only for new articles
- **Resume After Failure**: If task creation fails, the timestamp isn't updated, so those articles will be included in the next successful run
- **Manual Control**: You can delete `last_run.json` to reset and fetch all articles again

### Customizing the Schedule

The default GitHub Actions workflow runs **every Monday at 9:00 AM UTC**. To change this:

1. Edit `.github/workflows/weekly-digest.yml`
2. Modify the cron expression on line 5:
   ```yaml
   - cron: '0 9 * * 1'  # minute hour day month weekday
   ```

**Common schedules:**
- `0 9 * * 1` - Mondays at 9 AM UTC (default)
- `0 9 * * 5` - Fridays at 9 AM UTC
- `0 18 * * 0` - Sundays at 6 PM UTC
- `0 6 * * 1,4` - Mondays and Thursdays at 6 AM UTC

For cron jobs, use the same cron syntax in your `crontab -e` configuration.

## License

See LICENSE file for details.
