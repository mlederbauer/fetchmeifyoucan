"""Timestamp tracking for weekly email scheduling."""

import json
import os
from datetime import datetime, timezone
from typing import Optional


TIMESTAMP_FILE = "last_run.json"


def get_last_run_time() -> Optional[datetime]:
    """
    Get the timestamp of the last successful task creation.
    
    Returns:
        datetime object of last run, or None if never run before
    """
    if not os.path.exists(TIMESTAMP_FILE):
        return None
    
    try:
        with open(TIMESTAMP_FILE, 'r') as f:
            data = json.load(f)
            timestamp_str = data.get('last_run')
            if timestamp_str:
                return datetime.fromisoformat(timestamp_str)
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        print(f"Warning: Could not read timestamp file: {e}")
        return None
    
    return None


def save_last_run_time(timestamp: Optional[datetime] = None) -> None:
    """
    Save the timestamp of the current successful task creation.
    
    Args:
        timestamp: datetime to save (defaults to current UTC time)
    """
    if timestamp is None:
        timestamp = datetime.now(timezone.utc)
    
    data = {
        'last_run': timestamp.isoformat(),
        'description': 'Timestamp of last successful Todoist task creation'
    }
    
    try:
        with open(TIMESTAMP_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Saved last run timestamp: {timestamp.isoformat()}")
    except Exception as e:
        print(f"Warning: Could not save timestamp file: {e}")
