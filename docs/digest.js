function mdToHtml(s) {
  return s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
    .replace(/^[-*] (.+)$/gm, '<li>$1</li>')
    .replace(/\n+/g, '<br>')
    .replace(/(<br>)+(<li>)/g, '$2')
    .replace(/(<\/li>)(<br>)+/g, '$1')
    .replace(/(<li>.*<\/li>)+/g, '<ul style="margin:0.2rem 0;padding-left:1.2rem">$&</ul>');
}

function esc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function buildCard(article) {
  var url = article.link || '';
  var title = article.title || '';
  var authors = article.author || '';
  var dateShown = article.published || article.date_added || '';
  var source = article.source || '';
  var categories = article.categories || [];
  var rawSummary = (article.summary || '').replace(/^[^.!?]*(?:,\s*[A-Z][a-z]+\s+[A-Z]+[^.!?]*){2,}[\n\r]+/, '');
  var detailedAnalysis = (article.detailed_analysis || '').replace(/^Literature Review Analysis\s*\n+/, '');
  var summary = detailedAnalysis || rawSummary;
  var priority = article._priority || '';

  var tagsHtml = categories.map(function(c) { return '<span class="tag">' + esc(c) + '</span>'; }).join('');
  var venueHtml = source ? '<span class="venue">' + esc(source) + '</span>' : '';
  var meta = authors ? esc(authors) + ' &middot; ' + venueHtml : venueHtml;
  var dateHtml = dateShown ? '<div class="meta date">' + esc(dateShown) + '</div>' : '';
  var dataTags = categories.join('|');
  var priorityAttr = priority ? ' data-priority="' + esc(priority) + '"' : '';

  var hasContent = !!(rawSummary || detailedAnalysis);
  var abstractHtml = rawSummary ? '<p class="abstract">' + esc(rawSummary) + '</p>' : '';
  var analysisHtml = detailedAnalysis
    ? '<div class="summary" data-md></div><template>' + esc(detailedAnalysis) + '</template>'
    : '';
  var summarySection = detailedAnalysis
    ? '<div class="summary-section" hidden>' + analysisHtml + '</div>'
    : '';
  var eyeBtn = detailedAnalysis
    ? '<button class="eye-btn" title="Toggle summary">👁</button>'
    : '';

  var div = document.createElement('div');
  div.className = 'card';
  div.dataset.url = url;
  div.id = 'card-' + Math.abs(hashCode(url));
  div.dataset.tags = dataTags;
  div.dataset.source = source;
  if (priority) div.dataset.priority = priority;

  div.innerHTML =
    '<div class="card-top">' +
      '<span class="title"><a href="' + esc(url) + '" target="_blank">' + esc(title) + '</a></span>' +
      '<div class="card-actions">' +
        '<a class="open-btn" href="' + esc(url) + '" target="_blank" rel="noopener" title="Open paper">↗</a>' +
        '<button class="prio-btn" data-url="' + esc(url) + '" title="Set priority"></button>' +
        '<button class="note-btn" data-url="' + esc(url) + '" title="Add note">✎</button>' +
        eyeBtn +
        '<button class="dismiss-btn" data-url="' + esc(url) + '" title="Dismiss">✕</button>' +
      '</div>' +
    '</div>' +
    '<div class="meta">' + meta + ' ' + tagsHtml + '</div>' +
    dateHtml +
    abstractHtml +
    summarySection;

  var mdEl = div.querySelector('.summary[data-md]');
  var tpl = div.querySelector('template');
  if (mdEl && tpl) mdEl.innerHTML = mdToHtml(tpl.innerHTML);

  if (detailedAnalysis) {
    div.querySelector('.eye-btn').addEventListener('click', function() {
      var sec = div.querySelector('.summary-section');
      var open = sec.hidden;
      sec.hidden = !open;
      this.classList.toggle('active', open);
    });
  }

  div.querySelector('.dismiss-btn').addEventListener('click', function() {
    pushUndo('dismiss', url);
    var d = getDismissed(); d.add(url); saveDismissed(d);
    applyState();
  });

  var noteBtn = div.querySelector('.note-btn');
  var existingNote = (getNotes()[url] || '');
  if (existingNote) noteBtn.classList.add('has-note');

  function renderNoteDisplay() {
    var existing = div.querySelector('.note-display');
    if (existing) existing.remove();
    var noteArea = div.querySelector('.note-area');
    if (noteArea) return; // textarea open, skip display
    var note = getNotes()[url] || '';
    if (!note) return;
    var d2 = document.createElement('div');
    d2.className = 'note-display';
    d2.textContent = note;
    d2.title = 'Click to edit';
    d2.addEventListener('click', function() { openNoteEditor(); });
    div.appendChild(d2);
  }

  function openNoteEditor() {
    var existing = div.querySelector('.note-area');
    if (existing) { existing.querySelector('textarea').focus(); return; }
    var display = div.querySelector('.note-display');
    if (display) display.remove();
    var area = document.createElement('div');
    area.className = 'note-area';
    var ta = document.createElement('textarea');
    ta.value = getNotes()[url] || '';
    ta.placeholder = 'Quick note...';
    area.appendChild(ta);
    div.appendChild(area);
    ta.focus();
    ta.addEventListener('blur', function() {
      var notes = getNotes();
      var val = ta.value.trim();
      if (val) { notes[url] = val; noteBtn.classList.add('has-note'); }
      else { delete notes[url]; noteBtn.classList.remove('has-note'); }
      saveNotes(notes);
      area.remove();
      renderNoteDisplay();
      if (typeof refreshNotesPanel === 'function') refreshNotesPanel();
    });
  }

  noteBtn.addEventListener('click', function() { openNoteEditor(); });
  renderNoteDisplay();

  return div;
}

