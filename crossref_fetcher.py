"""Fetch recent articles from CrossRef API by journal ISSN."""

import re
import requests
from typing import List, Dict, Optional
from datetime import datetime, timezone


_SESSION = requests.Session()
_SESSION.headers["User-Agent"] = "fetchmeifyoucan/1.0 (mailto:magled@mit.edu)"


def _to_datetime(date_parts: list) -> Optional[datetime]:
    try:
        parts = date_parts[0]
        return datetime(*parts, tzinfo=timezone.utc)
    except Exception:
        return None


def fetch_crossref_journals(journal_configs: List[Dict], since_date: Optional[datetime] = None) -> List[Dict]:
    """Fetch articles for a list of CrossRef journal configs.

    Each config must have: issn, name, filter (same shape as RSS feed configs).
    Returns article dicts compatible with fetch_rss_feeds output.
    """
    articles = []

    for cfg in journal_configs:
        issn = cfg["issn"]
        name = cfg["name"]

        params = {
            "rows": 50,
            "sort": "published",
            "order": "desc",
            "select": "title,abstract,DOI,published,author,published-print,published-online",
        }
        if since_date:
            since_str = since_date.strftime("%Y-%m-%d")
            params["filter"] = f"from-pub-date:{since_str}"

        try:
            print(f"Fetching CrossRef: {issn} (name: {name})")
            r = _SESSION.get(
                f"https://api.crossref.org/journals/{issn}/works",
                params=params,
                timeout=20,
            )
            r.raise_for_status()
            items = r.json()["message"]["items"]

            for item in items:
                title_parts = item.get("title", [])
                if not title_parts:
                    continue
                title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title_parts[0])).strip()

                # Skip editorial mastheads / front matter
                if any(skip in title.lower() for skip in ["masthead", "front matter", "table of contents", "correction"]):
                    continue

                doi = item.get("DOI", "")
                link = f"https://doi.org/{doi}" if doi else ""

                abstract = item.get("abstract", "")
                if abstract:
                    abstract = re.sub(r"<[^>]+>", " ", abstract).strip()

                authors = item.get("author", [])
                author_str = ", ".join(
                    f"{a.get('given', '')} {a.get('family', '')}".strip()
                    for a in authors[:5]
                )

                pub_date = None
                for date_field in ("published", "published-online", "published-print"):
                    dp = item.get(date_field, {}).get("date-parts")
                    if dp:
                        pub_date = _to_datetime(dp)
                        break

                articles.append({
                    "title": title,
                    "abstract": abstract or "No abstract available",
                    "link": link,
                    "source": name,
                    "feed_config": cfg,
                    "published": pub_date.isoformat() if pub_date else None,
                    "author": author_str,
                })

        except Exception as e:
            print(f"Error fetching CrossRef {issn}: {e}")

    return articles
