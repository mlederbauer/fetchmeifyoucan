"""ChemRxiv metadata via Crossref.

ChemRxiv's own API is Cloudflare-gated since Jan 2026 (Wiley migration).
Crossref indexes every ChemRxiv preprint by DOI prefix 10.26434, no bot
protection, and — unlike what some sources claim — DOES carry JATS-formatted
abstracts for ChemRxiv items.
"""

import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict

import requests


BASE_URL = "https://api.crossref.org/works"
CHEMRXIV_PREFIX = "10.26434"
# Polite pool: faster, more reliable. Update email if you want bounce notices.
USER_AGENT = (
    "fetchmeifyoucan/0.1 "
    "(https://github.com/mlederbauer/fetchmeifyoucan; "
    "mailto:magled@mit.edu)"
)

_JATS_TAG_RE = re.compile(r"<[^>]+>")


def _strip_jats(text: str) -> str:
    """Strip JATS XML tags and normalize whitespace."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", _JATS_TAG_RE.sub("", text)).strip()


def fetch_chemrxiv(since_date: Optional[datetime] = None) -> List[Dict]:
    """Fetch ChemRxiv preprints via Crossref API.

    Args:
        since_date: Filter to papers posted on or after this date.
                    Defaults to 2 days ago.

    Returns:
        List of article dicts compatible with the rest of the pipeline.
    """
    if since_date:
        date_from = since_date.strftime("%Y-%m-%d")
    else:
        date_from = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
    date_to = datetime.now().strftime("%Y-%m-%d")

    print(f"  ChemRxiv: fetching papers {date_from} → {date_to} via Crossref")

    papers = []
    cursor = "*"
    while True:
        try:
            response = requests.get(
                BASE_URL,
                params={
                    "filter": (
                        f"prefix:{CHEMRXIV_PREFIX},"
                        f"from-posted-date:{date_from},"
                        f"until-posted-date:{date_to}"
                    ),
                    "rows": 1000,
                    "cursor": cursor,
                    "select": "DOI,title,author,posted,URL,abstract,subject",
                },
                headers={"User-Agent": USER_AGENT},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json().get("message", {})
            items = data.get("items", [])
            if not items:
                break

            for item in items:
                paper = _item_to_article(item)
                if paper:
                    papers.append(paper)

            next_cursor = data.get("next-cursor")
            if not next_cursor or next_cursor == cursor:
                break
            cursor = next_cursor

        except Exception as e:
            print(f"  Error fetching ChemRxiv: {e}")
            break

    print(f"  ChemRxiv: fetched {len(papers)} papers")
    return papers


def _item_to_article(item: dict) -> Optional[Dict]:
    title_list = item.get("title") or []
    title = title_list[0].replace("\n", " ").strip() if title_list else ""
    if not title:
        return None

    authors = []
    for a in item.get("author", []):
        name = f"{a.get('given', '')} {a.get('family', '')}".strip()
        if name:
            authors.append(name)

    url = item.get("URL") or f"https://doi.org/{item.get('DOI', '')}"

    # date-parts: [[2026, 5, 3]] → "2026-05-03"
    date_parts = ((item.get("posted") or {}).get("date-parts") or [[]])[0]
    if date_parts:
        published = "-".join(
            f"{p:02d}" if i > 0 else str(p) for i, p in enumerate(date_parts)
        )
    else:
        published = ""

    abstract = _strip_jats(item.get("abstract", ""))

    return {
        "title": title,
        "abstract": abstract,
        "link": url,
        "source": "ChemRxiv",
        "feed_config": {
            "name": "ChemRxiv",
            "filter": True,
        },
        "published": published,
        "author": ", ".join(authors),
    }