// djb2-ish hash for stable card ids (matches Python's rough id scheme)
function hashCode(s) {
  var h = 0;
  for (var i = 0; i < s.length; i++) h = (Math.imul(31, h) + s.charCodeAt(i)) | 0;
  return h;
}

var DISMISSED_KEY = 'fmiyc-dismissed';
var PRIORITIES_KEY = 'fmiyc-priorities';
var NOTES_KEY = 'fmiyc-notes';
var PAT_KEY = 'fmiyc-gh-pat';
var REPO = 'mlederbauer/fetchmeifyoucan';
var BRANCH = 'main';

function getDismissed() {
  try { return new Set(JSON.parse(localStorage.getItem(DISMISSED_KEY) || '[]')); }
  catch(e) { return new Set(); }
}
function saveDismissed(set) {
  localStorage.setItem(DISMISSED_KEY, JSON.stringify(Array.from(set)));
}
function getPriorities() {
  try { return new Set(JSON.parse(localStorage.getItem(PRIORITIES_KEY) || '[]')); }
  catch(e) { return new Set(); }
}
function savePriorities(set) {
  localStorage.setItem(PRIORITIES_KEY, JSON.stringify(Array.from(set)));
}
function getNotes() {
  try { return JSON.parse(localStorage.getItem(NOTES_KEY) || '{}'); }
  catch(e) { return {}; }
}
function saveNotes(obj) {
  localStorage.setItem(NOTES_KEY, JSON.stringify(obj));
}
function getPAT() { return localStorage.getItem(PAT_KEY) || ''; }

var undoStack = [];

function pushUndo(type, url) {
  undoStack.push({type: type, url: url});
  if (undoStack.length > 50) undoStack.shift();
}

function undoLast() {
  var op = undoStack.pop();
  if (!op) return;
  if (op.type === 'dismiss') {
    var d = getDismissed(); d.delete(op.url); saveDismissed(d);
    applyState();
  } else if (op.type === 'star') {
    var p = getPriorities(); p.add(op.url); savePriorities(p);
    var btn = document.querySelector('.prio-btn[data-url="' + op.url + '"]');
    if (btn) { renderStarBtn(btn, true); var card = btn.closest('.card'); if (card) card.dataset.priority = 'starred'; }
    reorderCards();
  } else if (op.type === 'unstar') {
    var p = getPriorities(); p.delete(op.url); savePriorities(p);
    var btn = document.querySelector('.prio-btn[data-url="' + op.url + '"]');
    if (btn) { renderStarBtn(btn, false); var card = btn.closest('.card'); if (card) card.dataset.priority = ''; }
    reorderCards();
  }
}

