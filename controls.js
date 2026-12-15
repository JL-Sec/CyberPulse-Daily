const theme = document.getElementById('theme');
function applyTheme(light) {
  document.querySelector('meta[name=theme-color]').content = light ? '#ffffff' : '#090f1c';
  document.body.classList.toggle('light', light);
  window.dispatchEvent(new CustomEvent('pulse-theme', {detail:light}));
  theme.textContent = light ? 'Dark mode' : 'Light mode';
}
try { applyTheme(localStorage.getItem('pulse-mode') === 'light'); } catch {}
theme.hidden = false;
theme.onclick = () => {
  const light = !document.body.classList.contains('light');
  applyTheme(light);
  try { localStorage.setItem('pulse-mode', light ? 'light' : 'dark'); } catch {}
};
const search = document.getElementById('search');
if (search) {
  const status = document.getElementById('status');
  const initial = status.textContent;
  search.hidden = false;
  search.oninput = () => {
    const term = search.value.trim().toLowerCase();
    let matches = 0;
    for (const row of document.querySelectorAll('.row')) {
      row.hidden = !row.dataset.text.toLowerCase().includes(term);
      if (!row.hidden) matches++;
    }
    for (const month of document.querySelectorAll('.month')) {
      month.hidden = !month.querySelector('.row:not([hidden])');
    }
    status.textContent = term ? matches + ' matching edition' + (matches === 1 ? '' : 's') : initial;
  };
}
const edition = document.querySelector('.edition-date time');
const filters = document.getElementById('filters');
if (edition || filters) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(new Date());
  const uk = Object.fromEntries(parts.map(part => [part.type, part.value]));
  const today = [uk.year, uk.month, uk.day].join('-');
  for (const row of document.querySelectorAll('[data-update]')) {
    const ago = (Date.parse(today) - Date.parse(row.dataset.update)) / 86400000;
    if (ago === 0 || ago === 1) {
      const label = document.createElement('div');
      label.className = 'recent';
      label.textContent = ago ? 'Updated yesterday' : 'Updated today';
      row.querySelector('time').after(label);
    }
  }
  if (edition && edition.dateTime === today) {
    document.getElementById('edition-heading').textContent = 'Today’s briefing';
    document.querySelector('.cta a').textContent = 'Read today’s briefing →';
  }
}

if (filters) {
  const query = filters.querySelector('input');
  const choices = [...filters.querySelectorAll('select')];
  const cases = [...document.querySelectorAll('a.incident')];
  const total = document.getElementById('total');
  function refresh() {
    let count = 0;
    const term = query.value.trim().toLowerCase();
    for (const row of cases) {
      const text = row.textContent + ' ' + row.dataset.actor;
      row.hidden = !text.toLowerCase().includes(term) ||
        choices.some(s => s.value && row.dataset[s.dataset.key] !== s.value);
      if (!row.hidden) count++;
    }
    total.textContent = count ? count + (count === 1 ? ' incident' : ' incidents') : 'No matching incidents. Try resetting the filters.';
  }
  filters.hidden = false;
  filters.oninput = refresh;
  filters.querySelector('button').onclick = () => {
    query.value = '';
    choices.forEach(s => { s.value = ''; });
    refresh();
    query.focus();
  };
  refresh();
}

const reverse = document.getElementById('reverse');
if (reverse) {
  const timeline = document.querySelector('.history');
  reverse.hidden = timeline.children.length < 2;
  reverse.onclick = () => {
    timeline.replaceChildren(...Array.from(timeline.children).reverse());
    reverse.textContent = reverse.textContent === 'Newest first' ? 'Oldest first' : 'Newest first';
  };
}

if (edition) {
  const tabs = document.querySelectorAll('.tabs a');
  function markTab() {
    const active = location.hash === '#archive' ? 2 : 0;
    tabs.forEach((tab, i) => {
      if (i === active) tab.setAttribute('aria-current', 'page');
      else tab.removeAttribute('aria-current');
    });
  }
  markTab();
  window.addEventListener('hashchange', markTab);
}
const offlineNotice = document.getElementById('offline');
function showConnection() { offlineNotice.hidden = navigator.onLine && !offlineNotice.hasAttribute('data-saved'); }
showConnection();
window.addEventListener('offline', showConnection);
window.addEventListener('online', () => {
  showConnection();
  if (edition && !search.value && !location.hash) location.reload();
});

if ('serviceWorker' in navigator && isSecureContext && location.protocol !== 'file:') {
  const worker = new URL('sw.js', document.querySelector('link[rel=manifest]').href);
  const firstVisit = !navigator.serviceWorker.controller;
  navigator.serviceWorker.register(worker, {updateViaCache:'none'})
    .then(() => navigator.serviceWorker.ready)
    .then(registration => {
      if (!navigator.onLine) return;
      if (edition) registration.active.postMessage(document.querySelector('.cta a').href);
      else if (firstVisit) registration.active.postMessage(location.href);
    }).catch(() => { /* Ordinary navigation works without offline storage. */ });

  // Refresh the landing page when returning after a break, without interrupting reading.
  let lastSeen = Date.now();
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) lastSeen = Date.now();
    else if (edition && navigator.onLine && !location.hash && !search.value &&
             Date.now() - lastSeen > 10 * 60 * 1000) location.reload();
  });
}

// Only open a destination after the reader chooses it.
function shareOptions(title, url) {
  const dialog = document.createElement('dialog');
  dialog.className = 'share-options';
  dialog.setAttribute('aria-labelledby', 'share-heading');
  dialog.innerHTML = `<form method="dialog"><h2 id="share-heading">Share</h2>
    <button aria-label="Close share options">Close</button></form>
    <p></p><div class="destinations"><a target="_blank" rel="noopener noreferrer">WhatsApp</a>
    <a>Email</a><button type="button">Copy link</button></div>
    <input readonly aria-label="Public link"><div role="status"></div>`;
  dialog.querySelector('p').textContent = title;
  const [whatsapp, email] = dialog.querySelectorAll('a');
  whatsapp.href = 'https://wa.me/?text=' + encodeURIComponent(title + '\n' + url);
  email.href = 'mailto:?subject=' + encodeURIComponent(title) + '&body=' + encodeURIComponent(url);
  const input = dialog.querySelector('input');
  input.value = url;
  input.onclick = () => input.select();
  const status = dialog.querySelector('[role=status]');
  dialog.querySelector('.destinations button').onclick = async () => {
    try {
      await navigator.clipboard.writeText(url);
      status.textContent = 'Link copied';
    } catch {
      input.focus();
      input.select();
      status.textContent = 'Copy the selected link.';
    }
  };
  dialog.onclose = () => dialog.remove();
  document.body.append(dialog);
  dialog.showModal();
}

for (const link of document.querySelectorAll('.share')) {
  link.addEventListener('click', async event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const title = link.dataset.title;
    const url = link.href;
    if (navigator.share) {
      try {
        await navigator.share({title, text: title, url});
        return;
      } catch (error) {
        if (error.name === 'AbortError') return;
      }
    }
    if (typeof HTMLDialogElement !== 'undefined') shareOptions(title, url);
    else window.prompt('Copy this link', url);
  });
}
