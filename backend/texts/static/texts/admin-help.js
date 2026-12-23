// Help panel for the practice admin (Wagtail, /cms/): F1 or the "?" button shows the help topic of
// the current screen. The server picks the topic and renders the panel (texts from the catalog).
// Wagtail itself uses the "?" key for its keyboard shortcuts, so only F1 is bound here.
(() => {
  const script = document.currentScript;
  const topicUrl = script.dataset.topicUrl;
  let panel = null;
  let returnFocus = null;

  function otherDialogOpen() {
    return Array.from(document.querySelectorAll('[role="dialog"], .w-dialog')).some(
      (el) =>
        el !== panel &&
        el.getAttribute('aria-hidden') !== 'true' &&
        el.getClientRects().length > 0 && // displayed (offsetParent is null for fixed dialogs)
        getComputedStyle(el).visibility !== 'hidden',
    );
  }

  function close() {
    if (!panel || panel.hidden) return;
    panel.hidden = true;
    if (returnFocus && document.contains(returnFocus)) returnFocus.focus();
    returnFocus = null;
  }

  async function open() {
    if (otherDialogOpen()) return;
    if (!panel) {
      panel = document.createElement('aside');
      panel.className = 'mp-help';
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-labelledby', 'mp-help-title');
      panel.dataset.testid = 'admin-help-panel';
      panel.hidden = true;
      panel.addEventListener('click', (event) => {
        if (event.target.closest('[data-mp-help-close]')) close();
      });
      document.body.append(panel);
    }
    if (panel.hidden) returnFocus = document.activeElement;
    const url = `${topicUrl}?path=${encodeURIComponent(window.location.pathname + window.location.search)}`;
    const response = await fetch(url, { credentials: 'same-origin', headers: { Accept: 'text/html' } });
    if (!response.ok || response.redirected) return; // e.g. the session has expired
    panel.innerHTML = await response.text();
    panel.hidden = false;
    panel.querySelector('#mp-help-title')?.focus();
  }

  function addButton() {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'mp-help-open';
    button.textContent = '?';
    button.title = script.dataset.label;
    button.setAttribute('aria-label', script.dataset.label);
    button.setAttribute('aria-haspopup', 'dialog');
    button.dataset.testid = 'admin-help-open';
    button.addEventListener('click', () => open());
    document.body.append(button);
  }

  document.addEventListener('keydown', (event) => {
    if (event.key === 'F1' && document.querySelector('.mp-help-open')) {
      event.preventDefault();
      open();
    } else if (event.key === 'Escape' && panel && !panel.hidden) {
      event.stopPropagation();
      close();
    }
  });

  function start() {
    if (document.querySelector('#wagtail-sidebar')) addButton(); // not on the login page
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
