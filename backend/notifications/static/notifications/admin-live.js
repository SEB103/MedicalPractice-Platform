// Live counters, desktop pop-ups and app badge for the practice admin (Wagtail, /cms/).
// Polls a staff-only counts endpoint once a minute; pop-ups never contain patient data.
(() => {
  const script = document.currentScript;
  const countsUrl = script.dataset.countsUrl;
  const newsUrl = script.dataset.newsUrl;
  const POLL_MS = 60_000;
  const baseTitle = document.title.replace(/^\(\d+\) /, '');
  let lastEvent = null;
  let installPrompt = null;

  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/cms-app/sw.js', { scope: '/cms/' }).catch(() => {});
  }

  function setMenuCount(key, count) {
    document.querySelectorAll(`[data-live-count="${key}"]`).forEach((link) => {
      const label = link.dataset.liveLabel;
      const text = count ? `${label} (${count})` : label;
      const walker = document.createTreeWalker(link, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (node.nodeValue.trim().startsWith(label)) {
          node.nodeValue = text;
          return;
        }
      }
    });
  }

  function showPopup(data) {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    const popup = new Notification(data.latest_kind, {
      body: 'Praxis-Verwaltung',
      tag: `event-${data.latest_event}`,
    });
    popup.onclick = () => {
      window.focus();
      window.location.href = newsUrl;
    };
  }

  function apply(data) {
    const open = data.requests + data.registrations;
    setMenuCount('requests', data.requests);
    setMenuCount('registrations', data.registrations);
    setMenuCount('unseen', data.unseen);
    document.title = open ? `(${open}) ${baseTitle}` : baseTitle;
    if ('setAppBadge' in navigator) {
      (open ? navigator.setAppBadge(open) : navigator.clearAppBadge()).catch(() => {});
    }
    if (lastEvent !== null && data.latest_event !== null && data.latest_event > lastEvent) showPopup(data);
    if (data.latest_event !== null) lastEvent = Math.max(lastEvent ?? 0, data.latest_event);
  }

  async function poll() {
    try {
      const response = await fetch(countsUrl, {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      if (!response.ok || !response.headers.get('content-type')?.includes('json')) return false;
      apply(await response.json());
      return true;
    } catch {
      return true; // network hiccup: try again next minute
    }
  }

  function setupNewsPage() {
    const box = document.querySelector('[data-live-desktop]');
    if (!box) return;
    box.hidden = false;
    const enable = box.querySelector('[data-live-enable]');
    const install = box.querySelector('[data-live-install]');
    const status = box.querySelector('[data-live-status]');
    const describe = () => {
      if (!('Notification' in window)) {
        enable.hidden = true;
        status.textContent = 'Dieser Browser unterstützt keine Desktop-Benachrichtigungen.';
      } else if (Notification.permission === 'granted') {
        enable.hidden = true;
        status.textContent = 'Desktop-Benachrichtigungen sind aktiv, solange die Verwaltung geöffnet ist.';
      } else if (Notification.permission === 'denied') {
        enable.hidden = true;
        status.textContent =
          'Im Browser blockiert? Über das Schloss-Symbol in der Adresszeile erlauben und die Seite neu laden.';
      }
    };
    describe();
    enable.addEventListener('click', () => Notification.requestPermission().then(describe));
    window.addEventListener('beforeinstallprompt', (event) => {
      event.preventDefault();
      installPrompt = event;
      install.hidden = false;
    });
    install.addEventListener('click', async () => {
      if (!installPrompt) return;
      installPrompt.prompt();
      await installPrompt.userChoice;
      installPrompt = null;
      install.hidden = true;
    });
  }

  document.addEventListener('DOMContentLoaded', setupNewsPage);
  poll().then((ok) => {
    if (ok) setInterval(poll, POLL_MS);
  });
})();
