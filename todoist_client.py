"""Todoist API client for creating tasks from articles.

Todoist API Rate Limits:
- Maximum 1000 requests per 15 minutes (900 seconds) per user
- Minimum recommended delay: 0.9 seconds between requests
- API returns 429 (Too Many Requests) when limit exceeded
"""

import requests
import time
from typing import List, Dict, Optional
from datetime import datetime


def _make_api_request_with_retry(
    method: str,
    url: str,
    headers: Dict[str, str],
    json_data: Optional[Dict] = None,
    max_retries: int = 5,
    initial_wait: float = 1.0
) -> requests.Response:
    """
    Make an API request with retry logic for rate limiting.
    
    Args:
        method: HTTP method (GET, POST, etc.)
        url: Full URL for the request
        headers: Request headers
        json_data: Optional JSON data for POST requests
        max_retries: Maximum number of retry attempts
        initial_wait: Initial wait time in seconds (doubles with each retry)
        
    Returns:
        Response object (may contain error status if all retries exhausted)
        
    Raises:
        requests.RequestException: If a network error occurs on the final retry
    """
    wait_time = initial_wait
    
    for attempt in range(max_retries):
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method.upper() == "POST":
                response = requests.post(url, headers=headers, json=json_data, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # If successful or client error (except 429), return immediately
            if response.status_code < 500 and response.status_code != 429:
                return response
            
            # Handle rate limiting (429) and server errors (5xx)
            if attempt < max_retries - 1:
                # Get Retry-After header if available
                retry_after = response.headers.get('Retry-After')
                if retry_after:
                    try:
                        wait_time = float(retry_after)
                    except ValueError:
                        pass  # Use current exponential backoff if header is not a number
                
                print(f"    Rate limited (429) or server error ({response.status_code}). Retrying in {wait_time:.1f}s... (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
                
                # Only apply exponential backoff if we didn't use Retry-After header
                if not retry_after:
                    wait_time *= 2
            else:
                return response  # Return the error response on final attempt
            
        except requests.RequestException as e:
            if attempt < max_retries - 1:
                print(f"    Request failed: {str(e)}. Retrying in {wait_time:.1f}s... (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
                wait_time *= 2
            else:
                raise


def _ensure_label_exists(api_token: str, label_name: str) -> bool:
    """
    Ensure a label exists in Todoist, creating it if necessary.
    
    Args:
        api_token: Todoist API token
        label_name: Name of the label to ensure exists
        
    Returns:
        True if label exists or was created successfully, False otherwise
    """
    base_url = "https://api.todoist.com/rest/v2"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    # First, check if the label already exists
    try:
        response = _make_api_request_with_retry(
            method="GET",
            url=f"{base_url}/labels",
            headers=headers
        )
        
        if response.status_code == 200:
            labels = response.json()
            for label in labels:
                if label.get("name", "").lower() == label_name.lower():
                    return True
        elif response.status_code == 410:
            print(f"Warning: Labels API endpoint returned 410 (Gone). This may indicate:")
            print(f"  - Your Todoist API token doesn't have permission to access labels")
            print(f"  - The labels endpoint has been deprecated or changed")
            print(f"  - Your Todoist account plan may not support labels")
            print(f"  Please check: https://todoist.com/app/settings/integrations/developer")
            print(f"  Tasks will be created without labels.")
            return False
        else:
            print(f"Warning: Could not fetch labels: {response.status_code}")
        
        # Label doesn't exist, create it
        create_response = _make_api_request_with_retry(
            method="POST",
            url=f"{base_url}/labels",
            headers=headers,
            json_data={"name": label_name}
        )
        
        if create_response.status_code in [200, 201]:
            return True
        elif create_response.status_code == 410:
            print(f"Warning: Cannot create label '{label_name}': Labels API returned 410 (Gone)")
            print(f"  Tasks will be created without this label.")
            return False
        else:
            print(f"Failed to create label '{label_name}': {create_response.status_code}")
            return False
            
    except Exception as e:
        print(f"Error ensuring label exists: {str(e)}")
        return False


def create_todoist_tasks(
    api_token: str,
    articles: List[Dict[str, str]],
    rate_limit_delay: float = 1.0
) -> bool:
    """
    Create Todoist tasks from filtered articles.
    
    Args:
        api_token: Todoist API token
        articles: List of relevant articles with title, summary, link, source, categories, and feed_name
        rate_limit_delay: Delay in seconds between API calls to avoid rate limiting (default: 1.0s)
                         Todoist API limit: 1000 requests per 15 minutes (0.9s minimum delay)
                         Set to 0 to disable rate limiting (not recommended for large batches)
        
    Returns:
        True if tasks created successfully, False otherwise
    """
    if not articles:
        print("No articles to create tasks for.")
        return True
    
    # Validate rate_limit_delay
    if rate_limit_delay < 0:
        raise ValueError(f"rate_limit_delay must be non-negative, got {rate_limit_delay}")
    
    if rate_limit_delay == 0:
        print("Warning: Rate limiting disabled (rate_limit_delay=0). This may cause 429 errors for large batches.")
    elif rate_limit_delay < 0.9:
        print(f"Warning: rate_limit_delay={rate_limit_delay}s is below Todoist's recommended minimum of 0.9s (1000 requests/15min limit). May cause 429 errors.")
    
    base_url = "https://api.todoist.com/rest/v2"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    # Collect all unique labels that will be needed
    all_labels = {"Reading"}  # Always include Reading label
    for article in articles:
        # Add feed name as label if present
        if article.get("feed_name"):
            all_labels.add(article["feed_name"])
        # Add all categories as labels
        for category in article.get("categories", []):
            all_labels.add(category)
    
    # Ensure all labels exist with rate limiting
    # Track which labels are available (handle 410 errors gracefully)
    available_labels = set()
    labels_unavailable = False
    
    for i, label in enumerate(all_labels):
        if i > 0:
            time.sleep(rate_limit_delay)  # Rate limit between label creation
        if _ensure_label_exists(api_token, label):
            available_labels.add(label)
        else:
            labels_unavailable = True
    
    # If no labels could be created (likely 410 error), warn user but continue
    if labels_unavailable:
        if len(available_labels) == 0:
            print("\nWarning: Unable to use labels (API returned 410 errors).")
            print("This typically means your Todoist API token doesn't have permission to manage labels,")
            print("or your Todoist plan doesn't support labels.")
            print("Tasks will be created WITHOUT labels.")
            print("To fix this:")
            print("  1. Get a new API token from: https://todoist.com/app/settings/integrations/developer")
            print("  2. Ensure your Todoist plan supports labels")
            print("  3. Check that the token has 'data:read_write' scope\n")
        else:
            print(f"\nWarning: Some labels could not be created. Available labels: {len(available_labels)}/{len(all_labels)}\n")
    
    success_count = 0
    failed_count = 0
    
    for i, article in enumerate(articles):
        try:
            # Rate limiting: Wait between task creation requests
            if i > 0:
                time.sleep(rate_limit_delay)
            
            # Build list of labels for this article (only use available labels)
            article_labels = []
            
            # Add Reading label if available
            if "Reading" in available_labels:
                article_labels.append("Reading")
            
            # Add feed name as label if available
            if article.get("feed_name") and article["feed_name"] in available_labels:
                article_labels.append(article["feed_name"])
            
            # Add category labels if available
            for category in article.get("categories", []):
                if category in available_labels:
                    article_labels.append(category)
            
            # Create task with article title
            # Build description with author if available
            description_parts = [article['summary'], ""]  # Add empty string for blank line
            
            # Add author before source if available
            author = article.get("author", "")
            if author:
                description_parts.append(f"Authors: {author}")
            
            description_parts.append(f"Source: {article['source']}")
            description_parts.append(f"Link: {article['link']}")
            
            task_data = {
                "content": article["title"],
                "description": "\n".join(description_parts),
                "due_string": "today",
                "labels": article_labels
            }
            
            response = _make_api_request_with_retry(
                method="POST",
                url=f"{base_url}/tasks",
                headers=headers,
                json_data=task_data
            )
            
            if response.status_code in [200, 201]:
                try:
                    task_id = response.json().get("id")
                except (ValueError, KeyError):
                    task_id = None
                
                success_count += 1
                print(f"  Created task: {article['title'][:50]}...")
                
                # Add detailed analysis as comment if available
                if article.get("detailed_analysis") and task_id:
                    # Rate limit before adding comment
                    time.sleep(rate_limit_delay)
                    add_task_comment(api_token, task_id, article["detailed_analysis"])
            elif response.status_code == 410:
                failed_count += 1
                print(f"  Failed to create task: {article['title'][:50]}...")
                print(f"  Error: 410 (Gone) - The tasks API endpoint may be deprecated or unavailable")
                print(f"  This typically indicates:")
                print(f"    - Your Todoist API token is invalid or expired")
                print(f"    - The API endpoint structure has changed")
                print(f"    - Your Todoist account may have restrictions")
                print(f"  Please get a new API token from: https://todoist.com/app/settings/integrations/developer")
            else:
                failed_count += 1
                print(f"  Failed to create task: {article['title'][:50]}...")
                print(f"  Error: {response.status_code}")
                if response.status_code == 403:
                    print(f"  403 Forbidden: Check API token permissions or quota limits")
                
        except Exception as e:
            failed_count += 1
            print(f"  Error creating task for '{article['title'][:50]}...': {str(e)}")
    
    print(f"\nTodoist tasks created: {success_count} succeeded, {failed_count} failed")
    
    # Return True if at least one task was created successfully
    return success_count > 0


def add_task_comment(api_token: str, task_id: str, comment_text: str) -> bool:
    """
    Add a comment to a Todoist task.
    
    Args:
        api_token: Todoist API token
        task_id: ID of the task to comment on
        comment_text: Text content of the comment
        
    Returns:
        True if comment added successfully, False otherwise
    """
    base_url = "https://api.todoist.com/rest/v2"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    try:
        comment_data = {
            "task_id": task_id,
            "content": comment_text
        }
        
        response = _make_api_request_with_retry(
            method="POST",
            url=f"{base_url}/comments",
            headers=headers,
            json_data=comment_data
        )
        
        if response.status_code in [200, 201]:
            return True
        elif response.status_code == 410:
            print(f"  Failed to add comment: 410 (Gone) - Comments API endpoint may be unavailable")
            return False
        else:
            print(f"  Failed to add comment: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"  Error adding comment: {str(e)}")
        return False
