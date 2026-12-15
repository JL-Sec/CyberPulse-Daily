const theme = document.getElementById('theme');
function applyTheme(light) {
  document.body.classList.toggle('light', light);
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
if (edition) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(new Date());
  const uk = Object.fromEntries(parts.map(part => [part.type, part.value]));
  if (edition.dateTime === [uk.year, uk.month, uk.day].join('-')) {
    document.getElementById('edition-heading').textContent = 'Today’s briefing';
    document.querySelector('.cta a').textContent = 'Read today’s briefing →';
  }
}