document.addEventListener('keydown', function(e) {
  if ((e.metaKey || e.ctrlKey) && e.key === 'z') {
    e.preventDefault();
    undoLast();
  }
});

var showingDismissed = false;
var starredFilter = 'all'; // 'all' | 'only' | 'hide'
var activeTags = new Set();
var activeVenues = new Set();

function renderStarBtn(btn, starred) {
  btn.textContent = starred ? '★' : '☆';
  btn.dataset.starred = starred ? '1' : '';
  btn.title = starred ? 'Prioritized (click to remove)' : 'Prioritize';
}

function initStarButtons() {
  var priorities = getPriorities();
  document.querySelectorAll('.prio-btn').forEach(function(btn) {
    var url = btn.dataset.url;
    var starred = priorities.has(url);
    renderStarBtn(btn, starred);
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      var prios = getPriorities();
      var isStarred = prios.has(url);
      pushUndo(isStarred ? 'unstar' : 'star', url);
      if (isStarred) prios.delete(url); else prios.add(url);
      savePriorities(prios);
      renderStarBtn(btn, !isStarred);
      var card = btn.closest('.card');
      if (card) card.dataset.priority = isStarred ? '' : 'starred';
      reorderCards();
    });
  });
  document.querySelectorAll('.card').forEach(function(card) {
    var url = card.dataset.url;
    if (priorities.has(url)) {
      card.dataset.priority = 'starred';
      var btn = card.querySelector('.prio-btn');
      if (btn) renderStarBtn(btn, true);
    }
  });
  reorderCards();
}

function reorderCards() {
  var digest = document.getElementById('digest');
  var cards = Array.from(digest.querySelectorAll('.card'));
  var starred = cards.filter(function(c) { return c.dataset.priority === 'starred'; });
  var rest = cards.filter(function(c) { return c.dataset.priority !== 'starred'; });
  starred.concat(rest).forEach(function(c) { digest.appendChild(c); });
}

var tagSortAlpha = false, venueSortAlpha = false;

function renderFilterBtns(row, counts, activeSet, sortAlpha, onToggleSort) {
  row.innerHTML = '';
  var label = row.id === 'tag-filters' ? 'Tag:' : 'Venue:';
  var labelEl = document.createElement('span');
  labelEl.className = 'filter-label';
  labelEl.textContent = label;
  row.appendChild(labelEl);

  var toggle = document.createElement('button');
  toggle.className = 'sort-toggle';
  toggle.textContent = sortAlpha ? 'A→Z' : '#';
  toggle.title = sortAlpha ? 'Sort: alphabetical (click for count)' : 'Sort: count (click for A→Z)';
  toggle.addEventListener('click', onToggleSort);
  row.appendChild(toggle);

  var entries = Object.entries(counts);
  if (sortAlpha) entries.sort(function(a, b) {
    var ua = a[0] === 'universal', ub = b[0] === 'universal';
    if (ua !== ub) return ua ? -1 : 1;
    return a[0].localeCompare(b[0]);
  });
  else entries.sort(function(a, b) { return b[1] - a[1]; });

  entries.forEach(function(entry) {
    var key = entry[0], n = entry[1];
    var btn = document.createElement('button');
    btn.className = 'filter-btn' + (activeSet.has(key) ? ' active' : '');
    btn.textContent = key + ' (' + n + ')';
    btn.addEventListener('click', function() {
      if (activeSet.has(key)) activeSet.delete(key); else activeSet.add(key);
      btn.classList.toggle('active', activeSet.has(key));
      applyState();
    });
    row.appendChild(btn);
  });
}

function buildFilters() {
  var tagCounts = {}, venueCounts = {};
  document.querySelectorAll('.card').forEach(function(c) {
    (c.dataset.tags || '').split('|').filter(Boolean).forEach(function(t) {
      tagCounts[t] = (tagCounts[t] || 0) + 1;
    });
    if (c.dataset.source) venueCounts[c.dataset.source] = (venueCounts[c.dataset.source] || 0) + 1;
  });

  var tagRow = document.getElementById('tag-filters');
  var venueRow = document.getElementById('venue-filters');

  renderFilterBtns(tagRow, tagCounts, activeTags, tagSortAlpha, function() {
    tagSortAlpha = !tagSortAlpha;
    renderFilterBtns(tagRow, tagCounts, activeTags, tagSortAlpha, arguments.callee);
  });
  renderFilterBtns(venueRow, venueCounts, activeVenues, venueSortAlpha, function() {
    venueSortAlpha = !venueSortAlpha;
    renderFilterBtns(venueRow, venueCounts, activeVenues, venueSortAlpha, arguments.callee);
  });
}

