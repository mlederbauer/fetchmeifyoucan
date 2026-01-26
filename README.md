# fetchmeifyoucan

A modular RSS feed aggregator that uses AI to filter articles based on your interests and sends personalized email digests.

## Features

- 📰 Fetch articles from multiple RSS feeds using `feedparser`
- 🤖 AI-powered filtering using LLM APIs:
  - OpenAI-compatible APIs (OpenAI, DeepSeek, Gemini)
  - Hugging Face Inference API (free tier with 300 requests/hour)
- ✉️ HTML email digest with relevant articles
- 🔒 Secure configuration using `python-dotenv`
- 📋 Structured JSON responses validated with Pydantic
- ⏰ Weekly scheduling with timestamp tracking (sends only new articles since last run)

## Project Structure

```
fetchmeifyoucan/
├── config.py              # Configuration for RSS feeds, user interests, API keys
├── fetcher.py             # RSS feed fetching using feedparser
├── llm_client.py          # LLM integration with OpenAI API (supports custom base_url)
├── mailer.py              # Email digest sender using smtplib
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
# Edit .env with your API keys and email configuration
```

## Configuration

### Environment Variables (.env)

#### LLM Provider Selection

Choose your LLM provider by setting `LLM_PROVIDER` to either `openai` or `huggingface`.

#### Option 1: OpenAI-Compatible APIs (OpenAI, DeepSeek, Gemini)

Set `LLM_PROVIDER=openai` and configure:

- **LLM_API_KEY**: Your API key for the LLM service
- **LLM_BASE_URL**: Base URL for the LLM API
  - OpenAI: `https://api.openai.com/v1`
  - DeepSeek: `https://api.deepseek.com/v1`
  - Gemini: Configure accordingly
- **LLM_MODEL**: Model name (e.g., `gpt-3.5-turbo`, `deepseek-chat`)

#### Option 2: Hugging Face Inference API (Free Tier)

Set `LLM_PROVIDER=huggingface` and configure:

- **HUGGINGFACE_TOKEN**: Your Hugging Face API token
  - Get it from: https://huggingface.co/settings/tokens
  - Free tier: 300 requests per hour
- **HUGGINGFACE_MODEL**: Model name (e.g., `meta-llama/Llama-3.2-3B-Instruct`)
  - Available models: https://huggingface.co/models?pipeline_tag=text-generation&sort=trending

#### Email Configuration

- **SMTP_SERVER**: SMTP server address (e.g., `smtp.gmail.com`)
- **SMTP_PORT**: SMTP port (usually `587` for TLS)
- **SMTP_USERNAME**: Your email username
- **SMTP_PASSWORD**: Your email password (use app password for Gmail)
- **EMAIL_FROM**: Sender email address
- **EMAIL_TO**: Recipient email address

### Customize RSS Feeds and Interests

Edit `config.py` to add your RSS feeds and interests:

```python
RSS_FEEDS = [
    "https://news.ycombinator.com/rss",
    "https://www.reddit.com/r/technology/.rss",
    # Add more feeds here
]

USER_INTERESTS = [
    "artificial intelligence",
    "machine learning",
    # Add your interests here
]
```

## Usage

### Manual Execution

Run the main script manually:
```bash
uv run main.py
```

The script will:
1. Check when the last email was sent (stored in `last_run.json`)
2. Fetch articles from configured RSS feeds published since the last run
3. Use AI to filter articles based on your interests
4. Generate and send an HTML email digest with relevant articles
5. Save the current timestamp for the next run

### Automated Weekly Scheduling

You have two options for automating weekly email digests:

#### Option 1: GitHub Actions (Recommended)

The repository includes a GitHub Actions workflow that runs automatically every Monday at 9:00 AM UTC.

**Setup:**

1. Go to your GitHub repository Settings → Secrets and variables → Actions
2. Add the following repository secrets:
   - `LLM_API_KEY`: Your LLM API key
   - `LLM_BASE_URL`: LLM API base URL (e.g., `https://api.openai.com/v1`)
   - `LLM_MODEL`: Model name (e.g., `gpt-3.5-turbo`)
   - `SMTP_SERVER`: SMTP server address (e.g., `smtp.gmail.com`)
   - `SMTP_PORT`: SMTP port (e.g., `587`)
   - `SMTP_USERNAME`: Your email username
   - `SMTP_PASSWORD`: Your email password
   - `EMAIL_FROM`: Sender email address
   - `EMAIL_TO`: Recipient email address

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

1. **Timestamp Tracking**: `timestamp_tracker.py` maintains a `last_run.json` file that stores when the last email was successfully sent
2. **Fetching**: `fetcher.py` uses `feedparser` to retrieve articles from RSS feeds, filtering for articles published since the last run
3. **Filtering**: `llm_client.py` sends article title and abstract to the LLM with a system prompt that filters based on user interests
4. **Response Validation**: LLM returns JSON response `{"relevant": bool, "summary": str}` validated with Pydantic
5. **Email Digest**: `mailer.py` aggregates relevant articles and sends an HTML email using `smtplib`
6. **Update Timestamp**: After successful email send, the current timestamp is saved for the next run

## LLM Response Format

The LLM is configured to return structured JSON responses:

```json
{
  "relevant": true,
  "summary": "Brief summary of why this article is relevant to your interests"
}
```

This is validated using Pydantic's `ArticleRelevance` model.

## Example Output

```
============================================================
RSS Feed Aggregator with LLM Filtering
============================================================

Last email sent: 2026-01-19 09:00:00
Fetching articles published since then...

Step 1: Fetching RSS feeds...
Fetching feed: https://news.ycombinator.com/rss
Total articles fetched: 15

Step 2: Filtering 15 articles using LLM...
Processing article 1/15: New AI breakthrough in natural language...
  ✓ Relevant
Processing article 2/15: Local restaurant opens downtown...
  ✗ Not relevant
...
Found 5 relevant articles out of 15

Step 3: Sending email digest...
Connecting to SMTP server smtp.gmail.com:587...
Email digest sent successfully to recipient@example.com
Saved last run timestamp: 2026-01-26T09:00:00+00:00

============================================================
✓ Digest sent successfully!
============================================================
```

## Weekly Scheduling Details

### How Timestamp Tracking Works

The application uses a `last_run.json` file to track when emails were last sent successfully:

1. **First Run**: When you run the script for the first time, no `last_run.json` exists, so all available articles from the RSS feeds are fetched.

2. **Subsequent Runs**: On future runs, the script:
   - Reads the timestamp from `last_run.json`
   - Fetches only articles published after that timestamp
   - Filters articles using AI
   - Sends the email digest
   - Updates `last_run.json` with the current timestamp (only on successful send)

3. **Timestamp File Location**: The `last_run.json` file is stored in the project root directory and is automatically created/updated by the script. It's excluded from git via `.gitignore`.

### Benefits of This Approach

- **No Duplicate Emails**: You'll only receive articles that haven't been sent before
- **Flexible Scheduling**: Run the script daily, weekly, or at any interval - it will always send only new articles
- **Resume After Failure**: If an email send fails, the timestamp isn't updated, so those articles will be included in the next successful run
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
