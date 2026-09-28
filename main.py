"""Main orchestration script for RSS feed aggregator.

Usage:
    python main.py                   # fetch + analyze + build HTML (full run)
    python main.py --fetch-analyze   # fetch new articles, run LLM, update DB
    python main.py --build-html      # verify DB state (HTML is static, fetches JSON at runtime)
"""

import argparse
import json
import os
from datetime import datetime, timezone
import config
import db
from fetcher import fetch_rss_feeds
from crossref_fetcher import fetch_crossref_journals
from biorxiv_fetcher import fetch_biorxiv_papers
from chemrxiv_fetcher import fetch_chemrxiv
from openreview_fetcher import fetch_openreview
from llm_client import (
    create_llm_client,
    filter_article,
    analyze_article_detailed,
)
from timestamp_tracker import get_last_run_time, save_last_run_time
from web_content_fetcher import fetch_article_content
from cost_tracker import CostSummary

DISMISSED_PATH = "data/sync_queue.json"
PRIORITIES_PATH = "data/priorities.json"
NOTES_PATH = "data/notes.json"


def load_dismissed() -> set:
    if not os.path.exists(DISMISSED_PATH):
        return set()
    with open(DISMISSED_PATH) as f:
        return set(json.load(f))


def load_priorities() -> dict:
    if not os.path.exists(PRIORITIES_PATH):
        return {}
    with open(PRIORITIES_PATH) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Step 1: fetch raw articles from all sources
# ---------------------------------------------------------------------------

def fetch_all(since_date) -> list:
    print("\nFetching RSS feeds...")
    articles = fetch_rss_feeds(config.RSS_FEEDS, since_date=since_date)

    if config.CROSSREF_FEEDS:
        print("Fetching CrossRef journals...")
        articles.extend(fetch_crossref_journals(config.CROSSREF_FEEDS, since_date=since_date))

    biorxiv, chemrxiv_arts, openreview_arts = [], [], []
    if config.BIORXIV_ENABLED:
        print("Fetching bioRxiv papers...")
        biorxiv = fetch_biorxiv_papers(since_date=since_date)
        articles.extend(biorxiv)

    if config.CHEMRXIV_ENABLED:
        print("Fetching ChemRxiv papers...")
        chemrxiv_arts = fetch_chemrxiv(since_date=since_date)
        articles.extend(chemrxiv_arts)

    if config.OPENREVIEW_VENUES:
        print("Fetching OpenReview papers...")
        openreview_arts = fetch_openreview(config.OPENREVIEW_VENUES, since_date=since_date)
        articles.extend(openreview_arts)

    print(f"Total fetched: {len(articles)} "
          f"(bioRxiv: {len(biorxiv)}, ChemRxiv: {len(chemrxiv_arts)}, OpenReview: {len(openreview_arts)})")
    return articles


# ---------------------------------------------------------------------------
# Step 2: LLM filter + analyze, persist to DB
# ---------------------------------------------------------------------------

