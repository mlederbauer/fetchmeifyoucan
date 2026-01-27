"""ChemRxiv fetcher using the chemrxiv Python API wrapper."""

import chemrxiv
from typing import List, Dict, Optional
from datetime import datetime, timezone


def fetch_chemrxiv_articles(
    feed_config: Dict,
    since_date: Optional[datetime] = None
) -> List[Dict[str, str]]:
    """
    Fetch articles from ChemRxiv using the Python API wrapper.
    
    Args:
        feed_config: Feed configuration dictionary with 'name', 'search_term', 'limit', and optional 'cutoff_date'
        since_date: Optional datetime to filter articles published after this date (from last_run.json)
        
    Returns:
        List of article dictionaries with title, abstract, link, published date, and feed metadata
    """
    articles = []
    
    feed_name = feed_config['name']
    search_term = feed_config.get('search_term', '')
    limit = feed_config.get('limit', 10)
    cutoff_date = feed_config.get('cutoff_date')  # Optional cutoff date from config
    
    # Determine date filtering strategy:
    # - Use cutoff_date for API filtering (if provided) to avoid 403 errors with recent dates
    # - Use since_date for local filtering after fetching
    # This prevents issues when since_date is very recent and ChemRxiv has no new articles yet
    
    api_filter_date = None  # Date to send to ChemRxiv API
    local_filter_date = since_date  # Date to use for local filtering after fetch
    
    if cutoff_date:
        try:
            api_filter_date = datetime.fromisoformat(cutoff_date.replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            pass
    
    try:
        print(f"Fetching ChemRxiv articles: {feed_name}")
        if search_term:
            print(f"  Search term: {search_term}")
        print(f"  Limit: {limit}")
        if api_filter_date:
            print(f"  API filtering from: {api_filter_date.isoformat()}")
        if local_filter_date:
            print(f"  Local filtering from: {local_filter_date.isoformat()}")
        
        # Create ChemRxiv client
        client = chemrxiv.Client()
        
        # Build search parameters
        search_params = {
            'term': search_term or '',
            'limit': limit,
            'sort': chemrxiv.SortCriterion.PUBLISHED_DATE_DESC
        }
        
        # Add date filter for API if available (use cutoff_date only to avoid recent date issues)
        if api_filter_date:
            # Convert to ISO format string for ChemRxiv API
            search_params['search_date_from'] = api_filter_date.isoformat()
        
        # Create search object
        search = chemrxiv.Search(**search_params)
        
        # Fetch results
        results = list(client.results(search))
        
        print(f"  Retrieved {len(results)} articles from ChemRxiv")
        
        # Convert results to article format
        for paper in results:
            # Parse published date
            published_date = None
            if hasattr(paper, 'published_date') and paper.published_date:
                try:
                    # Handle various date formats
                    if isinstance(paper.published_date, str):
                        published_date = datetime.fromisoformat(paper.published_date.replace('Z', '+00:00'))
                    elif isinstance(paper.published_date, datetime):
                        published_date = paper.published_date
                except (ValueError, AttributeError):
                    pass
            
            # Filter by date if needed (local filtering using since_date from last_run.json)
            if local_filter_date and published_date:
                # Normalize timezones for comparison
                filter_date_normalized = local_filter_date
                if local_filter_date.tzinfo is not None and published_date.tzinfo is None:
                    published_date = published_date.replace(tzinfo=timezone.utc)
                elif local_filter_date.tzinfo is None and published_date.tzinfo is not None:
                    filter_date_normalized = local_filter_date.replace(tzinfo=timezone.utc)
                
                if published_date < filter_date_normalized:
                    continue  # Skip articles older than local_filter_date
            
            # Build article dictionary
            article = {
                "title": paper.title if hasattr(paper, 'title') else "No title",
                "abstract": paper.abstract if hasattr(paper, 'abstract') else "No abstract available",
                "link": f"https://doi.org/{paper.doi}" if hasattr(paper, 'doi') and paper.doi else "",
                "source": feed_name,
                "feed_config": feed_config,
                "published": published_date.isoformat() if published_date else None,
            }
            articles.append(article)
            
    except Exception as e:
        print(f"Error fetching ChemRxiv feed {feed_name}: {str(e)}")
    
    print(f"Total ChemRxiv articles fetched: {len(articles)}")
    return articles
