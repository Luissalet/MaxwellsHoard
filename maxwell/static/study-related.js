(() => {
  const related = document.querySelector('#family-related');
  if (!related) return;
  const spanish = document.documentElement.lang === 'es';
  const jump = document.querySelector('#related-jump');
  let slowTimer;
  related.addEventListener('hoard-related-state', (event) => {
    clearTimeout(slowTimer);
    const { state } = event.detail;
    if (jump) {
      const count = related.data?.items?.length || 0;
      jump.textContent = spanish ? `Relacionado (${count})` : `Related (${count})`;
      jump.hidden = !count;
    }
    const root = related.shadowRoot;
    if (!root) return;
    if (state === 'loading') {
      slowTimer = setTimeout(() => {
        const status = root.querySelector('.status');
        if (related.state === 'loading' && status) status.textContent = spanish ? 'Sigue buscando…' : 'Still looking…';
      }, 1500);
    } else if (state === 'unavailable') {
      const note = root.querySelector('.note');
      if (!note) return;
      const stopped = related.data?.reason === 'memory_unavailable';
      note.textContent = stopped
        ? (spanish ? 'La memoria central no está en marcha.' : 'The central memory is not running.')
        : (spanish ? 'La memoria central no ha podido contestar.' : 'The central memory could not answer.');
    }
  });
  jump?.addEventListener('click', () => {
    related.scrollIntoView({ block: 'center' });
    related.shadowRoot?.querySelector('.head')?.focus({ preventScroll: true });
  });
  function openRelated(event) {
    if (event.button > 1 || (event.type === 'auxclick' && event.button !== 1)) return;
    const link = event.composedPath().find((node) => node.dataset?.uri);
    if (!link || !window.hoardLinks) return;
    const item = related.data?.items.find((row) => row.uri === link.dataset.uri);
    if (!item) return;
    event.preventDefault();
    event.stopPropagation();
    link.setAttribute('data-hoard-uri', item.uri);
    if (item.locator) link.setAttribute('data-hoard-locator', item.locator);
    const actions = document.querySelector('#record-actions, .saved-actions');
    const opener = window.hoardLinks.enhance(actions, { lang: document.documentElement.lang });
    opener.open(link, { tab: event.button === 1 || event.ctrlKey || event.metaKey });
  }
  related.addEventListener('click', openRelated, true);
  related.addEventListener('auxclick', openRelated, true);
})();
