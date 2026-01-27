"""Main orchestration script for RSS feed aggregator."""

import config
from fetcher import fetch_rss_feeds
from llm_client import (
    create_llm_client,
    filter_article,
    filter_article_huggingface,
    analyze_article_detailed,
    analyze_article_detailed_huggingface
)
from todoist_client import create_todoist_tasks
from timestamp_tracker import get_last_run_time, save_last_run_time
from web_content_fetcher import fetch_article_content
from cost_tracker import CostSummary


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
    
    # Initialize cost tracking
    cost_summary = CostSummary()
    
    # Initialize LLM client for OpenAI-compatible providers
    llm_client = None
    if provider != "huggingface":
        llm_client = create_llm_client(config.LLM_API_KEY, config.LLM_BASE_URL)
    
    relevant_articles = []
    for i, article in enumerate(articles, 1):
        print(f"Processing article {i}/{len(articles)}: {article['title'][:50]}...")
        
        # Get feed configuration
        feed_config = article.get("feed_config", {})
        should_filter = feed_config.get("filter", True)
        
        # Check if article should bypass LLM filtering
        if not should_filter:
            # Skip LLM filtering for feeds with filter=false
            print(f"  ✓ Auto-saved (no-filter feed: {article['source']})")
            relevant_articles.append({
                "title": article["title"],
                "summary": article.get("abstract", "No summary available"),
                "link": article["link"],
                "source": article["source"],
                "categories": [],  # No categories assigned for no-filter feeds
                "feed_name": article["source"]
            })
            continue
        
        # Use appropriate filtering method based on provider
        if provider == "huggingface":
            result, call_cost = filter_article_huggingface(
                token=config.HUGGINGFACE_TOKEN,
                model=config.HUGGINGFACE_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS,
                categories=config.CATEGORIES,
                feed_name=article["source"]
            )
        else:
            result, call_cost = filter_article(
                client=llm_client,
                model=config.LLM_MODEL,
                article_title=article["title"],
                article_abstract=article["abstract"],
                user_interests=config.USER_INTERESTS,
                categories=config.CATEGORIES,
                feed_name=article["source"]
            )
        
        # Track cost if available
        if call_cost:
            cost_summary.add_call(call_cost)
        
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
    
    # Step 3: Perform detailed analysis for relevant articles
    if relevant_articles:
        print(f"\nStep 3: Performing detailed analysis on {len(relevant_articles)} relevant articles...")
        
        # Initialize LLM client for detailed analysis
        detailed_llm_client = None
        if provider != "huggingface":
            detailed_llm_client = create_llm_client(config.DETAILED_LLM_API_KEY, config.DETAILED_LLM_BASE_URL)
        
        for i, article in enumerate(relevant_articles, 1):
            print(f"Analyzing article {i}/{len(relevant_articles)}: {article['title'][:50]}...")
            
            # Fetch full article content
            article_content = fetch_article_content(article['link'])
            if article_content:
                print(f"  ✓ Fetched full article content ({len(article_content)} chars)")
            else:
                print(f"  ⚠ Could not fetch full content, using abstract only")
            
            # Perform detailed analysis
            try:
                if provider == "huggingface":
                    analysis, call_cost = analyze_article_detailed_huggingface(
                        token=config.DETAILED_HUGGINGFACE_TOKEN,
                        model=config.DETAILED_HUGGINGFACE_MODEL,
                        article_title=article["title"],
                        article_abstract=article["summary"],
                        article_content=article_content or "",
                        user_interests=config.USER_INTERESTS
                    )
                else:
                    analysis, call_cost = analyze_article_detailed(
                        client=detailed_llm_client,
                        model=config.DETAILED_LLM_MODEL,
                        article_title=article["title"],
                        article_abstract=article["summary"],
                        article_content=article_content or "",
                        user_interests=config.USER_INTERESTS
                    )
                
                # Track cost if available
                if call_cost:
                    cost_summary.add_call(call_cost)
                
                # Format the analysis as a comment
                comment_text = f"""📚 Literature Review Analysis

**TL;DR:** {analysis.tldr}

**Relevance to Interests:** {analysis.relevance_to_interests}

**Contribution Type:** {analysis.contribution_type}

**Problem/Purpose:** {analysis.problem_or_purpose}

**Key Findings:** {analysis.key_findings}

**Methods & Evaluations:** {analysis.methods_and_evaluations}

**Broader Implications:** {analysis.broader_implications}

**Limitations:** {analysis.limitations}"""
                
                article["detailed_analysis"] = comment_text
                print(f"  ✓ Detailed analysis completed")
                
            except Exception as e:
                print(f"  ✗ Error during detailed analysis: {str(e)}")
    
    # Step 4: Create Todoist tasks
    print("\nStep 4: Creating Todoist tasks...")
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
    
    # Display cost summary
    print(cost_summary.format_summary())


if __name__ == "__main__":
    main()
