// Free times for the practice team: a day and its free times above a "start" field. Choosing a time
// fills the field, which stays editable for exceptions and works alone without JavaScript.
// The server renders the settings and texts as data attributes (appointments/widgets.py).
(() => {
  const pad = (number) => String(number).padStart(2, '0');

  function today() {
    const now = new Date();
    return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  }

  function attach(input) {
    const { slotUrl, slotService, slotServiceInput, slotExclude } = input.dataset;
    const texts = JSON.parse(input.dataset.slotTexts);
    const serviceInput = slotServiceInput && document.getElementById(slotServiceInput);
    const separator = input.type === 'datetime-local' ? 'T' : ' ';
    let latest = 0; // ignores answers that arrive after a newer question

    const picker = document.createElement('div');
    picker.className = 'mp-slots';
    picker.dataset.testid = 'slot-picker';
    const label = document.createElement('label');
    label.textContent = texts.day;
    const day = document.createElement('input');
    day.type = 'date';
    day.min = today();
    day.id = `${input.id}-slot-day`;
    label.htmlFor = day.id;
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    const times = document.createElement('div');
    times.className = 'mp-slots__times';
    times.setAttribute('role', 'group');
    times.setAttribute('aria-label', texts.times);
    picker.append(label, day, status, times);
    const field = input.closest('[data-field-input]') ?? document.querySelector(`label[for="${input.id}"]`);
    (field ?? input).before(picker);

    function markSelected() {
      for (const button of times.children)
        button.setAttribute('aria-pressed', String(input.value === `${day.value}${separator}${button.textContent}`));
    }

    async function load() {
      const question = ++latest;
      const service = slotService || serviceInput?.value;
      times.replaceChildren();
      status.textContent = service ? '' : texts.service;
      if (!service || !day.value) return;
      const query = new URLSearchParams({ service, day: day.value });
      if (slotExclude) query.set('exclude', slotExclude);
      let slots = null;
      try {
        const response = await fetch(`${slotUrl}?${query}`, {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        });
        if (response.ok && !response.redirected) slots = (await response.json()).slots; // redirected: signed out
      } catch {
        // Shown below; the start field still works.
      }
      if (question !== latest) return;
      status.textContent = slots === null ? texts.failed : slots.length ? texts.choose : texts.none;
      for (const slot of slots ?? []) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'button button-small button-secondary';
        button.textContent = slot;
        button.addEventListener('click', () => {
          input.value = `${day.value}${separator}${slot}`;
          input.dispatchEvent(new Event('change', { bubbles: true }));
        });
        times.append(button);
      }
      markSelected();
    }

    const prefilled = /^\d{4}-\d\d-\d\d/.exec(input.value || input.dataset.slotDay || '')?.[0] ?? '';
    day.value = prefilled > today() ? prefilled : today();
    day.addEventListener('change', load);
    serviceInput?.addEventListener('change', load);
    input.addEventListener('input', markSelected);
    input.addEventListener('change', markSelected);
    load();
  }

  function start() {
    document.querySelectorAll('input[data-slot-url]').forEach(attach);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
