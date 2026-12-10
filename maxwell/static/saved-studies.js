const spanish = document.documentElement.lang === 'es';
const status = document.querySelector('#saved-status');
const copy = document.querySelector('#copy-address');
copy?.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(document.querySelector('#saved-address').textContent);
    status.textContent = spanish ? 'Dirección copiada' : 'Address copied';
  } catch {
    status.textContent = spanish ? 'No se ha podido copiar la dirección' : 'Could not copy the address';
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
  status.textContent = spanish ? 'Publicando…' : 'Publishing…';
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

const send = document.querySelector('#send-study');
const sendStatus = document.querySelector('#send-status');
const deliveries = document.querySelector('#confirmed-deliveries');
const projectOptions = send?.querySelector('.study-project');
for (const field of projectOptions?.querySelectorAll('input') || []) {
  field.addEventListener('invalid', () => { projectOptions.open = true; });
}

function showDelivery(answer) {
  const list = deliveries.querySelector('ul');
  if (![...list.children].some((item) => item.dataset.delivery === answer.request_id)) {
    const item = document.createElement('li');
    item.dataset.delivery = answer.request_id;
    const link = document.createElement('hoard-links');
    const result = answer.result;
    const locator = result.locator ? '#' + encodeURIComponent(result.locator) : '';
    link.textContent = result.uri + locator;
    const revision = document.createElement('code');
    revision.textContent = result.revision;
    item.append(link, ' · ', revision);
    list.append(item);
  }
  deliveries.hidden = false;
}
send?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.submitter;
  if (!button) return;
  const fields = new FormData(send);
  const design = fields.get('design');
  const revision = fields.get('design_revision');
  if (button.value === 'enclosure' && (!design || !revision)) {
    sendStatus.textContent = spanish ? 'Indica la dirección y la revisión del diseño.' : 'Enter the design address and revision.';
    sendStatus.scrollIntoView({ block: 'nearest' });
    return;
  }
  const inherited = send.dataset.inherited === 'true'
    && fields.get('project') === send.elements.project.defaultValue
    && fields.get('project_revision') === send.elements.project_revision.defaultValue;
  const body = {
    project: inherited ? null : { uri: fields.get('project'), revision: fields.get('project_revision') },
    scope: inherited && fields.get('sphere') === send.dataset.sphere ? null : { sphere: fields.get('sphere') },
    design: button.value === 'enclosure' ? { uri: design, revision } : null,
  };
  button.disabled = true;
  sendStatus.textContent = spanish ? 'Enviando…' : 'Sending…';
  sendStatus.scrollIntoView({ block: 'nearest' });
  try {
    const response = await fetch(send.dataset.endpoint + '/' + button.value, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
    const answer = await response.json();
    if (answer.status === 'done') {
      showDelivery(answer);
      sendStatus.textContent = spanish ? 'Entrega confirmada.' : 'Delivery confirmed.';
    } else if (answer.status === 'pending') {
      sendStatus.textContent = spanish ? 'La aplicación de destino está preparando la entrega.' : 'The destination app is preparing the delivery.';
    } else {
      const unavailable = ['tool_missing', 'app_down', 'app_missing'].includes(answer.code);
      sendStatus.textContent = unavailable
        ? (spanish ? 'La acción no está disponible en la aplicación de destino.' : 'This action is unavailable in the destination app.')
        : (spanish ? 'No se ha podido confirmar la entrega. Puedes volver a intentarlo.' : 'Delivery could not be confirmed. You can try again.');
    }
  } catch {
    sendStatus.textContent = spanish ? 'No se ha podido confirmar la entrega.' : 'Delivery could not be confirmed.';
  } finally {
    button.disabled = false;
  }
});

for (const link of document.querySelectorAll('[data-stl]')) {
  link.addEventListener('click', async (event) => {
    event.preventDefault();
    if (link.getAttribute('aria-busy') === 'true') return;
    link.setAttribute('aria-busy', 'true');
    status.textContent = spanish ? 'Recuperando el STL…' : 'Retrieving STL…';
    try {
      const response = await fetch(link.href);
      if (response.status === 409) {
        status.textContent = spanish ? 'La revisión guardada del STL ya no está disponible.' : 'The saved STL revision is no longer available.';
        return;
      }
      if (!response.ok) throw new Error('STL unavailable');
      const url = URL.createObjectURL(await response.blob());
      const download = Object.assign(document.createElement('a'), { href: url, download: 'maxwell-geometry.stl' });
      download.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = spanish ? 'STL de la revisión guardada descargado.' : 'STL for the saved revision downloaded.';
    } catch {
      status.textContent = spanish ? 'No se ha podido obtener el STL. Puedes volver a intentarlo.' : 'Could not retrieve the STL. You can try again.';
    } finally {
      link.removeAttribute('aria-busy');
    }
  });
}
