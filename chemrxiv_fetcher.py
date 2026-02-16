"""ChemRxiv API fetcher."""

from datetime import datetime, timedelta
from typing import List, Dict, Optional

import requests


# ChemRxiv API endpoint
API_URL = "https://chemrxiv.org/engage/chemrxiv/public-api/v1/items"
# Request timeout in seconds
REQUEST_TIMEOUT = 30


def fetch_chemrxiv(since_date: Optional[datetime] = None) -> List[Dict[str, str]]:
    """
    Fetch papers from ChemRxiv public API.
    
    Args:
        since_date: Optional datetime to filter papers published after this date
        
    Returns:
        List of article dictionaries compatible with the RSS feed format
    """
    papers = []
    skip = 0
    limit = 50

    # Use 2-day window to handle timezone edge cases
    # If since_date is provided, use it; otherwise default to last 2 days
    if since_date:
        date_from = since_date.strftime("%Y-%m-%d")
    else:
        date_from = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
    
    date_to = datetime.now().strftime("%Y-%m-%d")
    print(f"  ChemRxiv: fetching papers from {date_from} to {date_to}")

    while True:
        try:
            # Headers required to avoid 403 Forbidden errors
            # ChemRxiv API may require these specific headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
                'Accept': 'application/json',
                'Accept-Language': 'en-US,en;q=0.9',
                'Referer': 'https://chemrxiv.org/',
                'Origin': 'https://chemrxiv.org'
            }
            
            response = requests.get(
                API_URL,
                params={
                    "searchDateFrom": date_from,
                    "searchDateTo": date_to,
                    "limit": limit,
                    "skip": skip,
                },
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()

            items = data.get("itemHits", [])
            if not items:
                break

            for item in items:
                item_data = item.get("item", item)

                # Extract authors
                authors = []
                for author in item_data.get("authors", []):
                    name = f"{author.get('firstName', '')} {author.get('lastName', '')}".strip()
                    if name:
                        authors.append(name)

                # Build URL from DOI or ID
                doi = item_data.get("doi", "")
                item_id = item_data.get("id", "")
                url = f"https://doi.org/{doi}" if doi else f"https://chemrxiv.org/engage/chemrxiv/article-details/{item_id}"

                # Get published date
                published_str = item_data.get("publishedDate", "")
                published_date = None
                if published_str:
                    try:
                        # Parse ISO 8601 format date, handling 'Z' suffix
                        if published_str.endswith('Z'):
                            published_str = published_str[:-1] + '+00:00'
                        published_date = datetime.fromisoformat(published_str)
                    except (ValueError, AttributeError):
                        # If parsing fails, continue without a date
                        pass

                # Format article in the same structure as RSS feed articles
                article = {
                    "title": item_data.get("title", "").replace("\n", " "),
                    "abstract": item_data.get("abstract", ""),
                    "link": url,
                    "source": "ChemRxiv",
                    "feed_config": {
                        "name": "ChemRxiv",
                        "filter": True,  # Enable LLM filtering by default
                    },
                    "published": published_date.isoformat() if published_date else None,
                    "author": ", ".join(authors),
                }
                papers.append(article)

            # Check if more pages
            if len(items) < limit:
                break
            skip += limit

        except Exception as e:
            print(f"Error fetching ChemRxiv (skip={skip}, limit={limit}): {e}")
            break

    print(f"  ChemRxiv: fetched {len(papers)} papers")
    return papers
