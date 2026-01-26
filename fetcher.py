"""RSS feed fetcher using feedparser."""

import feedparser
from typing import List, Dict


def fetch_rss_feeds(feed_urls: List[str]) -> List[Dict[str, str]]:
    """
    Fetch articles from multiple RSS feeds.
    
    Args:
        feed_urls: List of RSS feed URLs to fetch
        
    Returns:
        List of article dictionaries with title, abstract/summary, and link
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
                article = {
                    "title": entry.get("title", "No title"),
                    "abstract": entry.get("summary", entry.get("description", "No description available")),
                    "link": entry.get("link", ""),
                    "source": feed.feed.get("title", feed_url),
                }
                articles.append(article)
                
        except Exception as e:
            print(f"Error fetching feed {feed_url}: {str(e)}")
            continue
    
    print(f"Total articles fetched: {len(articles)}")
    return articles
