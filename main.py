"""Main orchestration script for RSS feed aggregator."""

import config
from fetcher import fetch_rss_feeds
from llm_client import create_llm_client, filter_article, filter_article_huggingface
from mailer import send_email_digest
from timestamp_tracker import get_last_run_time, save_last_run_time


def main():
    """
    Main workflow:
    1. Check last run time (for weekly scheduling)
    2. Fetch RSS feeds (only articles since last run)
    3. Filter articles using LLM
    4. Send email digest with relevant articles
    5. Save current timestamp for next run
    """
    print("=" * 60)
    print("RSS Feed Aggregator with LLM Filtering")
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
    
    if not config.SMTP_USERNAME or not config.SMTP_PASSWORD:
        print("Error: SMTP credentials not set in environment variables")
        return
    
    if not config.EMAIL_FROM or not config.EMAIL_TO:
        print("Error: Email addresses not set in environment variables")
        return
    
    # Check last run time
    last_run = get_last_run_time()
    if last_run:
        print(f"\nLast email sent: {last_run.strftime('%Y-%m-%d %H:%M:%S')}")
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
        
        # Use appropriate filtering method based on provider
        if provider == "huggingface":
            result = filter_article_huggingface(
                token=config.HUGGINGFACE_TOKEN,
                model=config.HUGGINGFACE_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS
            )
        else:
            result = filter_article(
                client=llm_client,
                model=config.LLM_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS
            )
        
        if result.relevant:
            relevant_articles.append({
                "title": article["title"],
                "summary": result.summary,
                "link": article["link"],
                "source": article["source"]
            })
            print(f"  ✓ Relevant")
        else:
            print(f"  ✗ Not relevant")
    
    print(f"\nFound {len(relevant_articles)} relevant articles out of {len(articles)}")
    
    # Step 3: Send email digest
    print("\nStep 3: Sending email digest...")
    success = send_email_digest(
        smtp_server=config.SMTP_SERVER,
        smtp_port=config.SMTP_PORT,
        username=config.SMTP_USERNAME,
        password=config.SMTP_PASSWORD,
        from_email=config.EMAIL_FROM,
        to_email=config.EMAIL_TO,
        articles=relevant_articles
    )
    
    if success:
        # Save timestamp after successful send
        save_last_run_time()
        print("\n" + "=" * 60)
        print("✓ Digest sent successfully!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("✗ Failed to send digest")
        print("=" * 60)


if __name__ == "__main__":
    main()
