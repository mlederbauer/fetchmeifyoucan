"""OpenReview fetcher for workshop papers.

Fetches papers from explicitly configured venue IDs (see configs/feeds.yaml
openreview_venues:). Run openreview_discover.py first to find venue IDs.
"""

import os
from datetime import datetime, timezone
from typing import Optional, List, Dict

import openreview


def _get_client() -> openreview.api.OpenReviewClient:
    username = os.environ.get("OPENREVIEW_USERNAME", "")
    password = os.environ.get("OPENREVIEW_PASSWORD", "")
    if not username or not password:
        raise ValueError("OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD must be set in .env")
    return openreview.api.OpenReviewClient(
        baseurl="https://api2.openreview.net",
        username=username,
        password=password,
    )


def _epoch_ms_to_date(cdate) -> str:
    if not cdate:
        return ""
    try:
        return datetime.fromtimestamp(cdate / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    except (ValueError, TypeError, OSError):
        return ""


def fetch_openreview(
    venue_configs: List[Dict],
    since_date: Optional[datetime] = None,
) -> List[Dict]:
    """Fetch papers from OpenReview workshop venues.

    Args:
        venue_configs: List of dicts with keys: id, name, filter.
        since_date: Skip papers created before this date.

    Returns:
        List of article dicts compatible with the pipeline.
    """
    if not venue_configs:
        return []

    try:
        client = _get_client()
    except ValueError as e:
        print(f"  OpenReview: {e}")
        return []

    since_ms = int(since_date.timestamp() * 1000) if since_date else None

    papers = []
    for cfg in venue_configs:
        venue_id = cfg["id"]
        name = cfg.get("name", venue_id)
        try:
            notes = client.get_all_notes(content={"venueid": venue_id})
            count = 0
            for note in notes:
                # Date filter: cdate is epoch milliseconds
                if since_ms and note.cdate and note.cdate < since_ms:
                    continue

                content = note.content or {}
                title = (content.get("title") or {}).get("value", "")
                if not title:
                    continue

                authors = (content.get("authors") or {}).get("value", [])
                abstract = (content.get("abstract") or {}).get("value", "")
                keywords = (content.get("keywords") or {}).get("value", [])
                pdf_path = (content.get("pdf") or {}).get("value")

                forum_id = note.forum or note.id
                url = f"https://openreview.net/forum?id={forum_id}"
                pdf_url = f"https://openreview.net{pdf_path}" if pdf_path else ""

                papers.append({
                    "title": title.replace("\n", " "),
                    "abstract": abstract,
                    "link": url,
                    "source": name,
                    "feed_config": cfg,
                    "published": _epoch_ms_to_date(note.cdate),
                    "author": ", ".join(authors) if isinstance(authors, list) else "",
                    "pdf_url": pdf_url,
                    "categories": keywords if isinstance(keywords, list) else [],
                })
                count += 1

            print(f"  OpenReview {name}: {count} papers")
        except Exception as e:
            print(f"  OpenReview error for {venue_id}: {e}")

    # Deduplicate by URL
    seen: set = set()
    unique = []
    for p in papers:
        if p["link"] not in seen:
            seen.add(p["link"])
            unique.append(p)
    return unique
