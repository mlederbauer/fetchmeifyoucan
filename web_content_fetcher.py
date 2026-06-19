"""Web content fetcher for extracting full article text from URLs."""

import requests
from bs4 import BeautifulSoup
from typing import Optional
from urllib.parse import urlparse

# Domains that block scraping — skip silently, abstract-only analysis still works.
_BLOCKED_DOMAINS = {
    "chemrxiv.org",
    "pubs.acs.org",
    "www.science.org",
    "www.nature.com",
    "onlinelibrary.wiley.com",
    "pubs.rsc.org",
    "link.springer.com",
}


def fetch_article_content(url: str, timeout: int = 15) -> Optional[str]:
    """
    Fetch the full text content from a webpage URL.
    
    Args:
        url: URL of the article to fetch
        timeout: Request timeout in seconds
        
    Returns:
        Extracted text content or None if fetch fails
    """
    try:
        # Validate URL to prevent SSRF attacks
        parsed_url = urlparse(url)
        if parsed_url.scheme not in ['http', 'https']:
            print(f"Error: Invalid URL scheme '{parsed_url.scheme}' for {url}")
            return None
        
        # Skip domains that block scraping (403) — abstract-only analysis still works.
        if parsed_url.hostname and parsed_url.hostname.lower() in _BLOCKED_DOMAINS:
            return None

        # Block requests to private/internal IP ranges
        if parsed_url.hostname:
            hostname_lower = parsed_url.hostname.lower()
            # Block localhost, local addresses, and private IP ranges
            blocked_patterns = [
                'localhost', '127.', '0.0.0.0', '::1',
                '10.', '172.16.', '172.17.', '172.18.', '172.19.',
                '172.20.', '172.21.', '172.22.', '172.23.', '172.24.',
                '172.25.', '172.26.', '172.27.', '172.28.', '172.29.',
                '172.30.', '172.31.', '192.168.', '169.254.'
            ]
            if any(hostname_lower.startswith(pattern) for pattern in blocked_patterns):
                print(f"Error: Blocked private/internal URL {url}")
                return None
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=timeout)
        if response.status_code == 403:
            return None
        # Also check final URL after redirects against blocked domains.
        final_host = urlparse(response.url).hostname or ""
        if final_host.lower() in _BLOCKED_DOMAINS:
            return None
        response.raise_for_status()
        
        # Parse HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "header", "footer", "aside"]):
            script.decompose()
        
        # Get text from common article containers
        article_text = None
        
        # Try common article selectors
        for selector in ['article', 'main', '.article-content', '.post-content', '#content']:
            element = soup.select_one(selector)
            if element:
                article_text = element.get_text(separator=' ', strip=True)
                break
        
        # Fallback to body if no article container found
        if not article_text:
            body = soup.find('body')
            if body:
                article_text = body.get_text(separator=' ', strip=True)
        
        # Clean up whitespace
        if article_text:
            # Replace multiple spaces/newlines with single space
            article_text = ' '.join(article_text.split())
            # Limit to reasonable length (e.g., 50000 characters)
            if len(article_text) > 50000:
                article_text = article_text[:50000]
        
        return article_text
        
    except Exception as e:
        print(f"Error fetching article content from {url}: {str(e)}")
        return None
