"""RSS feed fetcher using feedparser."""

import feedparser
from typing import List, Dict, Optional
from datetime import datetime
import time


def fetch_rss_feeds(feed_urls: List[str], since_date: Optional[datetime] = None) -> List[Dict[str, str]]:
    """
    Fetch articles from multiple RSS feeds.
    
    Args:
        feed_urls: List of RSS feed URLs to fetch
        since_date: Optional datetime to filter articles published after this date
        
    Returns:
        List of article dictionaries with title, abstract/summary, link, and published date
    """
    articles = []
    
    for feed_url in feed_urls:
        try:
            print(f"Fetching feed: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            # Check for parse errors or empty feeds
            if feed.bozo:
                print(f"Warning: Feed {feed_url} has parse errors: {feed.get('bozo_exception', 'Unknown error')}")
            
            if not feed.entries:
                print(f"Warning: No entries found in feed {feed_url}")
                continue
            
            for entry in feed.entries:
                # Get published date
                published_date = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    try:
                        published_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
                    except (ValueError, OverflowError):
                        pass
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    try:
                        published_date = datetime.fromtimestamp(time.mktime(entry.updated_parsed))
                    except (ValueError, OverflowError):
                        pass
                
                # Filter by date if since_date is provided
                if since_date and published_date:
                    # Make both timezone-aware or both naive for comparison
                    if since_date.tzinfo is not None and published_date.tzinfo is None:
                        # If since_date is aware and published_date is naive, assume published_date is UTC
                        from datetime import timezone
                        published_date = published_date.replace(tzinfo=timezone.utc)
                    elif since_date.tzinfo is None and published_date.tzinfo is not None:
                        # If since_date is naive and published_date is aware, remove timezone
                        published_date = published_date.replace(tzinfo=None)
                    
                    if published_date < since_date:
                        continue  # Skip articles older than since_date
                
                article = {
                    "title": entry.get("title", "No title"),
                    "abstract": entry.get("summary", entry.get("description", "No description available")),
                    "link": entry.get("link", ""),
                    "source": feed.feed.get("title", feed_url),
                    "published": published_date.isoformat() if published_date else None,
                }
                articles.append(article)
                
        except Exception as e:
            print(f"Error fetching feed {feed_url}: {str(e)}")
            continue
    
    print(f"Total articles fetched: {len(articles)}")
    return articles
