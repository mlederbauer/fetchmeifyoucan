"""Generate a static HTML digest page with dismiss/priority UI."""

import html as _html
import re
from datetime import datetime


def _strip_html(text: str) -> str:
    text = re.sub(r"<p>[^<]*(?:doi|Published online)[^<]*(?:<[^>]+>[^<]*</[^>]+>)*[^<]*</p>", "", text)
    return re.sub(r"<[^>]+>", "", text).strip()


def generate_html_digest(articles: list, output_path: str = "docs/index.html") -> str:
    date_str = datetime.now().strftime("%B %d, %Y")

    cards = ""
    for article in articles:
        url = article["link"]
        title = article["title"]
        authors = article.get("author", "") or ""
        source = article.get("source", "")
        categories = article.get("categories", []) or []
        abstract = _strip_html(article.get("summary", ""))
        detailed_analysis = article.get("detailed_analysis", "")
        detailed_analysis = re.sub(r"^Literature Review Analysis\s*\n+", "", detailed_analysis)
        summary = detailed_analysis if detailed_analysis else abstract

        tags_html = "".join(f'<span class="tag">{c}</span>' for c in categories)
        meta = f"{authors} &middot; {source}" if authors else source
        data_tags = "|".join(categories)
        priority = article.get("_priority", "")
        priority_attr = f' data-priority="{priority}"' if priority else ''

        abstract_block = ""
        if abstract and detailed_analysis:
            abstract_escaped = _html.escape(abstract)
            abstract_block = f"""
      <details>
        <summary>Abstract</summary>
        <div class="summary">{abstract_escaped}</div>
      </details>"""

        summary_escaped = _html.escape(summary)

        cards += f"""
    <div class="card" data-url="{url}" id="card-{abs(hash(url))}" data-tags="{data_tags}" data-source="{source}"{priority_attr}>
      <div class="card-top">
        <label class="card-check">
          <input type="checkbox" class="dismiss-cb" data-url="{url}">
          <span class="title"><a href="{url}" target="_blank">{title}</a></span>
        </label>
        <button class="prio-btn" data-url="{url}" title="Set priority"></button>
      </div>
      <div class="meta">{meta} {tags_html}</div>{abstract_block}
      <details>
        <summary>Summary</summary>
        <div class="summary" data-md></div>
        <template>{summary_escaped}</template>
      </details>
    </div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>fetchmeifyoucan &mdash; {date_str}</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 800px; margin: 2rem auto; padding: 0 1rem; color: #222; }}
  h1 {{ font-size: 1.4rem; margin-bottom: 0.2rem; }}
  .subtitle {{ color: #888; font-size: 0.9rem; margin-bottom: 1.5rem; }}
  .card {{ border: 1px solid #ddd; border-left: 4px solid transparent; border-radius: 6px; padding: 0.8rem 1rem; margin-bottom: 0.8rem; transition: border-color 0.15s; }}
  .card[data-priority="read"] {{ border-left-color: #e44; }}
  .card[data-priority="skim"] {{ border-left-color: #e90; }}
  .card[data-priority="backlog"] {{ border-left-color: #48c; }}
  .card-top {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 0.4rem; }}
  .card-check {{ display: flex; align-items: flex-start; gap: 0.6rem; flex: 1; min-width: 0; }}
  .card-check input {{ margin-top: 4px; flex-shrink: 0; }}
  .prio-btn {{ flex-shrink: 0; font-size: 0.75rem; padding: 0.15rem 0.5rem; border-radius: 10px; border: 1px solid #ccc; background: #fafafa; color: #666; cursor: pointer; white-space: nowrap; }}
  .prio-btn:hover {{ background: #f0f0f0; }}
  .prio-btn[data-p="read"] {{ background: #ffeaea; border-color: #e44; color: #c00; }}
  .prio-btn[data-p="skim"] {{ background: #fff8e0; border-color: #e90; color: #960; }}
  .prio-btn[data-p="backlog"] {{ background: #e8f4ff; border-color: #48c; color: #248; }}
  .title {{ font-weight: 600; font-size: 1rem; }}
  .title a {{ color: inherit; text-decoration: none; }}
  .title a:hover {{ text-decoration: underline; }}
  .meta {{ font-size: 0.82rem; color: #666; margin: 0.3rem 0 0.4rem 1.6rem; }}
  .tag {{ background: #eef; color: #448; border-radius: 3px; padding: 1px 6px; margin-left: 4px; font-size: 0.78rem; }}
  details {{ margin-left: 1.6rem; margin-top: 0.3rem; }}
  summary {{ cursor: pointer; font-size: 0.85rem; color: #555; }}
  .summary {{ font-size: 0.88rem; line-height: 1.5; margin-top: 0.5rem; }}
  .summary h1,.summary h2,.summary h3 {{ font-size: 0.95rem; margin: 0.6rem 0 0.2rem; }}
  .summary p {{ margin: 0.3rem 0; }}
  .summary ul,.summary ol {{ margin: 0.3rem 0; padding-left: 1.2rem; }}
  .toolbar {{ display: flex; gap: 0.8rem; margin-bottom: 0.6rem; flex-wrap: wrap; align-items: center; }}
  button {{ padding: 0.4rem 1rem; border-radius: 4px; border: 1px solid #ccc; cursor: pointer; font-size: 0.9rem; background: #fff; }}
  button:hover {{ background: #f5f5f5; }}
  #btn-show-dismissed {{ color: #888; }}
  #btn-sync {{ background: #448; color: #fff; border-color: #448; }}
  #btn-sync:hover {{ background: #336; }}
  #btn-sync:disabled {{ opacity: 0.5; cursor: default; }}
  .restore-btn {{ font-size: 0.75rem; padding: 0.2rem 0.6rem; margin-left: 0.5rem; color: #448; border-color: #448; }}
  .filter-row {{ display: flex; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 0.8rem; }}
  .filter-btn {{ padding: 0.25rem 0.7rem; border-radius: 12px; border: 1px solid #ccc; cursor: pointer; font-size: 0.8rem; background: #fff; }}
  .filter-btn.active {{ background: #eef; border-color: #448; color: #448; font-weight: 600; }}
  .filter-label {{ font-size: 0.78rem; color: #888; align-self: center; margin-right: 0.2rem; }}
  #pat-modal {{ display:none; position:fixed; inset:0; background:rgba(0,0,0,.4); z-index:100; align-items:center; justify-content:center; }}
  #pat-modal.open {{ display:flex; }}
  #pat-box {{ background:#fff; border-radius:8px; padding:1.5rem; max-width:420px; width:90%; }}
  #pat-box h2 {{ font-size:1rem; margin:0 0 0.5rem; }}
  #pat-box p {{ font-size:0.85rem; color:#555; margin:0 0 0.8rem; }}
  #pat-input {{ width:100%; box-sizing:border-box; padding:0.4rem; font-size:0.9rem; border:1px solid #ccc; border-radius:4px; margin-bottom:0.8rem; }}
  #pat-save {{ background:#448; color:#fff; border:none; }}
</style>
</head>
<body>
<h1>fetchmeifyoucan</h1>
<div class="subtitle">{date_str} &mdash; <span id="visible-count"></span> papers</div>
<div class="toolbar">
  <button id="btn-dismiss">Dismiss selected</button>
  <button id="btn-show-dismissed">Show dismissed</button>
  <button id="btn-sync" title="Commit dismissed + priorities to GitHub">Sync to GitHub</button>
</div>
<div id="pat-modal">
  <div id="pat-box">
    <h2>GitHub Personal Access Token</h2>
    <p>Needed once to commit dismissed.json and priorities.json. Generate at github.com/settings/tokens with repo scope. Stored only in your browser.</p>
    <input id="pat-input" type="password" placeholder="ghp_...">
    <button id="pat-save">Save &amp; continue</button>
    <button id="pat-cancel" style="margin-left:0.5rem">Cancel</button>
  </div>
</div>
<div class="filter-row" id="tag-filters">
  <span class="filter-label">Tag:</span>
</div>
<div class="filter-row" id="venue-filters">
  <span class="filter-label">Venue:</span>
</div>
<div id="digest">
{cards}
</div>
<script src="digest.js"></script>
</body>
</html>"""

    import os
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    with open(output_path, "w") as f:
        f.write(html)

    return output_path
