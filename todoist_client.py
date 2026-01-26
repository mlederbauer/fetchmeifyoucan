"""Todoist API client for creating tasks from articles."""

import requests
from typing import List, Dict, Optional
from datetime import datetime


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
        response = requests.get(
            f"{base_url}/labels",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            labels = response.json()
            for label in labels:
                if label.get("name", "").lower() == label_name.lower():
                    print(f"Label '{label_name}' already exists")
                    return True
        else:
            print(f"Warning: Could not fetch labels: {response.status_code}")
            # Continue to try creating the label anyway
        
        # Label doesn't exist, create it
        print(f"Creating label '{label_name}'...")
        create_response = requests.post(
            f"{base_url}/labels",
            headers=headers,
            json={"name": label_name},
            timeout=10
        )
        
        if create_response.status_code in [200, 201]:
            print(f"  ✓ Label '{label_name}' created successfully")
            return True
        else:
            print(f"  ✗ Failed to create label '{label_name}': {create_response.status_code} - {create_response.text}")
            return False
            
    except Exception as e:
        print(f"Error ensuring label exists: {str(e)}")
        return False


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
    
    # Ensure the "Reading" label exists
    use_label = _ensure_label_exists(api_token, "Reading")
    if not use_label:
        print("Warning: Could not ensure 'Reading' label exists. Tasks will be created without the label.")
    
    success_count = 0
    failed_count = 0
    
    for article in articles:
        try:
            # Create task with article title
            task_data = {
                "content": article["title"],
                "description": f"{article['summary']}\n\nSource: {article['source']}\nLink: {article['link']}",
                "due_string": "today"
            }
            
            # Only add label if it exists
            if use_label:
                task_data["labels"] = ["Reading"]
            
            response = requests.post(
                f"{base_url}/tasks",
                headers=headers,
                json=task_data,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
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