function applyState() {
  var dismissed = getDismissed();
  var visible = 0;
  document.querySelectorAll('.card').forEach(function(card) {
    var url = card.dataset.url;
    var isDismissed = dismissed.has(url);
    var tags = (card.dataset.tags || '').split('|');
    var tagMatch = activeTags.size === 0 || tags.some(function(t) { return activeTags.has(t); });
    var venueMatch = activeVenues.size === 0 || activeVenues.has(card.dataset.source);
    var filteredOut = !tagMatch || !venueMatch;
    var existing = card.querySelector('.restore-btn');
    if (existing) existing.remove();
    if (showingDismissed) {
      card.style.display = isDismissed ? '' : 'none';
      if (isDismissed) {
        var rb = document.createElement('button');
        rb.className = 'restore-btn';
        rb.textContent = 'Restore';
        rb.addEventListener('click', function() {
          var d = getDismissed(); d.delete(url); saveDismissed(d); applyState();
        });
        card.querySelector('.title').appendChild(rb);
      }
    } else if (starredFilter === 'only') {
      var isStarred = card.dataset.priority === 'starred';
      card.style.display = isStarred ? '' : 'none';
      if (isStarred) visible++;
    } else if (starredFilter === 'hide') {
      var isStarred = card.dataset.priority === 'starred';
      card.style.display = (isDismissed || filteredOut || isStarred) ? 'none' : '';
      if (!isDismissed && !filteredOut && !isStarred) visible++;
    } else {
      card.style.display = (isDismissed || filteredOut) ? 'none' : '';
      if (!isDismissed && !filteredOut) visible++;
    }
  });
  document.getElementById('visible-count').textContent = visible;
  var dismissedSet = getDismissed();
  var dismissedInDom = Array.from(document.querySelectorAll('.card')).filter(function(c) { return dismissedSet.has(c.dataset.url); }).length;
  var showDismissedBtn = document.getElementById('btn-show-dismissed');
  showDismissedBtn.textContent = showingDismissed ? 'Show active' : 'Show dismissed (' + dismissedInDom + ')';
  showDismissedBtn.style.display = dismissedInDom === 0 && !showingDismissed ? 'none' : '';
  var starredLabels = { all: 'Show starred', only: 'Hide starred', hide: 'Show all' };
  document.getElementById('btn-show-starred').textContent = starredLabels[starredFilter];
}


document.getElementById('btn-show-dismissed').addEventListener('click', function() {
  showingDismissed = !showingDismissed;
  if (showingDismissed) starredFilter = 'all';
  applyState();
});

document.getElementById('btn-show-starred').addEventListener('click', function() {
  var cycle = { all: 'only', only: 'hide', hide: 'all' };
  starredFilter = cycle[starredFilter];
  if (starredFilter !== 'all') showingDismissed = false;
  applyState();
});

document.getElementById('btn-dismiss-all').addEventListener('click', function() {
  if (!confirm('Dismiss all non-starred papers? (Cmd+Z undoes one at a time)')) return;
  var d = getDismissed();
  var p = getPriorities();
  document.querySelectorAll('.card').forEach(function(card) {
    var url = card.dataset.url;
    if (url && !p.has(url) && !d.has(url)) {
      pushUndo('dismiss', url);
      d.add(url);
    }
  });
  saveDismissed(d);
  applyState();
});

