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
function londonDate(now) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(now);
  const uk = Object.fromEntries(parts.map(part => [part.type, part.value]));
  return [uk.year, uk.month, uk.day].join('-');
}

if (edition && edition.dateTime === londonDate(Date.now())) {
    document.getElementById('edition-heading').textContent = 'Today’s briefing';
    document.querySelector('.cta a').textContent = 'Read today’s briefing →';
}

if (filters) {
  const query = filters.querySelector('input');
  const choices = [...filters.querySelectorAll('select')];
  const reports = document.getElementById('reports');
  const cases = [...reports.querySelectorAll('a.incident')];
  const order = document.getElementById('order');
  const total = document.getElementById('total');
  const ukDay = new Intl.DateTimeFormat('en-GB', {
    timeZone:'Europe/London', day:'numeric', month:'short', year:'numeric'
  });
  const dateOnly = new Intl.DateTimeFormat('en-GB', {
    timeZone:'UTC', day:'numeric', month:'short', year:'numeric'
  });
  function statusRank(row) {
    const state = row.dataset.state;
    if (state === 'Investigating') return 0;
    return ['Ongoing','Active','Notifying','Recovering','Recovery unconfirmed'].includes(state) ? 1 : 2;
  }
  const sorts = {
    latest: () => 0, // The static page is already ordered by activity.
    oldest: (a,b) => a.dataset.activity.localeCompare(b.dataset.activity),
    disclosure: (a,b) => b.dataset.disclosed.localeCompare(a.dataset.disclosed),
    name: (a,b) => a.dataset.name.localeCompare(b.dataset.name,'en-GB'),
    active: (a,b) => statusRank(a) - statusRank(b)
  };

  let displayedDay;
  function refresh() {
    const now = Date.now();
    const today = ukDay.format(now);
    // Subtract a calendar day, including on UK clock-change weekends.
    displayedDay = londonDate(now);
    const yesterday = dateOnly.format(Date.parse(displayedDay) - 86400000);
    const term = query.value.trim().toLowerCase();
    const content = document.createDocumentFragment();
    const byDisclosure = order.value === 'disclosure';
    document.getElementById('date-label').textContent = byDisclosure ? 'First disclosure' : 'CyberPulse activity';
    let count = 0, previous = '';
    for (const row of [...cases].sort(sorts[order.value])) {
      const data = row.dataset;
      const day = ukDay.format(Date.parse(data.activity));
      const age = now - Date.parse(data.activity);
      const badge = row.querySelector('.fresh');
      badge.hidden = age < 0 || age >= 86400000;
      badge.textContent = data.kind === 'Added' ? 'NEW' : 'UPDATED';
      const time = row.querySelector('time');
      if (byDisclosure) {
        time.textContent = data.disclosed ? 'Disclosed ' + dateOnly.format(Date.parse(data.disclosed)) : 'Disclosure unknown';
        if (data.disclosed) time.dateTime = data.disclosed;
        else time.removeAttribute('datetime');
      } else {
        time.dateTime = data.activity;
        time.textContent = data.kind + ' ' + day;
      }
      const text = [data.name,data.actor,data.country,data.sector,data.state,row.querySelector('.route').textContent].join(' ');
      row.hidden = !text.toLowerCase().includes(term) ||
        choices.some(s => s.value && data[s.dataset.key] !== s.value);
      if (!row.hidden) {
        count++;
        const group = day === today ? 'Today' : day === yesterday ? 'Yesterday' : 'Earlier incidents';
        if (order.value === 'latest' && group !== previous) {
          const heading = document.createElement('h3');
          heading.textContent = group;
          content.append(heading);
          previous = group;
        }
      }
      content.append(row);
    }
    reports.replaceChildren(content);
    total.textContent = count ? count + (count === 1 ? ' incident' : ' incidents') : 'No matching incidents. Try resetting the filters.';
  }
  filters.hidden = false;
  document.getElementById('order-label').hidden = false;
  filters.oninput = order.onchange = refresh;
  filters.querySelector('button').onclick = () => {
    query.value = '';
    choices.forEach(s => { s.value = ''; });
    order.value = 'latest';
    refresh();
    query.focus();
  };
  let timer;
  function syncDates() {
    clearTimeout(timer);
    if (document.hidden) return;
    const now = Date.now();
    if (displayedDay !== londonDate(now)) refresh();
    // Keep keyboard focus on the current row when badges expire.
    let delay = 60000;
    for (const row of cases) {
      const age = now - Date.parse(row.dataset.activity);
      row.querySelector('.fresh').hidden = age < 0 || age >= 86400000;
      if (age >= 0 && age < 86400000) delay = Math.min(delay, 86400000 - age);
    }
    timer = setTimeout(syncDates, delay);
  }
  document.addEventListener('visibilitychange', syncDates);
  window.addEventListener('pageshow', syncDates);
  syncDates();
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
