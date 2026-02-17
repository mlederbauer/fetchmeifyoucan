"""ChemRxiv fetcher via browse page scraping.

The ChemRxiv public API (/public-api/v1/items) is blocked by Cloudflare
since early 2026. This module scrapes the browse page instead, using a
headless browser to bypass the Cloudflare challenge.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional

from playwright.sync_api import sync_playwright


BROWSE_URL = "https://chemrxiv.org/browse"
PAGE_SIZE = 100


def fetch_chemrxiv(since_date: Optional[datetime] = None) -> List[Dict[str, str]]:
    """
    Fetch papers from ChemRxiv browse page.

    Args:
        since_date: Optional datetime to filter papers published after this date

    Returns:
        List of article dictionaries compatible with the RSS feed format
    """
    if since_date:
        after_year = since_date.year
    else:
        after_year = datetime.now().year

    before_year = datetime.now().year

    print(f"  ChemRxiv: fetching papers from {after_year} to {before_year}")

    papers = []
    start_page = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()
        page.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        try:
            while True:
                url = (
                    f"{BROWSE_URL}?AfterYear={after_year}&BeforeYear={before_year}"
                    f"&pageSize={PAGE_SIZE}&startPage={start_page}"
                )
                page.goto(url, timeout=60000, wait_until="domcontentloaded")
                page.wait_for_timeout(15000)

                items = page.evaluate(
                    """() => {
                    const items = document.querySelectorAll('[class="auth-xslt-item"]');
                    return Array.from(items).map(item => {
                        const titleLink = item.querySelector('a[href*="/doi/"]');
                        const dateEl = item.querySelector('.auth-xslt-item__date');
                        const abstractEl = item.querySelector('.auth-xslt-item__abstract');
                        const authorEls = item.querySelectorAll('.hlFld-ContribAuthor a');
                        return {
                            title: titleLink ? titleLink.textContent.trim().replace(/\\s+/g, ' ') : '',
                            doi: titleLink ? titleLink.getAttribute('href').replace('/doi/full/', '') : '',
                            date: dateEl ? dateEl.textContent.trim() : '',
                            abstract: abstractEl ? abstractEl.textContent.trim().replace(/\\s+/g, ' ') : '',
                            authors: Array.from(authorEls).map(a => a.textContent.trim()),
                        };
                    });
                }"""
                )

                if not items:
                    break

                for item in items:
                    # Parse date like "16 February 2026"
                    published_date = None
                    if item["date"]:
                        try:
                            published_date = datetime.strptime(item["date"], "%d %B %Y")
                        except ValueError:
                            pass

                    # Filter by since_date if provided
                    if since_date and published_date and published_date < since_date.replace(tzinfo=None):
                        continue

                    doi = item["doi"]
                    url = f"https://doi.org/{doi}" if doi else ""

                    article = {
                        "title": item["title"],
                        "abstract": item["abstract"],
                        "link": url,
                        "source": "ChemRxiv",
                        "feed_config": {
                            "name": "ChemRxiv",
                            "filter": True,
                        },
                        "published": published_date.isoformat() if published_date else None,
                        "author": ", ".join(item["authors"]),
                    }
                    papers.append(article)

                if len(items) < PAGE_SIZE:
                    break
                start_page += 1

        except Exception as e:
            print(f"Error fetching ChemRxiv: {e}")
        finally:
            browser.close()

    print(f"  ChemRxiv: fetched {len(papers)} papers")
    return papers
