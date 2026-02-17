"""bioRxiv API fetcher."""

from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional

import requests


def fetch_biorxiv_papers(since_date: Optional[datetime] = None) -> List[Dict[str, str]]:
    """
    Fetch articles from bioRxiv API.
    
    Args:
        since_date: Optional datetime to filter articles published after this date
        
    Returns:
        List of article dictionaries with title, abstract, link, published date, and feed metadata
    """
    API_URL = "https://api.biorxiv.org/details/biorxiv"
    articles = []
    
    # Try yesterday first (most common case), then today, then 2 days ago
    # (bioRxiv typically publishes papers with a 1-day delay)
    for days_ago in [1, 0, 2]:
        target_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        papers = _fetch_date(API_URL, target_date)
        if papers:
            print(f"  bioRxiv: fetching papers from {target_date}")
            # Filter by since_date if provided
            for paper in papers:
                if since_date and paper.get("published"):
                    try:
                        published_date = datetime.fromisoformat(paper["published"])
                        # Normalize timezones for comparison
                        if since_date.tzinfo is not None and published_date.tzinfo is None:
                            published_date = published_date.replace(tzinfo=timezone.utc)
                        elif since_date.tzinfo is None and published_date.tzinfo is not None:
                            published_date = published_date.replace(tzinfo=None)
                        
                        if published_date < since_date:
                            continue  # Skip articles older than since_date
                    except (ValueError, AttributeError):
                        pass  # If date parsing fails, include the article
                
                articles.append(paper)
            break
    
    return articles


def _fetch_date(api_url: str, date: str) -> List[Dict[str, str]]:
    """
    Fetch all papers from a specific date (handles pagination).
    
    Args:
        api_url: Base API URL for bioRxiv
        date: Date string in YYYY-MM-DD format
        
    Returns:
        List of article dictionaries
    """
    papers = []
    cursor = 0
    
    while True:
        try:
            url = f"{api_url}/{date}/{date}/{cursor}"
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            collection = data.get("collection", [])
            if not collection:
                break
            
            for item in collection:
                paper = {
                    "title": item.get("title", "").replace("\n", " "),
                    "abstract": item.get("abstract", ""),
                    "link": f"https://www.biorxiv.org/content/{item.get('doi', '')}v{item.get('version', '1')}",
                    "source": "bioRxiv",
                    "feed_config": {
                        "name": "bioRxiv",
                        "filter": True,
                        "categories": []
                    },
                    "published": item.get("date", ""),
                    "author": _parse_authors(item.get("authors", "")),
                }
                papers.append(paper)
            
            # Check if more pages (API returns 100 per page)
            if len(collection) < 100:
                break
            cursor += 100
            
        except Exception as e:
            print(f"Error fetching bioRxiv for date {date} at cursor {cursor}: {e}")
            break
    
    return papers


def _parse_authors(authors_str: str) -> str:
    """
    Parse author string (semicolon or comma separated).
    
    Args:
        authors_str: String containing author names
        
    Returns:
        Comma-separated string of author names
    """
    if not authors_str:
        return ""
    # bioRxiv API returns authors semicolon-separated
    if ";" in authors_str:
        authors = [a.strip() for a in authors_str.split(";") if a.strip()]
    else:
        authors = [a.strip() for a in authors_str.split(",") if a.strip()]
    return ", ".join(authors)
