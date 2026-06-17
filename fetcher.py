"""RSS feed fetcher using feedparser."""

import html
import re
import feedparser
import requests
from typing import List, Dict, Optional
from datetime import datetime, timezone
import time

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": "Mozilla/5.0 (compatible; fetchmeifyoucan/1.0)"})


def _fetch_feed(url: str):
    """Fetch feed via requests (handles cookies/redirects) then parse with feedparser."""
    try:
        resp = _SESSION.get(url, timeout=30, allow_redirects=True)
        resp.raise_for_status()
        return feedparser.parse(resp.content)
    except requests.RequestException:
        # Fall back to feedparser's own fetching
        return feedparser.parse(url)


def _clean_html_abstract(raw_text: str) -> str:
    """Strip HTML tags and journal metadata boilerplate from RSS abstracts.

    RSC and ACS feeds return HTML-formatted summaries with license text,
    journal names, DOIs, and TOC images instead of actual abstract text.
    """
    if not raw_text:
        return ""

    text = html.unescape(raw_text)
    text = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<img[^>]*>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<a[^>]*>(.*?)</a>', r'\1', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</(?:div|p)>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\n\s*\n', '\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = '\n'.join(line.strip() for line in text.split('\n')).strip()

    skip_patterns = [
        r'^Digital Discovery,?\s*\d{4}',
        r'^Chemical Science,?\s*\d{4}',
        r'^DOI:\s*10\.',
        r'^Open Access$',
        r'Creative Commons',
        r'^This article is licensed',
        r'^The content of this RSS Feed',
        r'^To cite this article',
        r'^Advance Article$',
        r'^Tutorial Review$',
        r'^Journal of Chemical Information',
        r'^Journal of Chemical Theory',
        r'^Journal of the American Chemical Society$',
        r'^ACS Central Science$',
        r'^ACS Catalysis$',
        r'^Journal of Medicinal Chemistry$',
        r'^The Journal of Organic Chemistry$',
        r'^Organic Letters$',
        r'^J\.\s*(Am\.|Med\.|Org\.)\s*Chem\.',
    ]
    lines = [
        line for line in text.split('\n')
        if line and not any(re.search(p, line, re.IGNORECASE) for p in skip_patterns)
    ]
    return '\n'.join(lines).strip()


def _extract_authors(entry) -> str:
    """
    Extract all author information from RSS feed entry.
    
    Args:
        entry: RSS feed entry object
        
    Returns:
        Comma-separated string of author names, or empty string if no authors found
    """
    # First, try to get the authors list (plural) which contains all authors
    authors = entry.get('authors', [])
    if authors:
        # Extract names from the authors list
        author_names = []
        for author in authors:
            if isinstance(author, dict):
                # Author is a dictionary with 'name' and possibly 'email'
                name = author.get('name', '').strip()
                if name:
                    author_names.append(name)
            elif isinstance(author, str):
                # In some cases, author might be a simple string
                author_names.append(author.strip())
        
        if author_names:
            return ', '.join(author_names)
    
    # Fall back to single author field (may only contain last author)
    # Try different common author field names
    for field in ['author', 'dc:creator', 'creator']:
        author = entry.get(field, '')
        if author:
            return author.strip()
    
    return ''


def _parse_entry_date(entry) -> Optional[datetime]:
    """
    Extract published date from RSS feed entry.
    
    Args:
        entry: RSS feed entry object
        
    Returns:
        datetime object or None if date cannot be parsed
    """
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
    return published_date


def _normalize_timezone(dt1: datetime, dt2: datetime) -> tuple[datetime, datetime]:
    """
    Normalize two datetime objects to have compatible timezones for comparison.
    
    Args:
        dt1: First datetime object
        dt2: Second datetime object
        
    Returns:
        Tuple of normalized datetime objects
    """
    # Make both timezone-aware or both naive for comparison
    if dt1.tzinfo is not None and dt2.tzinfo is None:
        # If dt1 is aware and dt2 is naive, assume dt2 is UTC
        dt2 = dt2.replace(tzinfo=timezone.utc)
    elif dt1.tzinfo is None and dt2.tzinfo is not None:
        # If dt1 is naive and dt2 is aware, remove timezone from dt2
        dt2 = dt2.replace(tzinfo=None)
    return dt1, dt2


def fetch_rss_feeds(feed_configs: List[Dict], since_date: Optional[datetime] = None) -> List[Dict[str, str]]:
    """
    Fetch articles from multiple RSS feeds.
    
    Args:
        feed_configs: List of feed configuration dictionaries with 'url', 'name', 'filter', and 'categories'
        since_date: Optional datetime to filter articles published after this date
        
    Returns:
        List of article dictionaries with title, abstract/summary, link, published date, and feed metadata
    """
    articles = []
    
    for feed_config in feed_configs:
        feed_url = feed_config['url']
        feed_name = feed_config['name']
        
        try:
            print(f"Fetching feed: {feed_url} (name: {feed_name})")
            feed = _fetch_feed(feed_url)
            
            # Check for parse errors or empty feeds
            if feed.bozo:
                print(f"Warning: Feed {feed_url} has parse errors: {feed.get('bozo_exception', 'Unknown error')}")
            
            if not feed.entries:
                print(f"Warning: No entries found in feed {feed_url}")
                continue
            
            for entry in feed.entries:
                # Get published date
                published_date = _parse_entry_date(entry)
                
                # Filter by date if since_date is provided
                if since_date and published_date:
                    normalized_since, normalized_published = _normalize_timezone(since_date, published_date)
                    if normalized_published < normalized_since:
                        continue  # Skip articles older than since_date
                
                # Extract author information from various possible fields
                author = _extract_authors(entry)
                
                raw_abstract = entry.get("summary", entry.get("description", ""))
                article = {
                    "title": entry.get("title", "No title"),
                    "abstract": _clean_html_abstract(raw_abstract) or "No description available",
                    "link": entry.get("link", ""),
                    "source": feed_name,  # Use the user-defined feed name
                    "feed_config": feed_config,  # Include full feed config for later use
                    "published": published_date.isoformat() if published_date else None,
                    "author": author,  # Add author information
                }
                articles.append(article)
                
        except Exception as e:
            print(f"Error fetching feed {feed_url}: {str(e)}")
            continue
    
    return articles
