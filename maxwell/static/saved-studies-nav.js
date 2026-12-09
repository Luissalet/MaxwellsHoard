const recordsTab = document.querySelector('#tab-records, [data-tab="records"]');
if (recordsTab) {
  const link = document.createElement('a');
  link.href = '/studies';
  link.className = 'hoard-btn';
  link.textContent = document.documentElement.lang === 'es' ? 'Comparar estudios guardados' : 'Compare saved studies';
  recordsTab.parentElement.insertAdjacentElement('afterend', link);
}