function ghCommitFiles(pat, files, message) {
  // files: [{path, content}] — creates a single commit for all files
  var base = 'https://api.github.com/repos/' + REPO;
  var headers = { Authorization: 'token ' + pat, Accept: 'application/vnd.github.v3+json', 'Content-Type': 'application/json' };
  function api(path, body) {
    return fetch(base + path, { method: body ? 'POST' : 'GET', headers: headers, body: body ? JSON.stringify(body) : undefined })
      .then(function(r) { return r.json().then(function(j) { if (!r.ok) throw new Error(j.message || r.status); return j; }); });
  }

  return api('/git/refs/heads/' + BRANCH)
    .then(function(ref) {
      var parentSha = ref.object.sha;
      return api('/git/commits/' + parentSha)
        .then(function(commit) {
          var treeSha = commit.tree.sha;
          var blobs = files.map(function(f) {
            return api('/git/blobs', { content: f.content, encoding: 'utf-8' })
              .then(function(b) { return { path: f.path, mode: '100644', type: 'blob', sha: b.sha }; });
          });
          return Promise.all(blobs).then(function(treeItems) {
            return api('/git/trees', { base_tree: treeSha, tree: treeItems });
          }).then(function(newTree) {
            if (newTree.sha === treeSha) return null; // nothing changed
            return api('/git/commits', { message: message, tree: newTree.sha, parents: [parentSha] });
          }).then(function(newCommit) {
            if (!newCommit) return; // nothing changed
            return fetch(base + '/git/refs/heads/' + BRANCH, {
              method: 'PATCH', headers: headers,
              body: JSON.stringify({ sha: newCommit.sha })
            }).then(function(r) { if (!r.ok) return r.json().then(function(j) { throw new Error(j.message || r.status); }); });
          });
        });
    });
}

function syncToGitHub(pat) {
  var dismissed = getDismissed();
  var priorities = getPriorities();
  var localNotes = getNotes();
  var ghHeaders = { Authorization: 'token ' + pat, Accept: 'application/vnd.github.v3+json' };

  var p1 = fetch('https://api.github.com/repos/' + REPO + '/contents/data/sync_queue.json?ref=' + BRANCH, { headers: ghHeaders })
    .then(function(r) { return r.ok ? r.json() : null; }).catch(function() { return null; })
    .then(function(j) { return j ? JSON.parse(atob(j.content.replace(/\n/g, ''))) : []; });

  return Promise.all([p1]).then(function(results) {
    var existingDismissed = results[0];

    var mergedDismissed = Array.from(new Set(existingDismissed.concat(Array.from(dismissed))));

    var prioData = {};
    document.querySelectorAll('.card').forEach(function(card) {
      var url = card.dataset.url;
      if (!priorities.has(url)) return;
      var tpl = card.querySelector('template');
      prioData[url] = {
        title: (card.querySelector('.title a') || {}).textContent || '',
        source: card.dataset.source || '',
        tags: card.dataset.tags || '',
        summary: tpl ? tpl.innerHTML : ''
      };
    });

    // priorities: local is source of truth (reflects unstar), dismissed entries purged
    var mergedPrio = prioData;
    mergedDismissed.forEach(function(url) { delete mergedPrio[url]; });

    // notes: local is source of truth (reflects deletions), dismissed entries purged
    var mergedNotes = Object.assign({}, localNotes);
    mergedDismissed.forEach(function(url) { delete mergedNotes[url]; });

    var msg = 'chore: sync dismissed + priorities';
    return ghCommitFiles(pat, [
      { path: 'data/sync_queue.json', content: JSON.stringify(mergedDismissed, null, 2) + '\n' },
      { path: 'data/priorities.json', content: JSON.stringify(mergedPrio, null, 2) + '\n' },
      { path: 'data/notes.json', content: JSON.stringify(mergedNotes, null, 2) + '\n' }
    ], msg).then(function() {
        saveDismissed(new Set());
        saveNotes(mergedNotes);
        showingDismissed = false;
        applyState();
        alert('Synced! ' + mergedDismissed.length + ' dismissed, ' + Object.keys(mergedPrio).length + ' prioritized, ' + Object.keys(mergedNotes).length + ' notes.');
      });
  });
}

document.getElementById('btn-sync').addEventListener('click', function() {
  var pat = getPAT();
  if (!pat) { openPATModal(function() { document.getElementById('btn-sync').click(); }); return; }
  var btn = document.getElementById('btn-sync');
  btn.disabled = true; btn.textContent = 'Syncing...';
  syncToGitHub(pat)
    .catch(function(e) { alert('Sync failed: ' + e.message); })
    .then(function() { btn.disabled = false; btn.textContent = 'Sync to GitHub'; });
});

