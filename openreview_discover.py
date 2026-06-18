"""OpenReview venue discovery tool.

Run manually when a new conference season starts to find workshop venue IDs.
Prints all sub-groups under a top-level venue with paper counts so you can
pick which ones to add to configs/feeds.yaml under openreview_venues:.

Usage:
    python openreview_discover.py NeurIPS.cc/2025
    python openreview_discover.py ICLR.cc/2025
    python openreview_discover.py ICML.cc/2025
"""

import os
import sys
import time

import openreview
from dotenv import load_dotenv

load_dotenv()


def get_client() -> openreview.api.OpenReviewClient:
    username = os.environ.get("OPENREVIEW_USERNAME", "")
    password = os.environ.get("OPENREVIEW_PASSWORD", "")
    if not username or not password:
        print("Error: set OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD in .env")
        sys.exit(1)
    for attempt in range(5):
        try:
            return openreview.api.OpenReviewClient(
                baseurl="https://api2.openreview.net",
                username=username,
                password=password,
            )
        except openreview.openreview.OpenReviewException as e:
            if "RateLimitError" in str(e) and attempt < 4:
                wait = 30 * (attempt + 1)
                print(f"Rate limited, waiting {wait}s...")
                time.sleep(wait)
            else:
                raise


def discover(venue_prefix: str) -> None:
    client = get_client()
    print(f"\nDiscovering groups under: {venue_prefix}\n")

    # Get all groups whose ID starts with the prefix
    try:
        groups = client.get_all_groups(prefix=venue_prefix)
    except Exception as e:
        print(f"Error fetching groups: {e}")
        return

    # Filter to direct children that look like workshops/tracks
    # e.g. NeurIPS.cc/2025/Workshop/AI4Science not NeurIPS.cc/2025/Workshop/AI4Science/Reviewers
    candidates = []
    for g in groups:
        gid = g.id
        # Skip meta-groups (reviewers, chairs, authors, program committees)
        skip_suffixes = (
            "/Reviewers", "/Authors", "/Area_Chairs", "/Program_Chairs",
            "/Senior_Area_Chairs", "/Ethics_Reviewers", "/Submission",
            "/-/", "/Emergency",
        )
        if any(gid.endswith(s) or s in gid for s in skip_suffixes):
            continue
        # Must be deeper than the prefix itself
        suffix = gid[len(venue_prefix):]
        if not suffix or suffix == "/":
            continue
        # Workshops are typically one or two levels deep
        depth = suffix.strip("/").count("/")
        if depth > 2:
            continue
        candidates.append(gid)

    if not candidates:
        print("No sub-groups found. Try a broader prefix, e.g. 'NeurIPS.cc/2025'")
        return

    # Get paper counts for each candidate
    print(f"{'Venue ID':<70} {'Papers':>6}")
    print("-" * 78)
    results = []
    for venue_id in sorted(set(candidates)):
        try:
            notes = client.get_all_notes(content={"venueid": venue_id})
            count = len(notes)
        except Exception:
            count = -1
        results.append((venue_id, count))

    # Sort by paper count descending, skip empty
    results.sort(key=lambda x: -x[1])
    for venue_id, count in results:
        if count == 0:
            continue
        marker = "  <-- add to feeds.yaml?" if count > 5 else ""
        count_str = str(count) if count >= 0 else "err"
        print(f"{venue_id:<70} {count_str:>6}{marker}")

    print(f"\nTotal groups found: {len(results)}")
    print("\nTo add a venue, append to configs/feeds.yaml under openreview_venues:")
    print("  - id: \"<venue_id>\"")
    print("    name: \"Human-readable name\"")
    print("    filter: true")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    discover(sys.argv[1])
