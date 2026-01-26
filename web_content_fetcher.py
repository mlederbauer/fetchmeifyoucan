"""Web content fetcher for extracting full article text from URLs."""

import requests
from bs4 import BeautifulSoup
from typing import Optional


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
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=timeout)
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
