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
        articles: List of relevant articles with title, summary, link, source, categories, and feed_name
        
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
    
    # Collect all unique labels that will be needed
    all_labels = {"Reading"}  # Always include Reading label
    for article in articles:
        # Add feed name as label if present
        if article.get("feed_name"):
            all_labels.add(article["feed_name"])
        # Add all categories as labels
        for category in article.get("categories", []):
            all_labels.add(category)
    
    # Ensure all labels exist
    print(f"Ensuring {len(all_labels)} labels exist...")
    for label in all_labels:
        _ensure_label_exists(api_token, label)
    
    success_count = 0
    failed_count = 0
    
    for article in articles:
        try:
            # Build list of labels for this article
            article_labels = ["Reading"]
            
            # Add feed name as label
            if article.get("feed_name"):
                article_labels.append(article["feed_name"])
            
            # Add category labels
            for category in article.get("categories", []):
                article_labels.append(category)
            
            # Create task with article title
            task_data = {
                "content": article["title"],
                "description": f"{article['summary']}\n\nSource: {article['source']}\nLink: {article['link']}",
                "due_string": "today",
                "labels": article_labels
            }
            
            response = requests.post(
                f"{base_url}/tasks",
                headers=headers,
                json=task_data,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                try:
                    task_id = response.json().get("id")
                except (ValueError, KeyError):
                    # Failed to parse task ID, task created but can't add comment
                    task_id = None
                
                success_count += 1
                label_str = ", ".join(article_labels)
                print(f"  ✓ Created task: {article['title'][:50]}... (labels: {label_str})")
                
                # Add detailed analysis as comment if available
                if article.get("detailed_analysis") and task_id:
                    add_task_comment(api_token, task_id, article["detailed_analysis"])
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
        
        response = requests.post(
            f"{base_url}/comments",
            headers=headers,
            json=comment_data,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            print(f"    ✓ Added literature review analysis as comment")
            return True
        else:
            print(f"    ✗ Failed to add comment: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"    ✗ Error adding comment: {str(e)}")
        return False
