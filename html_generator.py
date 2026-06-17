"""Generate a static HTML digest page with localStorage-based archiving."""

from datetime import datetime


def generate_html_digest(articles: list, output_path: str = "docs/index.html") -> str:
    date_str = datetime.now().strftime("%B %d, %Y")

    cards = ""
    for article in articles:
        url = article["link"]
        title = article["title"]
        authors = article.get("author", "") or ""
        source = article.get("source", "")
        categories = article.get("categories", []) or []
        summary = article.get("detailed_analysis", article.get("summary", ""))

        tags_html = "".join(f'<span class="tag">{c}</span>' for c in categories)
        meta = f"{authors} &middot; {source}" if authors else source

        cards += f"""
    <div class="card" data-url="{url}" id="card-{abs(hash(url))}">
      <label class="card-check">
        <input type="checkbox" class="archive-cb" data-url="{url}">
        <span class="title"><a href="{url}" target="_blank">{title}</a></span>
      </label>
      <div class="meta">{meta} {tags_html}</div>
      <details>
        <summary>Summary</summary>
        <div class="summary">{summary}</div>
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
  .summary {{ font-size: 0.88rem; line-height: 1.5; margin-top: 0.5rem; white-space: pre-wrap; }}
  .toolbar {{ display: flex; gap: 0.8rem; margin-bottom: 1.2rem; }}
  button {{ padding: 0.4rem 1rem; border-radius: 4px; border: 1px solid #ccc; cursor: pointer; font-size: 0.9rem; background: #fff; }}
  button:hover {{ background: #f5f5f5; }}
  #btn-show-archived {{ color: #888; }}
</style>
</head>
<body>
<h1>fetchmeifyoucan</h1>
<div class="subtitle">{date_str} &mdash; <span id="visible-count"></span> papers</div>
<div class="toolbar">
  <button id="btn-archive">Archive selected</button>
  <button id="btn-show-archived">Show archived</button>
</div>
<div id="digest">
{cards}
</div>
<script>
const STORAGE_KEY = 'fmiyc-archived';

function getArchived() {{
  try {{ return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]')); }}
  catch {{ return new Set(); }}
}}

function saveArchived(set) {{
  localStorage.setItem(STORAGE_KEY, JSON.stringify([...set]));
}}

let showingArchived = false;

function applyState() {{
  const archived = getArchived();
  let visible = 0;
  document.querySelectorAll('.card').forEach(card => {{
    const url = card.dataset.url;
    const isArchived = archived.has(url);
    card.classList.toggle('archived', isArchived);
    if (showingArchived) card.classList.add('show-archived');
    else card.classList.remove('show-archived');
    if (!isArchived) visible++;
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
