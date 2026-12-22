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

const picker = send?.querySelector('.project-picker');
if (picker) {
  const button = picker.querySelector('.find-projects');
  const message = picker.querySelector('[role=status]');
  const choices = picker.querySelector('.project-choices');
  const query = send.elements.project_query;
  const selection = send.elements.project_choice;
  let projects = [];
  button.addEventListener('click', async () => {
    button.disabled = true;
    choices.hidden = true;
    message.textContent = spanish ? 'Buscando proyectos…' : 'Finding projects…';
    try {
      const params = new URLSearchParams({ q: query.value.trim() });
      const response = await fetch('/api/studies/projects?' + params);
      const data = await response.json();
      if (!response.ok || !data.ok) throw new Error('Project catalogue unavailable');
      projects = data.projects;
      const placeholder = new Option(spanish ? 'Elige un proyecto' : 'Choose a project', '');
      selection.replaceChildren(placeholder, ...projects.map((row, index) => new Option(row.name, String(index))));
      choices.hidden = projects.length === 0;
      message.textContent = projects.length ? '' : (spanish ? 'No hay proyectos que coincidan.' : 'No matching projects.');
    } catch {
      message.textContent = spanish
        ? 'No se ha podido consultar Atlas. Puedes indicar el proyecto a mano.'
        : 'Could not reach Atlas. You can enter the project manually.';
    } finally {
      button.disabled = false;
    }
  });
  query.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    button.click();
  });
  selection.addEventListener('change', () => {
    if (selection.value === '') return;
    const project = projects[Number(selection.value)];
    send.elements.project.value = project.project.uri;
    send.elements.project_revision.value = project.project.revision;
    const sphere = send.elements.sphere;
    if ([...sphere.options].some((option) => option.value === project.scope.sphere)) sphere.value = project.scope.sphere;
    message.textContent = spanish ? `Seleccionado: ${project.name}` : `Selected: ${project.name}`;
  });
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
    ...(fields.has('base_id') ? { base_id: fields.get('base_id'), candidate_id: fields.get('candidate_id') } : {}),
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

const thermal = document.querySelector('#thermal-case form');
thermal?.elements.coverage.addEventListener('change', () => {
  const rectangle = thermal.elements.coverage.value === 'rectangle';
  const fields = thermal.querySelector('fieldset');
  fields.hidden = !rectangle;
  for (const input of fields.querySelectorAll('input')) input.required = rectangle;
});
function bindSavedOperation(form, payload, locationFor, pending) {
  form?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = event.submitter || form.querySelector('button');
    const message = form.parentElement.querySelector('[role=status]');
    button.disabled = true;
    message.textContent = pending;
    try {
      const response = await fetch(form.dataset.endpoint, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload(new FormData(form))),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = data.detail;
        message.textContent = [detail?.error, ...(detail?.questions || [])].filter(Boolean).join(' ')
          || (spanish ? 'No se ha podido completar la operación.' : 'The operation could not be completed.');
        return;
      }
      location.href = locationFor(data);
    } catch {
      message.textContent = spanish ? 'No se ha podido completar la operación. Puedes reintentarlo.' : 'The operation could not be completed. You can try again.';
    } finally {
      button.disabled = false;
    }
  });
}

function comparisonLocation(result) {
  return '/studies/compare?' + new URLSearchParams({ base: result.base_id, candidate: result.record_id });
}

bindSavedOperation(thermal, (fields) => ({
  power_w: Number(fields.get('power_w')),
  area_mm: fields.get('coverage') === 'rectangle'
    ? Object.fromEntries(['x0', 'y0', 'x1', 'y1'].map((key) => [key, Number(fields.get(key))])) : null,
  name: fields.get('name'),
}), comparisonLocation, spanish ? 'Calculando el caso térmico…' : 'Solving the thermal case…');

bindSavedOperation(document.querySelector('#mesh-study form'), (fields) => ({
  levels: fields.get('levels').trim().split(/\s+/).filter(Boolean).map((value) => Number(value.replace(',', '.'))),
  quantities: fields.getAll('quantities'),
}), (result) => '/studies/' + encodeURIComponent(result.record_id),
spanish ? 'Calculando el refinamiento…' : 'Running mesh refinement…');

bindSavedOperation(document.querySelector('#power-sweep form'), (fields) => ({
  powers_w: fields.get('powers_w').trim().split(/\s+/).filter(Boolean).map((value) => Number(value.replace(',', '.'))),
}), (result) => '/studies/' + encodeURIComponent(result.record_id),
spanish ? 'Calculando el barrido…' : 'Running the power sweep…');

bindSavedOperation(document.querySelector('#elastic-case form'), (fields) => ({
  edge: fields.get('edge'), name: fields.get('name'),
  fx: Number(fields.get('fx')), fy: Number(fields.get('fy')),
  from_mm: fields.get('from_mm') === '' ? null : Number(fields.get('from_mm')),
  to_mm: fields.get('to_mm') === '' ? null : Number(fields.get('to_mm')),
}), comparisonLocation, spanish ? 'Calculando el caso elástico…' : 'Solving the elastic case…');

bindSavedOperation(document.querySelector('#solve-variant'), (fields) => ({
  variant_id: Number(fields.get('variant_id')),
}), (result) => '/studies/' + encodeURIComponent(result.record_id),
spanish ? 'Calculando la variante…' : 'Solving the variant…');

bindSavedOperation(document.querySelector('#save-comparison'), (fields) => ({
  base: fields.get('base'), candidate: fields.get('candidate'),
}), (result) => '/studies/' + encodeURIComponent(result.id),
spanish ? 'Guardando la comparación…' : 'Saving the comparison…');

const comparison = document.querySelector('#compare-form');
comparison?.elements.base.addEventListener('change', () => {
  const base = comparison.elements.base.selectedOptions[0];
  const candidate = comparison.elements.candidate;
  const previous = candidate.value;
  const empty = candidate.options[0];
  const available = [];
  for (const option of [...candidate.options].slice(1)) {
    const compatible = option.value !== base.value && option.dataset.physics === base.dataset.physics;
    option.hidden = option.disabled = !compatible;
    if (compatible) available.push(option.value);
  }
  empty.hidden = empty.disabled = available.length > 0;
  candidate.value = available.includes(previous) ? previous : available[0] || '';
  comparison.querySelector('button').disabled = !candidate.value;
});
