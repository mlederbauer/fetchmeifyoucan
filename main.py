"""Main orchestration script for RSS feed aggregator."""

import json
import os
import config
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
from html_generator import generate_html_digest
from timestamp_tracker import get_last_run_time, save_last_run_time
from web_content_fetcher import fetch_article_content
from cost_tracker import CostSummary

DISMISSED_PATH = "data/dismissed.json"
PRIORITIES_PATH = "data/priorities.json"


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


def main():
    print("Article Aggregator (RSS + bioRxiv) with LLM Filtering")
    print("-" * 60)

    if not config.LLM_API_KEY:
        print("Error: LLM_API_KEY not set in environment variables")
        return
    print(f"Using OpenAI-compatible provider with model: {config.LLM_MODEL}")

    last_run = get_last_run_time()
    if last_run:
        print(f"\nLast run: {last_run.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print("\nFirst run - fetching all available articles")

    print("\nFetching RSS feeds...")
    articles = fetch_rss_feeds(config.RSS_FEEDS, since_date=last_run)

    if config.CROSSREF_FEEDS:
        print("Fetching CrossRef journals...")
        crossref_articles = fetch_crossref_journals(config.CROSSREF_FEEDS, since_date=last_run)
        articles.extend(crossref_articles)

    biorxiv_articles = []
    if config.BIORXIV_ENABLED:
        print("Fetching bioRxiv papers...")
        biorxiv_articles = fetch_biorxiv_papers(since_date=last_run)
        articles.extend(biorxiv_articles)

    chemrxiv_articles = []
    if config.CHEMRXIV_ENABLED:
        print("Fetching ChemRxiv papers...")
        chemrxiv_articles = fetch_chemrxiv(since_date=last_run)
        articles.extend(chemrxiv_articles)

    openreview_articles = []
    if config.OPENREVIEW_VENUES:
        print("Fetching OpenReview papers...")
        openreview_articles = fetch_openreview(config.OPENREVIEW_VENUES, since_date=last_run)
        articles.extend(openreview_articles)

    print(f"Total articles fetched: {len(articles)} (RSS: {len(articles) - len(biorxiv_articles) - len(chemrxiv_articles) - len(openreview_articles)}, bioRxiv: {len(biorxiv_articles)}, ChemRxiv: {len(chemrxiv_articles)}, OpenReview: {len(openreview_articles)})")

    dismissed = load_dismissed()
    priorities = load_priorities()

    if dismissed:
        before = len(articles)
        articles = [a for a in articles if a["link"] not in dismissed]
        print(f"Skipped {before - len(articles)} dismissed articles")
        # Remove dismissed from priorities so they don't persist across runs
        removed = [url for url in dismissed if url in priorities]
        if removed:
            for url in removed:
                del priorities[url]
            with open(PRIORITIES_PATH, "w") as f:
                json.dump(priorities, f, indent=2)
            print(f"Removed {len(removed)} dismissed articles from priorities")

    # Re-inject prioritized articles at top (pinned across runs)
    priority_articles = []
    for url, meta in priorities.items():
        priority_articles.append({
            "link": url,
            "title": meta.get("title", url),
            "source": meta.get("source", ""),
            "author": meta.get("author", ""),
            "categories": [t for t in meta.get("tags", "").split("|") if t],
            "summary": meta.get("summary", ""),
            "detailed_analysis": "",
            "_priority": "starred",
        })
    articles = [a for a in articles if a["link"] not in priorities]
    if priority_articles:
        print(f"Carrying forward {len(priority_articles)} prioritized articles")

    if not articles and not priority_articles:
        print("No articles fetched. Exiting.")
        return

    print(f"\nFiltering {len(articles)} articles using LLM...")
    cost_summary = CostSummary()
    llm_client = create_llm_client(config.LLM_API_KEY, config.LLM_BASE_URL)

    relevant_articles = []
    for i, article in enumerate(articles, 1):
        print(f"Processing article {i}/{len(articles)}: {article['title'][:50]}...")

        feed_config = article.get("feed_config", {})
        should_filter = feed_config.get("filter", True)

        if not should_filter:
            print(f"  Auto-saved (no-filter feed: {article['source']})")
            relevant_articles.append({
                "title": article["title"],
                "summary": article.get("abstract", "No summary available"),
                "link": article["link"],
                "source": article["source"],
                "categories": ["untagged"],
                "feed_name": article["source"],
                "author": article.get("author", "")
            })
            continue

        result, call_cost = filter_article(
            client=llm_client,
            model=config.LLM_MODEL,
            article_title=article["title"],
            article_abstract=article["abstract"],
            user_interests=config.USER_INTERESTS,
            categories=config.CATEGORIES,
            feed_name=article["source"]
        )

        if call_cost:
            cost_summary.add_call(call_cost)

        if result.relevant:
            relevant_articles.append({
                "title": article["title"],
                "summary": result.summary,
                "link": article["link"],
                "source": article["source"],
                "categories": result.categories,
                "feed_name": result.feed_name,
                "author": article.get("author", "")
            })
            cat_str = ", ".join(result.categories) if result.categories else "none"
            print(f"  Relevant (categories: {cat_str})")
        else:
            print(f"  Not relevant")

    print(f"\nFound {len(relevant_articles)} relevant articles out of {len(articles)}")

    if relevant_articles:
        print(f"\nPerforming detailed analysis on {len(relevant_articles)} relevant articles...")
        detailed_llm_client = create_llm_client(config.DETAILED_LLM_API_KEY, config.DETAILED_LLM_BASE_URL)

        for i, article in enumerate(relevant_articles, 1):
            print(f"Analyzing article {i}/{len(relevant_articles)}: {article['title'][:50]}...")

            article_content = fetch_article_content(article['link'])
            if article_content:
                print(f"  Fetched full article content ({len(article_content)} chars)")
            else:
                print(f"  Could not fetch full content, using abstract only")

            try:
                analysis, call_cost = analyze_article_detailed(
                    client=detailed_llm_client,
                    model=config.DETAILED_LLM_MODEL,
                    article_title=article["title"],
                    article_abstract=article["summary"],
                    article_content=article_content or "",
                    user_interests=config.USER_INTERESTS
                )

                if call_cost:
                    cost_summary.add_call(call_cost)

                comment_text = f"""Literature Review Analysis

**Contribution Type:** {analysis.contribution_type}

**Problem/Purpose:** {analysis.problem_or_purpose}

**Key Findings:**
{analysis.key_findings}

**Methods & Evaluations:** {analysis.methods_and_evaluations}

**Data & Datasets:** {analysis.data_and_datasets}

**Broader Implications:** {analysis.broader_implications}

**Limitations:** {analysis.limitations}"""

                article["detailed_analysis"] = comment_text
                print(f"  Detailed analysis completed")

            except Exception as e:
                print(f"  Error analyzing article: {str(e)}")

    all_articles = priority_articles + relevant_articles
    with open("data/articles.json", "w") as f:
        json.dump(all_articles, f, indent=2)

    print("\nGenerating HTML digest...")
    output_path = generate_html_digest(all_articles)
    save_last_run_time()
    print(f"\nDigest written to {output_path}")

    print(cost_summary.format_summary())


if __name__ == "__main__":
    main()
