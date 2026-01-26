"""Todoist API client for creating tasks from articles."""

import requests
from typing import List, Dict
from datetime import datetime


def create_todoist_tasks(
    api_token: str,
    articles: List[Dict[str, str]]
) -> bool:
    """
    Create Todoist tasks from filtered articles.
    
    Args:
        api_token: Todoist API token
        articles: List of relevant articles with title, summary, link, and source
        
    Returns:
        True if tasks created successfully, False otherwise
    """
    if not articles:
        print("No articles to create tasks for.")
        return True
    
    base_url = "https://api.todoist.com/rest/v2"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }
    
    success_count = 0
    failed_count = 0
    
    for article in articles:
        try:
            # Create task with article title
            task_data = {
                "content": article["title"],
                "description": f"{article['summary']}\n\nSource: {article['source']}\nLink: {article['link']}",
                "due_string": "today",
                "labels": ["Reading"]
            }
            
            response = requests.post(
                f"{base_url}/tasks",
                headers=headers,
                json=task_data,
                timeout=10
            )
            
            if response.status_code == 200:
                success_count += 1
                print(f"  ✓ Created task: {article['title'][:50]}...")
            else:
                failed_count += 1
                print(f"  ✗ Failed to create task: {article['title'][:50]}...")
                print(f"    Error: {response.status_code} - {response.text}")
                
        except Exception as e:
            failed_count += 1
            print(f"  ✗ Error creating task for '{article['title'][:50]}...': {str(e)}")
    
    print(f"\nTodoist tasks created: {success_count} succeeded, {failed_count} failed")
    
    # Return True if at least one task was created successfully
    return success_count > 0