def fetch_and_analyze():
    if not config.LLM_API_KEY:
        print("Error: LLM_API_KEY not set")
        return

    print(f"Model: {config.LLM_MODEL}")
    last_run = get_last_run_time()
    print(f"Last run: {last_run.strftime('%Y-%m-%d %H:%M:%S') if last_run else 'first run'}")

    raw_articles = fetch_all(since_date=last_run)

    # Dedup by link (arxiv papers appear once per category feed)
    seen_links: dict = {}
    for a in raw_articles:
        link = a["link"]
        if link not in seen_links:
            seen_links[link] = a
        else:
            # Merge: keep existing, append source name so we know all categories
            existing = seen_links[link]
            if a["source"] not in existing["source"]:
                existing["source"] = existing["source"] + ", " + a["source"]
    deduped = list(seen_links.values())
    if len(deduped) < len(raw_articles):
        print(f"Deduped {len(raw_articles) - len(deduped)} duplicate articles (same link, multiple feeds)")
    raw_articles = deduped

    # Filter obituaries (C&EN and similar)
    before_obit = len(raw_articles)
    raw_articles = [a for a in raw_articles if not a["title"].startswith("Obituary:")]
    if len(raw_articles) < before_obit:
        print(f"Filtered {before_obit - len(raw_articles)} obituary articles")

    dismissed = load_dismissed()
    priorities = load_priorities()

    if dismissed:
        before = len(raw_articles)
        raw_articles = [a for a in raw_articles if a["link"] not in dismissed]
        print(f"Skipped {before - len(raw_articles)} dismissed articles")
        removed = [url for url in dismissed if url in priorities]
        if removed:
            for url in removed:
                del priorities[url]
            with open(PRIORITIES_PATH, "w") as f:
                json.dump(priorities, f, indent=2)

    article_db = db.load()

    # Remove dismissed from DB
    for url in dismissed:
        article_db.pop(url, None)

    new_articles, skipped = db.upsert(article_db, raw_articles)
    print(f"New articles to process: {len(new_articles)} (skipped {skipped} already in DB)")

    cost_summary = CostSummary()
    llm_client = create_llm_client(config.LLM_API_KEY, config.LLM_BASE_URL)

    relevant_new = []
    for i, article in enumerate(new_articles, 1):
        print(f"Filtering {i}/{len(new_articles)}: {article['title'][:60]}...")

        feed_config = article.get("feed_config", {})
        if not feed_config.get("filter", True):
            print(f"  Auto-saved (no-filter feed)")
            entry = {
                "title": article["title"],
                "summary": article.get("abstract", ""),
                "abstract": article.get("abstract", ""),
                "link": article["link"],
                "source": article["source"],
                "categories": ["universal"],
                "author": article.get("author", ""),
                "published": article.get("published") or "",
                "date_added": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            }
            article_db[article["link"]] = entry
            relevant_new.append(entry)
            continue

        result, call_cost = filter_article(
            client=llm_client,
            model=config.LLM_MODEL,
            article_title=article["title"],
            article_abstract=article["abstract"],
            user_interests=config.USER_INTERESTS,
            categories=config.CATEGORIES,
            feed_name=article["source"],
        )
        if call_cost:
            cost_summary.add_call(call_cost)

        if result.relevant:
            entry = {
                "title": article["title"],
                "summary": result.summary,
                "abstract": article.get("abstract", ""),
                "link": article["link"],
                "source": article["source"],
                "categories": result.categories,
                "author": article.get("author", ""),
                "published": article.get("published") or "",
                "date_added": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            }
            article_db[article["link"]] = entry
            relevant_new.append(entry)
            print(f"  Relevant: {', '.join(result.categories)}")
        else:
            # Not relevant — remove from DB if it was tentatively added
            article_db.pop(article["link"], None)
            print(f"  Not relevant")

    print(f"\nRelevant new articles: {len(relevant_new)}")

    if relevant_new:
        print(f"Detailed analysis on {len(relevant_new)} articles...")
        detailed_client = create_llm_client(config.DETAILED_LLM_API_KEY, config.DETAILED_LLM_BASE_URL)

        for i, article in enumerate(relevant_new, 1):
            print(f"Analyzing {i}/{len(relevant_new)}: {article['title'][:60]}...")
            content = fetch_article_content(article["link"])
            if content:
                print(f"  Fetched full content ({len(content)} chars)")

            try:
                analysis, call_cost = analyze_article_detailed(
                    client=detailed_client,
                    model=config.DETAILED_LLM_MODEL,
                    article_title=article["title"],
                    article_abstract=article.get("abstract") or article["summary"],
                    article_content=content or "",
                    user_interests=config.USER_INTERESTS,
                )
                if call_cost:
                    cost_summary.add_call(call_cost)

                article["detailed_analysis"] = f"""**TL;DR:** {analysis.tldr}

**Method:** {analysis.method}

**Key Results:**
{analysis.key_result}

**Limitations:** {analysis.limitations}"""
                article_db[article["link"]] = article
                print(f"  Done")
            except Exception as e:
                print(f"  Error: {e}")

    db.save(article_db)
    save_last_run_time()
    print(f"\nDB updated: {len(article_db)} total articles")
    print(cost_summary.format_summary())


# ---------------------------------------------------------------------------
# Step 3: build HTML from DB
# ---------------------------------------------------------------------------

def build_html():
    # HTML is now a static shell (docs/index.html) that fetches docs/data/articles.json at runtime.
    # "Building HTML" just means the DB JSON is up to date — nothing to generate.
    article_db = db.load()
    dismissed = load_dismissed()

    if os.path.exists(NOTES_PATH):
        with open(NOTES_PATH) as f:
            notes = json.load(f)
        cleaned = {url: note for url, note in notes.items() if url not in dismissed}
        if len(cleaned) != len(notes):
            with open(NOTES_PATH, "w") as f:
                json.dump(cleaned, f, indent=2)

    if os.path.exists(PRIORITIES_PATH):
        with open(PRIORITIES_PATH) as f:
            priorities = json.load(f)
        cleaned_prio = {url: v for url, v in priorities.items() if url not in dismissed}
        if len(cleaned_prio) != len(priorities):
            with open(PRIORITIES_PATH, "w") as f:
                json.dump(cleaned_prio, f, indent=2)

    for url in dismissed:
        article_db.pop(url, None)
    db.save(article_db)

    with open(DISMISSED_PATH, "w") as f:
        json.dump([], f)

    print(f"docs/data/articles.json ready ({len(article_db)} articles, {len(dismissed)} dismissed purged from DB and sync_queue.json) — HTML fetches it at runtime.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch-analyze", action="store_true", help="Fetch + LLM analyze, update DB")
    parser.add_argument("--build-html", action="store_true", help="Regenerate HTML from DB only")
    args = parser.parse_args()

    if args.build_html:
        build_html()
    elif args.fetch_analyze:
        fetch_and_analyze()
    else:
        fetch_and_analyze()
        build_html()


if __name__ == "__main__":
    main()
