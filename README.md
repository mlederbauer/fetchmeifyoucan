<div align="center">
  <img src="assets/banner.png" width="70%" />
  <br />
  <em>created by Nano Banana 🍌</em>
  <br />
  A science paper aggregator that fetches from RSS feeds, preprint servers, and conference venues, filters with an LLM, and produces a daily HTML digest.
</div>

## Table of Contents

- [Sources](#sources)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Workflow](#workflow)
- [OpenReview](#openreview)
- [How It Works](#how-it-works)

---

## Sources

| Source | How fetched | Abstracts |
|--------|------------|-----------|
| RSS feeds (Nature, RSC, Cell Press, Wiley, Science, arxiv, blogs) | feedparser | Yes (HTML-cleaned) |
| bioRxiv | bioRxiv API | Yes |
| ChemRxiv | Crossref API (DOI prefix `10.26434`) | Yes (JATS-stripped) |
| ACS journals | Crossref API (by ISSN) | No — ACS doesn't deposit to Crossref |
| OpenReview workshops | OpenReview SDK (manual trigger) | Yes |

---

## Quick Start

```bash
git clone https://github.com/mlederbauer/fetchmeifyoucan.git
cd fetchmeifyoucan
uv sync
cp .env.example .env   # fill in your keys
uv run python main.py  # fetch + analyze + update DB (full run)
```

### Run options

```bash
uv run python main.py                 # full run: fetch, LLM-filter, analyze, update DB
uv run python main.py --fetch-analyze # same as above (explicit)
uv run python main.py --build-html    # verify DB state (HTML is static, fetches JSON at runtime)
```

---

## Configuration

### `.env`

```bash
# LLM for filtering (fast/cheap model)
LLM_API_KEY=...
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# LLM for detailed analysis (better model)
DETAILED_LLM_API_KEY=...
DETAILED_LLM_BASE_URL=https://api.openai.com/v1
DETAILED_LLM_MODEL=gpt-4o

# OpenReview (only needed if using openreview_venues in feeds.yaml)
OPENREVIEW_USERNAME=...
OPENREVIEW_PASSWORD=...
```

### `configs/feeds.yaml`

Controls every source. Key options:

```yaml
biorxiv: true          # toggle bioRxiv fetching
chemrxiv: true         # toggle ChemRxiv fetching

rss_feeds:
  - url: "https://www.nature.com/nchem.rss"
    name: "Nature Chemistry"
    filter: false      # false = save all, true = LLM-filter

crossref_feeds:
  - issn: "0002-7863"
    name: "JACS"
    filter: true

openreview_venues:     # leave empty until you run discovery (see below)
  - id: "NeurIPS.cc/2024/Workshop/AI4Science"
    name: "NeurIPS AI4Science 2024"
    filter: true
```

`filter: false` — all articles saved, no LLM call (use for high-signal feeds you always want).
`filter: true` — LLM decides relevance based on `configs/categories.yaml`.

### `configs/categories.yaml`

Defines what counts as relevant:

```yaml
categories:
  "machine learning chemistry":
    description: "Articles applying ML/AI to chemistry problems..."
  "mass spectrometry":
    description: "Articles about MS techniques, instrumentation..."
```

---

## Workflow

### Runs automatically (daily cron)

```
0 7 * * * cd /path/to/fetchmeifyoucan && uv run python main.py
```

Each run:
1. Reads `last_run.json` to know the cutoff date
2. Fetches all enabled sources since that date
3. LLM-filters articles, performs detailed analysis on relevant ones
4. Updates `docs/data/articles.json` (the DB)
5. Updates `last_run.json`

Open `docs/index.html` in a browser (or serve via GitHub Pages). The static HTML fetches `docs/data/articles.json` at runtime. Use the UI to star (pin across runs) or dismiss (never show again) articles.

### GitHub Actions alternative

Fork the repo → add secrets (same as `.env` keys) → edit `.github/workflows/` cron schedule. The workflow commits `last_run.json` back to the repo so runs stay in sync.

---

## OpenReview

OpenReview is **different from other sources** — workshops happen once, papers don't change. Do not run this daily. The workflow is:

### Step 1 — Discovery (once per conference season)

When NeurIPS/ICLR/ICML announces workshops, run:

```bash
python openreview_discover.py NeurIPS.cc/2025
python openreview_discover.py ICLR.cc/2026
```

This prints all sub-venues with paper counts:

```
NeurIPS.cc/2024/Workshop/AI4Science          142  <-- add to feeds.yaml?
NeurIPS.cc/2024/Workshop/ML4PS               38   <-- add to feeds.yaml?
NeurIPS.cc/2024/Workshop/LoRL                12
...
```

### Step 2 — Add venues you care about

Uncomment or add to `configs/feeds.yaml`:

```yaml
openreview_venues:
  - id: "NeurIPS.cc/2024/Workshop/AI4Science"
    name: "NeurIPS AI4Science 2024"
    filter: true
```

### Step 3 — Run once manually

```bash
uv run python main.py
```

This pulls all papers from those venues. Then **remove or comment out the venue IDs** so future daily runs don't re-fetch them. The papers are already in your digest history.

---

## How It Works

```
main.py
  ├── fetch all sources (since last_run.json)
  │     ├── fetcher.py          — RSS feeds (feedparser + HTML cleaning)
  │     ├── crossref_fetcher.py — ACS journals by ISSN
  │     ├── biorxiv_fetcher.py  — bioRxiv API
  │     ├── chemrxiv_fetcher.py — ChemRxiv via Crossref (DOI prefix 10.26434)
  │     └── openreview_fetcher.py — OpenReview workshop venues
  ├── skip dismissed / inject starred (data/dismissed.json, data/priorities.json)
  ├── LLM filter pass (llm_client.py) — fast model, title + abstract
  ├── detailed analysis pass (llm_client.py) — better model, full content
  └── update docs/data/articles.json (db.py)

docs/index.html  — static shell, fetches articles.json at runtime
```

**Cost:** Each article that goes through LLM filtering costs ~$0.001–0.005 depending on model. Detailed analysis (full content fetch) costs more. Use `filter: false` for feeds where everything is relevant.

---

## Contributing

Open issues or contact [magled@mit.edu](mailto:magled@mit.edu). See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

See LICENSE file for details.
