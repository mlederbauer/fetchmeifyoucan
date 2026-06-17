"""Generate a static HTML digest page with localStorage-based archiving."""

import html as _html
import re
from datetime import datetime


def _strip_html(text: str) -> str:
    # Drop leading <p> blocks that are just publisher metadata (contain doi/Published online)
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
        # Strip "Literature Review Analysis" heading if present
        detailed_analysis = re.sub(r"^Literature Review Analysis\s*\n+", "", detailed_analysis)
        summary = detailed_analysis if detailed_analysis else abstract

        tags_html = "".join(f'<span class="tag">{c}</span>' for c in categories)
        meta = f"{authors} &middot; {source}" if authors else source
        data_tags = "|".join(categories)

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
    <div class="card" data-url="{url}" id="card-{abs(hash(url))}" data-tags="{data_tags}" data-source="{source}">
      <label class="card-check">
        <input type="checkbox" class="archive-cb" data-url="{url}">
        <span class="title"><a href="{url}" target="_blank">{title}</a></span>
      </label>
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
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 800px; margin: 2rem auto; padding: 0 1rem; color: #222; }}
  h1 {{ font-size: 1.4rem; margin-bottom: 0.2rem; }}
  .subtitle {{ color: #888; font-size: 0.9rem; margin-bottom: 1.5rem; }}
  .card {{ border: 1px solid #ddd; border-radius: 6px; padding: 0.8rem 1rem; margin-bottom: 0.8rem; transition: opacity 0.2s; }}
  .card.archived {{ opacity: 0.3; }}
  .card.archived.show-archived {{ opacity: 0.6; }}
  .card-check {{ display: flex; align-items: flex-start; gap: 0.6rem; cursor: pointer; }}
  .card-check input {{ margin-top: 4px; flex-shrink: 0; }}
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
  #btn-show-archived {{ color: #888; }}
  .filter-row {{ display: flex; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 0.8rem; }}
  .filter-btn {{ padding: 0.25rem 0.7rem; border-radius: 12px; border: 1px solid #ccc; cursor: pointer; font-size: 0.8rem; background: #fff; }}
  .filter-btn.active {{ background: #eef; border-color: #448; color: #448; font-weight: 600; }}
  .filter-label {{ font-size: 0.78rem; color: #888; align-self: center; margin-right: 0.2rem; }}
</style>
</head>
<body>
<h1>fetchmeifyoucan</h1>
<div class="subtitle">{date_str} &mdash; <span id="visible-count"></span> papers</div>
<div class="toolbar">
  <button id="btn-archive">Archive selected</button>
  <button id="btn-show-archived">Show archived</button>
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
<script>
// Render markdown summaries
document.querySelectorAll('.summary[data-md]').forEach(el => {{
  const tpl = el.nextElementSibling;
  if (tpl && tpl.tagName === 'TEMPLATE') el.innerHTML = marked.parse(tpl.innerHTML);
}});

const STORAGE_KEY = 'fmiyc-archived';

function getArchived() {{
  try {{ return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]')); }}
  catch {{ return new Set(); }}
}}

function saveArchived(set) {{
  localStorage.setItem(STORAGE_KEY, JSON.stringify([...set]));
}}

let showingArchived = false;
const activeTags = new Set();
const activeVenues = new Set();

// Build filter buttons from card data
(function buildFilters() {{
  const tagCounts = {{}}, venueCounts = {{}};
  document.querySelectorAll('.card').forEach(c => {{
    (c.dataset.tags || '').split('|').filter(Boolean).forEach(t => {{
      tagCounts[t] = (tagCounts[t] || 0) + 1;
    }});
    if (c.dataset.source) venueCounts[c.dataset.source] = (venueCounts[c.dataset.source] || 0) + 1;
  }});

  const tagRow = document.getElementById('tag-filters');
  Object.entries(tagCounts).forEach(([t, n]) => {{
    const btn = document.createElement('button');
    btn.className = 'filter-btn';
    btn.textContent = `${{t}} (${{n}})`;
    btn.addEventListener('click', () => {{
      if (activeTags.has(t)) activeTags.delete(t); else activeTags.add(t);
      btn.classList.toggle('active', activeTags.has(t));
      applyState();
    }});
    tagRow.appendChild(btn);
  }});

  const venueRow = document.getElementById('venue-filters');
  Object.entries(venueCounts).forEach(([v, n]) => {{
    const btn = document.createElement('button');
    btn.className = 'filter-btn';
    btn.textContent = `${{v}} (${{n}})`;
    btn.addEventListener('click', () => {{
      if (activeVenues.has(v)) activeVenues.delete(v); else activeVenues.add(v);
      btn.classList.toggle('active', activeVenues.has(v));
      applyState();
    }});
    venueRow.appendChild(btn);
  }});
}})();

function applyState() {{
  const archived = getArchived();
  let visible = 0;
  document.querySelectorAll('.card').forEach(card => {{
    const url = card.dataset.url;
    const isArchived = archived.has(url);
    const tags = (card.dataset.tags || '').split('|');
    const tagMatch = activeTags.size === 0 || tags.some(t => activeTags.has(t));
    const venueMatch = activeVenues.size === 0 || activeVenues.has(card.dataset.source);
    const hidden = !tagMatch || !venueMatch;
    card.style.display = hidden ? 'none' : '';
    card.classList.toggle('archived', isArchived);
    if (showingArchived) card.classList.add('show-archived');
    else card.classList.remove('show-archived');
    if (!isArchived && !hidden) visible++;
  }});
  document.getElementById('visible-count').textContent = visible;
  document.getElementById('btn-show-archived').textContent =
    showingArchived ? 'Hide archived' : 'Show archived';
}}

document.getElementById('btn-archive').addEventListener('click', () => {{
  const archived = getArchived();
  document.querySelectorAll('.archive-cb:checked').forEach(cb => {{
    archived.add(cb.dataset.url);
    cb.checked = false;
  }});
  saveArchived(archived);
  applyState();
}});

document.getElementById('btn-show-archived').addEventListener('click', () => {{
  showingArchived = !showingArchived;
  applyState();
}});

applyState();
</script>
</body>
</html>"""

    import os
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    with open(output_path, "w") as f:
        f.write(html)

    return output_path
