const recordsTab = document.querySelector('#tab-records, [data-tab="records"]');
if (recordsTab) {
  const link = document.createElement('a');
  link.href = '/studies';
  link.className = 'hoard-btn';
  link.textContent = document.documentElement.lang === 'es' ? 'Comparar estudios guardados' : 'Compare saved studies';
  recordsTab.parentElement.insertAdjacentElement('afterend', link);
}

const model = document.querySelector('#vulcan-id');
if (model) {
  const spanish = document.documentElement.lang === 'es';
  const label = document.querySelector('label[for="vulcan-id"]');
  if (label) label.textContent = spanish ? 'ID o dirección del modelo' : 'Model ID or address';
  model.placeholder = 'hoard://vulcan/model/…';
  const incoming = new URLSearchParams(location.search).get('model');
  if (incoming) {
    model.value = incoming;
    model.focus();
  }
}
