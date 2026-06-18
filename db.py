"""Article database — URL-keyed persistent store."""

import json
import os

DB_PATH = "docs/data/articles.json"


def load() -> dict:
    """Return {url: article_dict}."""
    if not os.path.exists(DB_PATH):
        return {}
    with open(DB_PATH) as f:
        records = json.load(f)
    # support both old list format and new dict format
    if isinstance(records, list):
        return {a["link"]: a for a in records}
    return records


def save(db: dict) -> None:
    os.makedirs("docs/data", exist_ok=True)
    with open(DB_PATH, "w") as f:
        json.dump(db, f, indent=2)


def upsert(db: dict, articles: list, overwrite_analysis: bool = False) -> tuple[list, int]:
    """Add new articles; skip existing ones unless overwrite_analysis=True.

    Returns (new_articles, skipped_count).
    new_articles = articles not yet in db (need LLM processing).
    """
    new, skipped = [], 0
    for a in articles:
        url = a["link"]
        if url in db and not overwrite_analysis:
            skipped += 1
            # carry forward any existing analysis into the returned object
            a.setdefault("detailed_analysis", db[url].get("detailed_analysis", ""))
        else:
            new.append(a)
            db[url] = a
    return new, skipped


def remove(url: str) -> bool:
    """Remove an article by URL. Returns True if it existed."""
    db = load()
    if url not in db:
        return False
    del db[url]
    save(db)
    return True


def as_list(db: dict) -> list:
    return list(db.values())
