"""Regenerate docs/index.html from cached articles + current dismissed/priorities."""
import json
import os
from html_generator import generate_html_digest

if not os.path.exists("data/articles.json"):
    print("No articles.json yet, skipping.")
    raise SystemExit(0)

with open("data/articles.json") as f:
    articles = json.load(f)

try:
    with open("data/dismissed.json") as f:
        dismissed = set(json.load(f))
except FileNotFoundError:
    dismissed = set()

try:
    with open("data/priorities.json") as f:
        priorities = json.load(f)
except FileNotFoundError:
    priorities = {}

articles = [a for a in articles if a["link"] not in dismissed]
for a in articles:
    if a["link"] in priorities:
        a["_priority"] = priorities[a["link"]].get("priority", "")

output_path = generate_html_digest(articles)
print(f"Regenerated {output_path} ({len(articles)} articles)")
