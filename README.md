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

## Project Structure

```
fetchmeifyoucan/
├── config.py          # Configuration for RSS feeds, user interests, API keys
├── fetcher.py         # RSS feed fetching using feedparser
├── llm_client.py      # LLM integration with OpenAI API (supports custom base_url)
├── mailer.py          # Email digest sender using smtplib
├── main.py            # Main orchestration script
├── requirements.txt   # Python dependencies
└── .env.example       # Environment variables template
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/mlederbauer/fetchmeifyoucan.git
cd fetchmeifyoucan
```

2. Install dependencies:
```bash
pip install -r requirements.txt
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

Run the main script:
```bash
python main.py
```

The script will:
1. Fetch articles from configured RSS feeds
2. Use AI to filter articles based on your interests
3. Generate and send an HTML email digest with relevant articles

## How It Works

1. **Fetching**: `fetcher.py` uses `feedparser` to retrieve articles from RSS feeds
2. **Filtering**: `llm_client.py` sends article title and abstract to the LLM with a system prompt that filters based on user interests
3. **Response Validation**: LLM returns JSON response `{"relevant": bool, "summary": str}` validated with Pydantic
4. **Email Digest**: `mailer.py` aggregates relevant articles and sends an HTML email using `smtplib`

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

Step 1: Fetching RSS feeds...
Fetching feed: https://news.ycombinator.com/rss
Total articles fetched: 30

Step 2: Filtering 30 articles using LLM...
Processing article 1/30: New AI breakthrough in natural language...
  ✓ Relevant
Processing article 2/30: Local restaurant opens downtown...
  ✗ Not relevant
...
Found 5 relevant articles out of 30

Step 3: Sending email digest...
Connecting to SMTP server smtp.gmail.com:587...
Email digest sent successfully to recipient@example.com

============================================================
✓ Digest sent successfully!
============================================================
```

## License

See LICENSE file for details.
