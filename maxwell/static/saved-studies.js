const spanish = document.documentElement.lang === 'es';
const status = document.querySelector('#saved-status');
const copy = document.querySelector('#copy-address');
copy?.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(document.querySelector('#saved-address').textContent);
    status.textContent = spanish ? 'Direcci?n copiada' : 'Address copied';
  } catch {
    status.textContent = spanish ? 'No se ha podido copiar la direcci?n' : 'Could not copy the address';
  }
});

const arrival = document.querySelector('[data-hoard-arrived]');
if (arrival) {
  arrival.focus({ preventScroll: true });
  arrival.scrollIntoView({ block: 'center' });
  window.setTimeout(() => arrival.removeAttribute('data-hoard-arrived'), 4000);
}
