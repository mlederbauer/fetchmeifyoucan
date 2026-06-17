function mdToHtml(s) {
  return s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
    .replace(/^[-*] (.+)$/gm, '<li>$1</li>')
    .replace(/\n\n/g, '<br><br>')
    .replace(/\n/g, '<br>');
}

document.querySelectorAll('.summary[data-md]').forEach(function(el) {
  var tpl = el.nextElementSibling;
  if (tpl && tpl.tagName === 'TEMPLATE') el.innerHTML = mdToHtml(tpl.innerHTML);
});

var DISMISSED_KEY = 'fmiyc-dismissed';
var PRIORITIES_KEY = 'fmiyc-priorities';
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
function getPAT() { return localStorage.getItem(PAT_KEY) || ''; }

var showingDismissed = false;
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
      if (isStarred) prios.delete(url); else prios.add(url);
      savePriorities(prios);
      renderStarBtn(btn, !isStarred);
      var card = btn.closest('.card');
      if (card) card.dataset.priority = isStarred ? '' : 'starred';
      reorderCards();
    });
  });
  // apply on load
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

function buildFilters() {
  var tagCounts = {}, venueCounts = {};
  document.querySelectorAll('.card').forEach(function(c) {
    (c.dataset.tags || '').split('|').filter(Boolean).forEach(function(t) {
      tagCounts[t] = (tagCounts[t] || 0) + 1;
    });
    if (c.dataset.source) venueCounts[c.dataset.source] = (venueCounts[c.dataset.source] || 0) + 1;
  });
  var tagRow = document.getElementById('tag-filters');
  Object.entries(tagCounts).forEach(function(entry) {
    var t = entry[0], n = entry[1];
    var btn = document.createElement('button');
    btn.className = 'filter-btn';
    btn.textContent = t + ' (' + n + ')';
    btn.addEventListener('click', function() {
      if (activeTags.has(t)) activeTags.delete(t); else activeTags.add(t);
      btn.classList.toggle('active', activeTags.has(t));
      applyState();
    });
    tagRow.appendChild(btn);
  });
  var venueRow = document.getElementById('venue-filters');
  Object.entries(venueCounts).forEach(function(entry) {
    var v = entry[0], n = entry[1];
    var btn = document.createElement('button');
    btn.className = 'filter-btn';
    btn.textContent = v + ' (' + n + ')';
    btn.addEventListener('click', function() {
      if (activeVenues.has(v)) activeVenues.delete(v); else activeVenues.add(v);
      btn.classList.toggle('active', activeVenues.has(v));
      applyState();
    });
    venueRow.appendChild(btn);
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
        card.querySelector('.card-check').appendChild(rb);
      }
    } else {
      card.style.display = (isDismissed || filteredOut) ? 'none' : '';
      if (!isDismissed && !filteredOut) visible++;
    }
  });
  document.getElementById('visible-count').textContent = showingDismissed ? '' : visible;
  document.getElementById('btn-show-dismissed').textContent =
    showingDismissed ? 'Show active' : 'Show dismissed (' + getDismissed().size + ')';
}

document.getElementById('btn-dismiss').addEventListener('click', function() {
  var dismissed = getDismissed();
  document.querySelectorAll('.dismiss-cb:checked').forEach(function(cb) {
    dismissed.add(cb.dataset.url);
    cb.checked = false;
  });
  saveDismissed(dismissed);
  applyState();
});

document.getElementById('btn-show-dismissed').addEventListener('click', function() {
  showingDismissed = !showingDismissed;
  applyState();
});

function ghPut(pat, file, content, message) {
  var headers = { Authorization: 'token ' + pat, Accept: 'application/vnd.github.v3+json', 'Content-Type': 'application/json' };
  var apiUrl = 'https://api.github.com/repos/' + REPO + '/contents/' + file;
  return fetch(apiUrl + '?ref=' + BRANCH, { headers: headers })
    .then(function(r) { return r.ok ? r.json() : null; })
    .catch(function() { return null; })
    .then(function(j) {
      var body = { message: message, content: btoa(unescape(encodeURIComponent(content))), branch: BRANCH };
      if (j) body.sha = j.sha;
      return fetch(apiUrl, { method: 'PUT', headers: headers, body: JSON.stringify(body) });
    })
    .then(function(res) {
      if (!res.ok) return res.text().then(function(t) { throw new Error(file + ': GitHub ' + res.status + ' - ' + t); });
    });
}

function syncToGitHub(pat) {
  var dismissed = getDismissed();
  var priorities = getPriorities();
  var ghHeaders = { Authorization: 'token ' + pat, Accept: 'application/vnd.github.v3+json' };

  var p1 = fetch('https://api.github.com/repos/' + REPO + '/contents/data/dismissed.json?ref=' + BRANCH, { headers: ghHeaders })
    .then(function(r) { return r.ok ? r.json() : null; }).catch(function() { return null; })
    .then(function(j) { return j ? JSON.parse(atob(j.content.replace(/\n/g, ''))) : []; });

  var p2 = fetch('https://api.github.com/repos/' + REPO + '/contents/data/priorities.json?ref=' + BRANCH, { headers: ghHeaders })
    .then(function(r) { return r.ok ? r.json() : null; }).catch(function() { return null; })
    .then(function(j) { return j ? JSON.parse(atob(j.content.replace(/\n/g, ''))) : {}; });

  return Promise.all([p1, p2]).then(function(results) {
    var existingDismissed = results[0];
    var existingPrioObj = results[1];

    var mergedDismissed = Array.from(new Set(existingDismissed.concat(Array.from(dismissed))));

    // Build prioData: {url: {title, source, tags, summary}} for starred cards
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

    // Merge with existing, remove dismissed
    var mergedPrio = Object.assign({}, existingPrioObj);
    Object.keys(prioData).forEach(function(url) { mergedPrio[url] = prioData[url]; });
    // Remove un-starred from repo (not in local priorities set and not carried forward)
    // Keep existing repo entries unless explicitly un-starred this session
    mergedDismissed.forEach(function(url) { delete mergedPrio[url]; });

    var msg = 'chore: sync dismissed + priorities [skip ci]';
    return ghPut(pat, 'data/dismissed.json', JSON.stringify(mergedDismissed, null, 2) + '\n', msg)
      .then(function() { return ghPut(pat, 'data/priorities.json', JSON.stringify(mergedPrio, null, 2) + '\n', msg); })
      .then(function() {
        saveDismissed(new Set());
        showingDismissed = false;
        applyState();
        alert('Synced! ' + mergedDismissed.length + ' dismissed, ' + Object.keys(mergedPrio).length + ' prioritized.');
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

buildFilters();
initStarButtons();
applyState();
