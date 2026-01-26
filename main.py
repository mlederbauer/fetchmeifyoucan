"""Main orchestration script for RSS feed aggregator."""

import config
from fetcher import fetch_rss_feeds
from llm_client import create_llm_client, filter_article, filter_article_huggingface
from todoist_client import create_todoist_tasks
from timestamp_tracker import get_last_run_time, save_last_run_time


def main():
    """
    Main workflow:
    1. Check last run time (for weekly scheduling)
    2. Fetch RSS feeds (only articles since last run)
    3. Filter articles using LLM
    4. Create Todoist tasks with relevant articles
    5. Save current timestamp for next run
    """
    print("=" * 60)
    print("RSS Feed Aggregator with LLM Filtering and Todoist")
    print("=" * 60)
    
    # Validate configuration based on provider
    provider = config.LLM_PROVIDER.lower()
    
    if provider == "huggingface":
        if not config.HUGGINGFACE_TOKEN:
            print("Error: HUGGINGFACE_TOKEN not set in environment variables")
            return
        print(f"Using Hugging Face provider with model: {config.HUGGINGFACE_MODEL}")
    else:  # Default to openai
        if not config.LLM_API_KEY:
            print("Error: LLM_API_KEY not set in environment variables")
            return
        print(f"Using OpenAI-compatible provider with model: {config.LLM_MODEL}")
    
    if not config.TODOIST_API_TOKEN:
        print("Error: TODOIST_API_TOKEN not set in environment variables")
        return
    
    # Check last run time
    last_run = get_last_run_time()
    if last_run:
        print(f"\nLast run: {last_run.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Fetching articles published since then...")
    else:
        print("\nFirst run - fetching all available articles")
    
    # Step 1: Fetch RSS feeds
    print("\nStep 1: Fetching RSS feeds...")
    articles = fetch_rss_feeds(config.RSS_FEEDS, since_date=last_run)
    
    if not articles:
        print("No articles fetched. Exiting.")
        return
    
    # Step 2: Filter articles using LLM
    print(f"\nStep 2: Filtering {len(articles)} articles using LLM...")
    
    # Initialize LLM client for OpenAI-compatible providers
    llm_client = None
    if provider != "huggingface":
        llm_client = create_llm_client(config.LLM_API_KEY, config.LLM_BASE_URL)
    
    relevant_articles = []
    for i, article in enumerate(articles, 1):
        print(f"Processing article {i}/{len(articles)}: {article['title'][:50]}...")
        
        # Check if article source is in no-filter list
        if article["source"] in config.NO_FILTER_JOURNALS:
            # Skip LLM filtering for no-filter journals
            print(f"  ✓ Auto-saved (no-filter journal: {article['source']})")
            relevant_articles.append({
                "title": article["title"],
                "summary": article.get("abstract", "No summary available"),
                "link": article["link"],
                "source": article["source"],
                "categories": [],  # No categories assigned for no-filter journals
                "feed_name": article["source"]
            })
            continue
        
        # Use appropriate filtering method based on provider
        if provider == "huggingface":
            result = filter_article_huggingface(
                token=config.HUGGINGFACE_TOKEN,
                model=config.HUGGINGFACE_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS,
                categories=config.CATEGORIES,
                feed_name=article["source"]
            )
        else:
            result = filter_article(
                client=llm_client,
                model=config.LLM_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS,
                categories=config.CATEGORIES,
                feed_name=article["source"]
            )
        
        if result.relevant:
            relevant_articles.append({
                "title": article["title"],
                "summary": result.summary,
                "link": article["link"],
                "source": article["source"],
                "categories": result.categories,
                "feed_name": result.feed_name
            })
            cat_str = ", ".join(result.categories) if result.categories else "none"
            print(f"  ✓ Relevant (categories: {cat_str})")
        else:
            print(f"  ✗ Not relevant")
    
    print(f"\nFound {len(relevant_articles)} relevant articles out of {len(articles)}")
    
    # Step 3: Create Todoist tasks
    print("\nStep 3: Creating Todoist tasks...")
    success = create_todoist_tasks(
        api_token=config.TODOIST_API_TOKEN,
        articles=relevant_articles
    )
    
    if success:
        # Save timestamp after successful task creation
        save_last_run_time()
        print("\n" + "=" * 60)
        print("✓ Todoist tasks created successfully!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("✗ Failed to create Todoist tasks")
        print("=" * 60)


if __name__ == "__main__":
    main()