var _afterPAT = null;
function openPATModal(cb) {
  _afterPAT = cb;
  document.getElementById('pat-input').value = getPAT();
  document.getElementById('pat-modal').classList.add('open');
}
document.getElementById('pat-save').addEventListener('click', function() {
  var val = document.getElementById('pat-input').value.trim();
  if (!val) return;
  localStorage.setItem(PAT_KEY, val);
  document.getElementById('pat-modal').classList.remove('open');
  if (_afterPAT) { _afterPAT(); _afterPAT = null; }
});
document.getElementById('pat-cancel').addEventListener('click', function() {
  document.getElementById('pat-modal').classList.remove('open');
});

// Load articles from JSON and render
fetch('data/articles.json')
  .then(function(r) {
    if (!r.ok) throw new Error('Failed to load articles.json: ' + r.status);
    return r.json();
  })
  .then(function(data) {
    // support both dict {url: article} and legacy list formats
    var articles = Array.isArray(data) ? data : Object.values(data);

    var digest = document.getElementById('digest');
    digest.innerHTML = '';

    articles.forEach(function(article) {
      digest.appendChild(buildCard(article));
    });

    // set date from newest article or today
    var dateEl = document.getElementById('digest-date');
    if (dateEl) dateEl.textContent = new Date().toLocaleDateString('en-US', {year:'numeric', month:'long', day:'numeric'});

    buildFilters();
    initStarButtons();

    applyState();

    var pat = getPAT();
    if (pat) {
      var ghHeaders = { Authorization: 'token ' + pat, Accept: 'application/vnd.github.v3+json' };
      fetch('https://api.github.com/repos/' + REPO + '/contents/data/notes.json?ref=' + BRANCH, { headers: ghHeaders })
        .then(function(r) { return r.ok ? r.json() : null; })
        .then(function(j) {
          if (!j) return;
          var ghNotes = JSON.parse(atob(j.content.replace(/\n/g, '')));
          var local = getNotes();
          var merged = Object.assign({}, ghNotes, local);
          saveNotes(merged);
          applyState();
        })
        .catch(function() {});
    }
  })
  .catch(function(e) {
    document.getElementById('digest').innerHTML = '<p style="color:#c00">Error loading articles: ' + e.message + '</p>';
  });

// Notes panel
function refreshNotesPanel() {
  var notes = getNotes();
  var list = document.getElementById('notes-panel-list');
  list.innerHTML = '';
  var entries = Object.keys(notes);
  if (!entries.length) {
    list.innerHTML = '<div class="notes-panel-empty">No notes yet.</div>';
    return;
  }
  entries.forEach(function(url) {
    var cardId = 'card-' + Math.abs(hashCode(url));
    var card = document.getElementById(cardId);
    var title = card ? (card.querySelector('.title a') || {}).textContent : url;
    var item = document.createElement('div');
    item.className = 'notes-panel-item';
    item.innerHTML =
      '<div class="notes-panel-item-title" title="' + esc(title) + '">' + esc(title) + '</div>' +
      '<div class="notes-panel-item-note">' + esc(notes[url]) + '</div>';
    item.addEventListener('click', function() {
      var target = document.getElementById(cardId);
      if (!target) return;
      target.scrollIntoView({behavior: 'smooth', block: 'center'});
      target.classList.remove('card-highlight');
      void target.offsetWidth;
      target.classList.add('card-highlight');
      target.addEventListener('animationend', function() { target.classList.remove('card-highlight'); }, {once: true});
    });
    list.appendChild(item);
  });
}

function openNotesPanel() {
  refreshNotesPanel();
  document.getElementById('notes-panel').classList.add('open');
}

function closeNotesPanel() {
  document.getElementById('notes-panel').classList.remove('open');
}

document.getElementById('btn-notes-panel').addEventListener('click', function() {
  var panel = document.getElementById('notes-panel');
  if (panel.classList.contains('open')) closeNotesPanel();
  else openNotesPanel();
});
document.getElementById('notes-panel-close').addEventListener('click', closeNotesPanel);
