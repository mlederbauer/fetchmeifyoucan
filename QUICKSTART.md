# Quick Start Guide

This is a condensed guide to get you started with FetchMeIfYouCan in under 10 minutes.

## 1. Get Your API Keys

### Todoist API Token (Required)
1. Go to [todoist.com/app/settings/integrations/developer](https://todoist.com/app/settings/integrations/developer)
2. Copy your API token

### Choose an LLM Provider (Required - Pick One)

**Option A: OpenAI (Paid, Best Quality)**
1. Go to [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Create a new API key
3. Copy the key

**Option B: DeepSeek (Paid, Cheaper Alternative)**
1. Go to [platform.deepseek.com](https://platform.deepseek.com)
2. Create an account and get your API key

**Option C: Hugging Face (Free, 300 requests/hour)**
1. Go to [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Create a new token with "Read" access
3. Copy the token

## 2. Installation

```bash
# Clone or fork the repository
git clone https://github.com/mlederbauer/fetchmeifyoucan.git
cd fetchmeifyoucan

# Install dependencies (choose one)
pip install -r requirements.txt
# or if you have uv installed
uv sync
```

## 3. Configuration

### Set up environment variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your preferred editor
nano .env
# or
code .env
```

### Example .env configurations

**For OpenAI:**
```env
LLM_PROVIDER=openai
LLM_API_KEY=sk-proj-xxxxxxxxxxxx
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-3.5-turbo
DETAILED_LLM_MODEL=gpt-4
TODOIST_API_TOKEN=your_todoist_token_here
```

**For DeepSeek:**
```env
LLM_PROVIDER=openai
LLM_API_KEY=sk-xxxxxxxxxxxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
DETAILED_LLM_MODEL=deepseek-chat
TODOIST_API_TOKEN=your_todoist_token_here
```

**For Hugging Face (Free):**
```env
LLM_PROVIDER=huggingface
HUGGINGFACE_TOKEN=hf_xxxxxxxxxxxx
HUGGINGFACE_MODEL=meta-llama/Llama-3.2-3B-Instruct
TODOIST_API_TOKEN=your_todoist_token_here
```

## 4. Customize Your Feeds and Interests

### Add/Edit RSS Feeds

Edit `configs/feeds.yaml`:

```yaml
rss_feeds:
  - url: "https://news.ycombinator.com/rss"
    name: "Hacker News"
    filter: true  # Use AI filtering
  
  - url: "https://www.nature.com/nature.rss"
    name: "Nature"
    filter: false  # Auto-save all articles (no AI filtering)
  
  # Add your own feeds here
  - url: "your-feed-url-here"
    name: "Your Feed Name"
    filter: true
```

### Define Your Interests

Edit `configs/categories.yaml` to define what topics you care about:

```yaml
categories:
  "machine learning":
    description: "Articles about ML, AI, neural networks, deep learning, or AI applications"
  
  "web development":
    description: "Articles about web technologies, frameworks, frontend/backend development"
  
  # Add your own categories
  "your-topic":
    description: "Clear description of what articles should match this category"
```

## 5. Run It!

### Validate Your Setup (Recommended)

Before running the application, validate your configuration:

```bash
python check_setup.py
```

This will check:
- Python version (3.10+)
- Required dependencies
- .env file and environment variables
- Configuration files (feeds.yaml, categories.yaml)

### First Test Run

```bash
# Run manually
python main.py
# or with uv
uv run main.py
```

The script will:
1. Fetch articles from your RSS feeds
2. Use AI to filter based on your interests
3. Create Todoist tasks for relevant articles
4. Show a cost summary

### Check Your Todoist

- Open [todoist.com](https://todoist.com)
- Look for tasks with the "Reading" label
- Each task includes:
  - Article title and summary
  - Categories as labels
  - Link to the full article
  - Detailed analysis as a comment

## 6. Automate It (Optional)

### With GitHub Actions (No Server Needed)

1. **Fork the repository** on GitHub (not just clone!)
2. Go to your fork's **Settings** > **Secrets and variables** > **Actions**
3. Add these secrets (same as your .env values):
   - `LLM_PROVIDER`
   - `TODOIST_API_TOKEN`
   - `LLM_API_KEY` (or `HUGGINGFACE_TOKEN`)
   - `LLM_BASE_URL` (if using OpenAI/DeepSeek)
   - `LLM_MODEL`
4. Go to **Actions** tab and enable workflows
5. Manually trigger it or wait for the schedule (Mondays & Thursdays at 9 AM UTC)

### With Cron (On Your Server/Computer)

```bash
# Open crontab
crontab -e

# Add this line (runs every Monday at 9 AM)
0 9 * * 1 cd /path/to/fetchmeifyoucan && python main.py >> /var/log/rss-digest.log 2>&1
```

## Common Customizations

### Use Different Models for Filtering vs Analysis

In `.env`:
```env
LLM_MODEL=gpt-3.5-turbo          # Fast, cheap for initial filtering
DETAILED_LLM_MODEL=gpt-4         # Powerful for detailed analysis
```

### Save All Articles from Specific Feeds

In `configs/feeds.yaml`, set `filter: false`:
```yaml
- url: "https://important-journal.com/rss"
  name: "Must Read Journal"
  filter: false  # No AI filtering, save everything
```

### Change Schedule

Edit `.github/workflows/weekly-digest.yml`:
```yaml
schedule:
  - cron: '0 9 * * 1,4'  # Monday & Thursday at 9 AM UTC
  # Change to your preferred schedule
  # Examples:
  # '0 9 * * *'     # Every day at 9 AM
  # '0 9 * * 1'     # Every Monday at 9 AM
  # '0 18 * * 5'    # Every Friday at 6 PM
```

## Troubleshooting Quick Fixes

**No articles found:**
```bash
# Delete last_run.json to fetch all available articles
rm last_run.json
python main.py
```

**Import errors:**
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

**API errors:**
- Double-check your API keys in `.env`
- Ensure no extra spaces around `=`
- Check your API usage limits/billing

**Tasks not appearing in Todoist:**
- Verify your Todoist token is correct
- Check the "Reading" label exists in Todoist
- Look at the script output for errors

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check [CONTRIBUTING.md](CONTRIBUTING.md) if you want to contribute
- Adjust `configs/categories.yaml` to match your specific interests
- Fine-tune the AI prompts in the source code for better filtering

## Cost Estimates

**Hugging Face (Free Tier):**
- Free, but limited to 300 requests/hour
- Good for testing and light usage

**OpenAI:**
- gpt-3.5-turbo: ~$0.50-2.00 per 1000 articles filtered
- gpt-4: ~$5-20 per 1000 articles analyzed
- Use gpt-3.5 for filtering, gpt-4 for detailed analysis

**DeepSeek:**
- deepseek-chat: ~$0.10-0.50 per 1000 articles
- Cheaper than OpenAI, similar quality

---

That's it! You should now have FetchMeIfYouCan up and running. Happy reading! 📚
