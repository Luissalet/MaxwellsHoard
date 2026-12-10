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

const publish = document.querySelector('#publish-study');
publish?.addEventListener('click', async () => {
  publish.disabled = true;
  status.textContent = spanish ? 'Publicando?' : 'Publishing?';
  try {
    const response = await fetch(publish.dataset.endpoint, { method: 'POST' });
    const result = await response.json();
    if (result.ok) {
      status.textContent = spanish ? 'Publicado en la memoria central' : 'Published to central memory';
    } else if (result.queued) {
      status.textContent = spanish ? 'Pendiente de publicar en la memoria central' : 'Publication to central memory queued';
    } else {
      throw new Error('Memory write failed');
    }
  } catch {
    status.textContent = spanish ? 'No se ha podido publicar. Puedes volver a intentarlo.' : 'Publication failed. You can try again.';
  } finally {
    publish.disabled = false;
  }
});
