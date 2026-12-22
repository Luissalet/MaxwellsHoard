import { panel } from '/static/frame.js';

const $ = (s, root = document) => root.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
let current = null, lastOperation = null;
const language = document.documentElement.lang;
const spanish = language === 'es';
const translations = new Map(Object.entries({
  'Commission': 'Encargo', 'Worked example': 'Ejemplo resuelto', 'Open example': 'Abrir ejemplo',
  'Copy address': 'Copiar dirección', 'Address copied': 'Dirección copiada', 'Could not copy the address': 'No se ha podido copiar la dirección',
  'Problem (SI units, temperatures in °C)': 'Problema (unidades SI, temperaturas en °C)',
  'Check': 'Comprobar', 'Solve': 'Resolver', 'Refinement study': 'Estudio de refinamiento',
  'Geometry from Vulcan': 'Geometría de Vulcan',
  'A constant-thickness STL becomes the profile; physics, materials and conditions of the problem above are kept.':
    'Un STL de espesor constante se convierte en el perfil y conserva la física, los materiales y las condiciones del problema.',
  'Vulcan model id': 'Identificador del modelo en Vulcan', "model id in Vulcan's Hoard": "Identificador en Vulcan's Hoard",
  'or an STL file': 'o un archivo STL', 'Sampling resolution (mm, empty = automatic)': 'Resolución de muestreo (mm, vacío = automática)',
  'Import geometry': 'Importar geometría', 'Variants': 'Variantes', 'List of {name, changes: {dotted.path: value}}':
    'Lista de {name, changes: {ruta.con.puntos: valor}}', 'Design search': 'Búsqueda de diseños',
  'Parameters, objective, held-out cases': 'Parámetros, objetivo y casos reservados', 'Search designs': 'Buscar diseños',
  'Result': 'Resultado', 'Study': 'Estudio', 'References': 'Referencias', 'Records': 'Registros',
  'Results and studies': 'Resultados y estudios', 'Pick an example and press Solve.': 'Elige un ejemplo y pulsa Resolver.',
  'Deformed shape (exaggerated)': 'Forma deformada (exagerada)', 'Field': 'Campo', 'Summary': 'Resumen',
  'Requirements': 'Requisitos', 'Probes': 'Sondas', 'Assumptions': 'Hipótesis',
  'Run a refinement study, a comparison or a design search.': 'Ejecuta un estudio de refinamiento, una comparación o una búsqueda de diseños.',
  'Solve a saved variant': 'Resolver una variante guardada',
  'View recomputed field': 'Ver mapa recalculado',
  'Recomputing the saved mesh…': 'Recalculando con la malla guardada…',
  'Field recomputed from the saved input.': 'Mapa recalculado con la entrada guardada.',
  'The recomputed result has no field map.': 'El resultado recalculado no incluye mapa.',
  'Back to saved solve': 'Volver al cálculo guardado',
  'Loading…': 'Cargando…', 'Back to records': 'Volver a los registros', 'View JSON': 'Ver JSON', 'Compare or send': 'Comparar o enviar',
  'This item is no longer available.': 'Este elemento ya no está.', 'Back to examples': 'Volver a los ejemplos',
  'Back to references': 'Volver a las referencias', 'Open reference': 'Abrir referencia',
  'Could not load this item.': 'No se ha podido cargar este elemento.', 'Retry': 'Reintentar',
  'reference': 'referencia', 'kind': 'tipo', 'saved': 'guardado', 'physics': 'física', 'verdict': 'resultado',
  'when': 'fecha', 'name': 'nombre', 'id': 'identificador', 'quantity': 'magnitud', 'error': 'error', 'source': 'fuente',
  'solve': 'cálculo', 'refinement': 'refinamiento', 'compare': 'comparación', 'search': 'búsqueda',
  'thermal': 'térmica', 'elastic': 'elasticidad', 'pass': 'cumple', 'fail': 'no cumple',
  'No saved studies yet.': 'Aún no hay estudios guardados.', 'Verify': 'Verificar',
  'Problems with a closed-form answer. The solver is trusted only as far as these pass.':
    'Problemas con solución analítica. Las comprobaciones indican en qué casos coincide el cálculo.',
  'Its problem is loaded in the editor.': 'Su problema está cargado en el editor.',
  'Private item: the memory is not asked.': 'Elemento privado: no se consulta la memoria.',
  'The central memory is not running.': 'La memoria central no está en marcha.',
  'The central memory could not answer.': 'La memoria central no ha podido contestar.',
  'Still looking…': 'Sigue buscando…', 'Changed condition': 'Condición modificada', 'expected': 'esperado',
  'responds as expected': 'responde como se esperaba', 'unexpected': 'respuesta inesperada',
  'Reference passes': 'La referencia coincide', 'Reference fails': 'La referencia no coincide',
  'Which vent layout keeps the board under its temperature limit?': '¿Qué posición de la ventilación mantiene la placa dentro del límite térmico?',
  'Bracket: deformation and mass for several materials and thicknesses': 'Soporte: deformación y masa con distintos materiales y espesores',
  'Cantilever beam, end load': 'Viga en voladizo con carga en el extremo',
  'Square plate, uniform heating, edges at 20 C': 'Placa cuadrada con calentamiento uniforme y bordes a 20 °C',
  'Wall, fixed temperature one side, convection the other': 'Pared con temperatura fija en un lado y convección en el otro',
  'Missing information': 'Faltan datos', 'Problem not valid': 'Problema no válido',
  'No requirements stated.': 'No se han indicado requisitos.', 'No probes.': 'No hay sondas.',
  'Verdict': 'Resultado', 'Saved as record': 'Guardado como registro', 'Record': 'Registro',
  'Mesh refinement': 'Refinamiento de malla', 'Comparison': 'Comparación', 'Import': 'Importación',
  'level': 'nivel', 'element size': 'tamaño del elemento', 'unknowns': 'incógnitas', 'status': 'estado',
  'observed order': 'orden observado', 'extrapolated': 'extrapolado', 'estimated error': 'error estimado',
  'variant': 'variante', 'probe': 'sonda', 'values': 'valores', 'limit': 'límite', 'value': 'valor',
  'meets': 'cumple', 'fails': 'no cumple', 'Finalists re-checked': 'Finalistas comprobados',
  'parameters': 'parámetros', 'fine mesh': 'malla fina', 'held-out cases': 'casos reservados',
  'accepted': 'aceptado', 'rejected': 'rechazado',
  'max temperature': 'temperatura máxima', 'min temperature': 'temperatura mínima',
  'heat in (sources + flux)': 'calor entrante (fuentes y flujo)', 'energy balance residual': 'residuo del balance energético',
  'max displacement': 'desplazamiento máximo', 'max von Mises (averaged)': 'tensión de von Mises máxima (promediada)',
  'safety factor vs yield': 'factor de seguridad frente al límite elástico', 'mass': 'masa',
  'applied force Fy': 'fuerza aplicada Fy', 'reaction Fy': 'reacción Fy', 'equilibrium residual': 'residuo de equilibrio',
  'mesh': 'malla', 'Results table': 'Tabla de resultados',
  "Part": "Pieza",
  "List": "Lista",
  "New": "Nuevo",
  "Heat": "Calor",
  "Force": "Esfuerzo",
  "A part that heats up": "Una pieza que se calienta",
  "A part that holds weight": "Una pieza que sujeta peso",
  "Width": "Ancho",
  "Height": "Alto",
  "Thickness": "Grosor",
  "Air around": "Aire alrededor",
  "Air": "Aire",
  "Cooling by air": "Paso del aire",
  "Still air": "Quieto",
  "Some draught": "Algo de corriente",
  "Fan": "Ventilador",
  "Areas": "Zonas",
  "Edges": "Bordes",
  "Limits": "Límites",
  "Add": "Añadir",
  "Remove": "Quitar",
  "Heat source": "Fuente de calor",
  "Hole": "Hueco",
  "Ventilated area": "Zona ventilada",
  "Other material": "Otro material",
  "Support": "Sujeción",
  "Weight": "Peso",
  "Fixed temperature": "Temperatura fija",
  "Air along the edge": "Aire en el borde",
  "Power": "Potencia",
  "left": "izquierdo",
  "right": "derecho",
  "top": "superior",
  "bottom": "inferior",
  "Edge": "Borde",
  "Load": "Presión",
  "Temperature": "Temperatura",
  "Part name": "Nombre de la pieza",
  "Sideways": "De lado (N)",
  "From": "Desde",
  "To": "Hasta",
  "at most": "como mucho",
  "at least": "como poco",
  "Own weight": "Peso propio",
  "Meets every limit": "Cumple todos los límites",
  "Does not meet the limits": "No cumple los límites",
  "No limits set": "Sin límites puestos",
  "Find a study by name": "Buscar un estudio",
  "Saved studies": "Estudios guardados",
  "Compare saved studies": "Comparar estudios guardados",
  "studies": "estudios",
  "Save this calculation": "Guardar el cálculo",
  "Try values": "Probar valores",
  "Find the best": "Buscar el mejor",
  "What changes": "Qué cambia",
  "Values": "Valores",
  "What to reach": "Qué se busca",
  "Lowest mass": "La menor masa",
  "Lowest temperature": "La menor temperatura",
  "Lowest displacement": "Que se doble menos",
  "Highest safety": "La mayor seguridad",
  "Choose what can change": "Elige qué puede cambiar y entre qué valores",
  "Write at least two values": "Escribe al menos dos valores",
  "As data": "Como datos",
  "Mesh": "Malla",
  "none": "ninguna",
  "Meet every requirement": "Cumplen todos los límites",
  "Recommended": "Aconsejado",
  "no candidate survived the checks": "ninguno supera las comprobaciones",
  "Trade-off": "Equilibrio entre dos cosas",
  "candidates tried": "diseños probados",
  "meet the limits": "cumplen los límites",
  "Problem is complete and valid.": "El problema está completo.",
  "temperature": "temperatura",
  "displacement": "desplazamiento",
  "von mises": "tensión",
  "Mass": "Masa",
  "Safety": "Seguridad",
  "Maximum temperature": "Temperatura máxima",
  "Maximum displacement": "Desplazamiento máximo",
  "Peak stress": "Tensión máxima",
  "Heat balance": "balance de calor",
  "Force balance": "equilibrio de fuerzas",
  "closes": "cuadra",
  "does not close": "no cuadra",
  "Structural steel S235": "Acero S235",
  "Aluminium 6061-T6": "Aluminio 6061-T6",
  "Copper (annealed)": "Cobre recocido",
  "FR-4 board with copper planes (in-plane effective)": "Placa FR-4 con cobre",
  "ABS plastic": "ABS",
  "PLA plastic": "PLA",
  "PETG plastic": "PETG",
  "not converging (singular point or mesh too coarse)": "no converge: punto singular o malla gruesa",
  "converging": "convergiendo",
  "converged": "convergido",
  "oscillating": "oscilante",
  "Import a part": "Importar una pieza",
  "Solving…": "Calculando…",
  "Not saved": "Sin guardar",
  "A peak that keeps growing is a singular point (a sharp corner, the end of a clamped edge), not a prediction of failure.": "Un pico que sigue creciendo es un punto singular (una esquina viva, el extremo de un borde sujeto), no una predicción de rotura.",
  "Edges with no condition are insulated; heat sources are spread uniformly over their region.": "Los bordes sin condición están aislados y cada fuente reparte su calor por igual en su zona.",
  "Steady-state conduction; properties independent of temperature; no radiation unless included in a convection coefficient.": "Conducción estacionaria, con propiedades que no cambian con la temperatura. La radiación solo cuenta si va incluida en el paso del aire.",
  "Linear elasticity, plane stress, small displacements; no contact, buckling or plasticity checked.": "Elasticidad lineal, tensión plana y desplazamientos pequeños. No se comprueban contacto, pandeo ni plasticidad.",
  "Edges with no condition are free; forces are spread uniformly along their segment.": "Los bordes sin condición están libres y cada fuerza se reparte por igual en su tramo.",
  "Stresses at re-entrant corners and at the ends of clamped edges are singular: their value grows with refinement. Use the refinement study before trusting a peak.": "La tensión en las esquinas entrantes y en los extremos de un borde sujeto es singular: crece al afinar la malla. Haz el estudio de refinamiento antes de fiarte de un pico.",
  "max abs ux": "desplazamiento en horizontal",
  "max abs uy": "desplazamiento en vertical",
  "max von mises unaveraged": "tensión máxima sin promediar",
  "compliance J": "energía de deformación",
  "Board in enclosure: two heat sources, vent position": "Placa en una caja con dos fuentes de calor",
  "Equipment bracket: material and thickness": "Soporte de un equipo",
  "Refinement study": "Comprobar la malla",
  "Compare variants": "Comparar variantes",
}));
const t = (message) => (spanish && translations.get(message)) || message;
function localize(root) {
  if (!spanish) return;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode: (node) => node.parentElement.closest('script, style, hoard-links') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
  });
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const message = node.data.trim();
    if (translations.has(message)) node.data = node.data.replace(message, t(message));
  }
  root.querySelectorAll('[aria-label], [placeholder]').forEach((element) => {
    for (const attr of ['aria-label', 'placeholder']) {
      if (element.hasAttribute(attr)) element.setAttribute(attr, t(element.getAttribute(attr)));
    }
  });
}
localize(document.body);

// Millimetres and megapascals: what a person reads on a drawing.
const SCALE = { m: [1000, 'mm'], Pa: [1e-6, 'MPa'] };
function fmt(v, unit = '') {
  if (typeof v === 'number' && SCALE[unit]) { v *= SCALE[unit][0]; unit = SCALE[unit][1]; }
  if (v === null || v === undefined) return '—';
  if (typeof v !== 'number') return esc(v);
  const a = Math.abs(v);
  let s = a !== 0 && (a < 1e-3 || a >= 1e6) ? v.toExponential(2) : (+v.toPrecision(4)).toLocaleString(spanish ? 'es-ES' : 'en-GB', { maximumFractionDigits: 6 });
  return s + (unit ? ' ' + unit : '');
}
const UNITS = { max_temperature: '°C', min_temperature: '°C', max_displacement: 'm', max_abs_ux: 'm', max_abs_uy: 'm',
  max_von_mises: 'Pa', max_von_mises_unaveraged: 'Pa', mass: 'kg', safety_factor: '', compliance_J: 'J' };
const unitOf = (q) => UNITS[q] ?? (q.includes('temperature') ? '°C' : q.includes('displacement') ? 'm' : q.includes('von_mises') ? 'Pa' : '');

function setStatus(t, cls = '') { $('#status').className = cls; $('#status').textContent = t; }
function busy(on) { document.querySelectorAll('button[data-work]').forEach((b) => (b.disabled = on)); }
function readJSON(id) {
  try { return JSON.parse($(id).value); } catch (e) { throw new Error(`${id.slice(1)} is not valid JSON: ${e.message}`); }
}
async function api(path, body) {
  const r = await fetch(path, body === undefined ? { signal: AbortSignal.timeout(8000) } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (body !== undefined) {
    const result = j.detail || j;
    lastOperation = { path, input: structuredClone(body), status: result.status, record_id: result.record_id,
      summary: result.summary, verdict: result.verdict, quantities: result.quantities,
      error: result.error, questions: result.questions };
  }
  if (!r.ok) { const d = j.detail || j; const err = new Error(d.error || (typeof d === 'string' ? d : JSON.stringify(d))); err.status = r.status; err.questions = d.questions || []; throw err; }
  return j;
}
const tabs = [...document.querySelectorAll('.h-tabs [data-pane]')];
function tab(name) {
  tabs.forEach((button) => {
    const selected = button.dataset.pane === name;
    button.classList.toggle('on', selected);
    button.setAttribute('aria-selected', String(selected));
    button.tabIndex = selected ? 0 : -1;
  });
  document.querySelectorAll('.pane').forEach((pane) => pane.classList.toggle('on', pane.id === 'pane-' + name));
  $('#shell').dataset.sin = ['refs', 'records'].includes(name) ? 'inspector' : '';
  if (name === 'result') requestAnimationFrame(draw);
}
function selectTab(name) {
  tab(name);
  if (name === 'records' && $('#record-open').hidden) loadRecords();
}
tabs.forEach((button, index) => {
  button.addEventListener('click', () => selectTab(button.dataset.pane));
  button.addEventListener('keydown', (event) => {
    const next = { ArrowLeft: (index + tabs.length - 1) % tabs.length, ArrowRight: (index + 1) % tabs.length,
      Home: 0, End: tabs.length - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectTab(tabs[next].dataset.pane);
    tabs[next].focus();
  });
});
function showQuestions(err) {
  const q = err.questions || [];
  $('#questions').innerHTML = `<div class="questions"><b>${t(q.length ? 'Missing information' : 'Problem not valid')}:</b> ${esc(err.message)}${q.length ? '<ul class="notes">' + q.map((x) => `<li>${esc(x)}</li>`).join('') + '</ul>' : ''}</div>`;
}
async function run(label, fn) {
  label = t(label); busy(true); setStatus(label + '…'); $('#questions').innerHTML = '';
  const t0 = performance.now();
  try { await fn(); const seconds = ((performance.now() - t0) / 1000).toFixed(1);
    setStatus(spanish ? `${label} completado en ${seconds.replace('.', ',')} s` : `${label}: done in ${seconds} s`); }
  catch (e) { setStatus(`${label}: ${e.message}`, 'bad'); if (e.questions) showQuestions(e); }
  finally {
    busy(false);
    document.querySelectorAll('.pane.on').forEach(prepareReadOnly);
  }
}

const familyHref = (kind, id) => '/?' + new URLSearchParams({ [kind]: id });
const recordHref = (id) => familyHref('record', id);
const copyAddresses = {};
let exampleRequest = 0;
async function loadExamples(linked) {
  const examples = await api('/api/examples');
  $('#example').replaceChildren(...examples.map((e) => new Option(t(e.title), e.id)));
  const selected = linked === null ? examples[0] : examples.find((row) => row.id === linked);
  $('#example').value = selected?.id || '';
  $('#examples').innerHTML = examples.map((e) => `<button type="button" class="h-fila" data-example="${esc(e.id)}"><span class="h-crece h-corta">${esc(t(e.title))}</span></button>`).join('');
  if (selected) await pickExample(selected.id, linked !== null);
  else if (linked !== null) showExampleError(true);
}
function showExampleError(missing) {
  const node = $('#example-message');
  node.textContent = t(missing ? 'This item is no longer available.' : 'Could not load this item.');
  const link = document.createElement('a');
  link.href = '/';
  link.textContent = t('Back to examples');
  node.append(' ', link);
  node.hidden = false;
  $('#example-actions').hidden = true;
  arrive($('#commission'));
}
async function pickExample(id, linked = false) {
  const request = ++exampleRequest;
  try {
    const ex = await api('/api/examples/' + encodeURIComponent(id));
    if (request !== exampleRequest) return;
    $('#variants').value = JSON.stringify(ex.variants || [], null, 2);
    $('#search').value = JSON.stringify(ex.search || {}, null, 2);
    $('#study-out').replaceChildren();
    load({ ...ex.problem, name: t(ex.problem.name) });
    $('#example-open').href = familyHref('example', id);
    copyAddresses.example = ex.uri;
    $('#example-actions').hidden = false;
    $('#example-message').hidden = true;
    if (linked) arrive($('#commission'), t(ex.title));
  } catch (error) {
    if (request === exampleRequest) showExampleError(error.status === 404);
  }
}
$('#example').addEventListener('change', (event) => pickExample(event.target.value));

// ---------------------------------------------------------------- the part, as a form over the same data
const AIR = [[8, 'Still air'], [15, 'Some draught'], [40, 'Fan']];
const QUANTITY = { max_temperature: 'Maximum temperature', max_displacement: 'Maximum displacement', max_von_mises: 'Peak stress', safety_factor: 'Safety', mass: 'Mass' };
const OBJECTIVES = { thermal: [['max_temperature', 'min', 'Lowest temperature']], elastic: [['mass', 'min', 'Lowest mass'], ['max_displacement', 'min', 'Lowest displacement'], ['safety_factor', 'max', 'Highest safety']] };
function quantityName(q) {
  const [name, where] = q.split(':');
  if (name === 'region_avg_temperature') return spanish ? `Media en ${where}` : `Mean in ${where}`;
  if (name.startsWith('probe')) return `${where} ${t((q.split(':')[2] || name.slice(6)).replace('_', ' '))}`;
  return QUANTITY[name] ? t(QUANTITY[name]) : t(name.replaceAll('_', ' '));
}
let problem = null, materials = [], liveTimer = 0, liveTurn = 0, drawn = null, picked = null;
const mm = (v) => (typeof v === 'number' ? +(v * 1000).toFixed(6) : '');
const field = (label, path, value, unit = '', extra = '') => `<label class="h-dato"><span>${t(label)}</span><span class="with-unit"><input type="number" step="any" data-path="${path}" value="${value ?? ''}" ${extra}><small>${unit}</small></span></label>`;
const choice = (label, path, value, rows) => `<label class="h-dato"><span>${t(label)}</span><select data-path="${path}">${rows.map(([key, text]) => `<option value="${esc(key)}"${String(key) === String(value) ? ' selected' : ''}>${esc(t(text))}</option>`).join('')}</select></label>`;
const materialRows = () => [...materials.map((m) => [m.id, m.label]), ...Object.entries(problem.materials || {}).filter(([key]) => !materials.some((m) => m.id === key)).map(([key, m]) => [key, m.label || key])];
const EDGES = [['left', 'left'], ['right', 'right'], ['top', 'top'], ['bottom', 'bottom']];
const EDGE_KIND = { fixed: 'Support', force: 'Weight', pressure: 'Load', temperature: 'Fixed temperature', convection: 'Air along the edge', flux: 'Heat', insulated: 'Edge', free: 'Edge' };
const regionKind = (r) => (r.void ? 'Hole' : r.power !== undefined || r.q !== undefined ? 'Heat source' : r.face_convection ? 'Ventilated area' : 'Other material');
const airRows = (h) => [...(h === undefined ? [['', '—']] : []), ...AIR, ...(h !== undefined && !AIR.some(([value]) => value === h) ? [[h, `${h} W/m²K`]] : [])];
function row(path, title, about, body) {
  return `<details class="item" data-row="${path}"${picked === path ? ' open' : ''}><summary><span>${esc(title)}</span><small>${esc(about)}</small></summary><div class="fields">${body}<button type="button" class="h-btn h-btn-0 h-btn-x h-btn-s" data-remove="${path}">${t('Remove')}</button></div></details>`;
}
function regionRow(r, i) {
  const kind = regionKind(r), base = `regions.${i}`;
  const about = r.power !== undefined ? fmt(r.power, 'W') : `${fmt(r.x1 - r.x0, 'm')} × ${fmt(r.y1 - r.y0, 'm')}`;
  return row(`regions/${i}`, r.id || `${t(kind)} ${i + 1}`, `${t(kind).toLowerCase()}, ${about}`, `
    ${r.power !== undefined ? field('Power', base + '.power', r.power, 'W') : ''}${r.face_convection ? choice('Cooling by air', base + '.face_convection.h', r.face_convection.h, airRows(r.face_convection.h)) : ''}
    ${kind === 'Other material' ? choice('Material', base + '.material', r.material, materialRows()) : ''}
    <div class="corners">${[['x0', 'x'], ['x1', 'x'], ['y0', 'y'], ['y1', 'y']].map(([key, axis]) => `<label><small>${axis} ${t(key.endsWith('0') ? 'From' : 'To').toLowerCase()}</small><input type="number" step="any" data-mm data-path="${base}.${key}" value="${mm(r[key])}"></label>`).join('')}</div>`);
}
function edgeRow(b, i) {
  const base = `boundary.${i}`, along = ['left', 'right'].includes(b.edge) ? problem.domain?.height : problem.domain?.width;
  const value = b.type === 'force' ? fmt(Math.hypot(b.fx || 0, b.fy || 0), 'N') : b.type === 'temperature' ? fmt(b.value, '°C') : '';
  return row(`boundary/${i}`, b.label || t(EDGE_KIND[b.type]), [`${t('Edge').toLowerCase()} ${t(b.edge)}`, value].filter(Boolean).join(', '), `
    ${choice('Edge', base + '.edge', b.edge, EDGES)}
    ${b.type === 'force' ? `<label class="h-dato"><span>${t('Weight')}</span><span class="with-unit"><input type="number" step="any" data-kg data-path="${base}.fy" value="${+(-(b.fy || 0) / 9.81).toFixed(3)}"><small>kg</small></span></label>${field('Sideways', base + '.fx', b.fx ?? 0, 'N')}` : ''}
    ${b.type === 'temperature' ? field('Temperature', base + '.value', b.value, '°C') : ''}${b.type === 'pressure' ? field('Load', base + '.p', b.p, 'Pa') : ''}${b.type === 'flux' ? field('Heat', base + '.q', b.q, 'W/m²') : ''}
    ${b.type === 'convection' ? choice('Cooling by air', base + '.h', b.h, airRows(b.h)) + field('Air', base + '.t_inf', b.t_inf, '°C') : ''}
    <div class="corners two">${['from', 'to'].map((key) => `<label><small>${t(key === 'from' ? 'From' : 'To')}</small><input type="number" step="any" data-mm data-path="${base}.${key}" placeholder="${key === 'from' ? 0 : mm(along)}" value="${b[key] === undefined ? '' : mm(b[key])}"></label>`).join('')}</div>`);
}
function limitRow(q, i) {
  const bound = q.max !== undefined ? 'max' : 'min', unit = unitOf(q.quantity), scaled = SCALE[unit], name = quantityName(q.quantity);
  return `<div class="limit"><span title="${esc(name)}">${esc(name)}</span><small>${bound === 'max' ? '≤' : '≥'}</small><input type="number" step="any" data-scale="${scaled?.[0] || 1}" data-path="requirements.${i}.${bound}" aria-label="${esc(name)}, ${t(bound === 'max' ? 'at most' : 'at least')}" value="${+(q[bound] * (scaled?.[0] || 1)).toPrecision(6)}"><small>${scaled?.[1] || unit}</small><button type="button" class="h-btn h-btn-0 h-btn-i" data-remove="requirements/${i}" aria-label="${t('Remove')}: ${esc(name)}">×</button></div>`;
}
function drawForm() {
  const p = problem, thermal = p.physics === 'thermal', at = $('#part'), focus = document.activeElement?.dataset?.path;
  const missing = Object.keys(QUANTITY).filter((q) => (thermal ? ['max_temperature'] : ['max_displacement', 'safety_factor', 'mass', 'max_von_mises']).includes(q) && !(p.requirements || []).some((r) => r.quantity === q));
  const add = (list, name, rows) => (rows.length ? `<select class="add" data-add="${list}" aria-label="${t('Add')}: ${t(name)}"><option value="">${t('Add')}</option>${rows.map(([key, text]) => `<option value="${key}">${esc(t(text))}</option>`).join('')}</select>` : '');
  at.innerHTML = `<div class="h-seg" role="group" id="physics">${[['thermal', 'Heat'], ['elastic', 'Force']].map(([key, text]) => `<button type="button" data-physics="${key}" aria-pressed="${p.physics === key}">${t(text)}</button>`).join('')}</div>
    <section>${choice('Material', 'material', p.material, materialRows())}
    ${[['Width', 'domain.width', p.domain?.width], ['Height', 'domain.height', p.domain?.height], ['Thickness', 'thickness', p.thickness]].map(([label, path, value]) => field(label, path, mm(value), 'mm', 'data-mm')).join('')}
    ${thermal ? choice('Cooling by air', 'face_convection.h', p.face_convection?.h, airRows(p.face_convection?.h)) + field('Air around', 'face_convection.t_inf', p.face_convection?.t_inf, '°C')
      : `<label class="h-dato"><span>${t('Own weight')}</span><span><input type="checkbox" data-gravity ${p.gravity ? 'checked' : ''}></span></label>`}</section>
    <section><header><h2>${t('Areas')}</h2>${add('regions', 'Areas', [...(thermal ? [['power', 'Heat source'], ['air', 'Ventilated area']] : []), ['void', 'Hole'], ['material', 'Other material']])}</header>${(p.regions || []).map(regionRow).join('')}</section>
    <section><header><h2>${t('Edges')}</h2>${add('boundary', 'Edges', thermal ? [['temperature', 'Fixed temperature'], ['convection', 'Air along the edge']] : [['fixed', 'Support'], ['force', 'Weight']])}</header>${(p.boundary || []).map(edgeRow).join('')}</section>
    <section><header><h2>${t('Limits')}</h2>${add('requirements', 'Limits', missing.map((q) => [q, QUANTITY[q]]))}</header>${(p.requirements || []).map(limitRow).join('')}</section>`;
  $('#part-name').value = p.name || '';
  if (focus) at.querySelector(`[data-path="${CSS.escape(focus)}"]`)?.focus();
}
function put(path, value) {
  const keys = path.split('.'), last = keys.pop();
  const node = keys.reduce((at, key) => (at[key] ??= {}), problem);
  if (value === undefined) delete node[last]; else node[last] = value;
}
const write = () => { $('#problem').value = JSON.stringify(problem, null, 2); };
function changed(redraw = false) {
  write(); current = null;
  if (redraw) drawForm();
  draw(); live();
}
// Every change is solved at once, without saving it; «Solve» is what keeps a study.
function live() {
  clearTimeout(liveTimer);
  const turn = ++liveTurn;
  liveTimer = setTimeout(async () => {
    setStatus(t('Solving…'));
    try {
      const res = await api('/api/solve', { problem, save: false, refine: 0.75 });
      if (turn !== liveTurn) return;
      $('#questions').innerHTML = ''; setStatus(''); showResult(res); localize($('#pane-result'));
    } catch (error) {
      if (turn !== liveTurn) return;
      setStatus(''); $('#result').hidden = true; $('#verdict').innerHTML = ''; $('#saved-as').innerHTML = ''; showQuestions(error); draw();
    }
  }, 350);
}
function load(next) { problem = structuredClone(next); picked = null; write(); drawForm(); fillTries(); current = null; draw(); live(); }
function pickRow(path) {
  picked = path; draw();
  for (const item of document.querySelectorAll('#part .item')) item.open = item.dataset.row === path;
  if (path) $(`#part .item[data-row="${path}"]`)?.scrollIntoView({ block: 'nearest' });
}
$('#part').addEventListener('input', (event) => {
  const input = event.target, path = input.dataset.path;
  if (input.matches('[data-gravity]')) { problem.gravity = input.checked ? 9.81 : 0; return changed(); }
  if (!path) return;
  if (input.localName === 'select') {
    put(path, path.endsWith('.h') ? +input.value : input.value);
    if (path === 'face_convection.h') { problem.face_convection.sides ??= 2; problem.face_convection.t_inf ??= 25; }
    return changed(true);
  }
  const value = input.value === '' ? undefined : +input.value;
  put(path, value === undefined ? undefined : 'mm' in input.dataset ? +(value / 1000).toFixed(9) : 'kg' in input.dataset ? -value * 9.81 : input.dataset.scale ? value / +input.dataset.scale : value);
  changed();
});
$('#part').addEventListener('toggle', (event) => {
  const item = event.target;
  if (!item.matches?.('.item')) return;
  if (item.open && picked !== item.dataset.row) {
    picked = item.dataset.row;
    for (const other of document.querySelectorAll('#part .item[open]')) if (other !== item) other.open = false;
  } else if (!item.open && picked === item.dataset.row) picked = null;
  draw();
}, true);
const kept = {};
const START = {
  thermal: (p) => ({ boundary: [], requirements: [{ quantity: 'max_temperature', max: 80 }], face_convection: p.face_convection || { h: 8, t_inf: 25, sides: 2 } }),
  elastic: () => ({ boundary: [{ edge: 'left', type: 'fixed', label: t('Support') }, { edge: 'right', type: 'force', fy: -98.1, label: t('Weight') }], requirements: [{ quantity: 'safety_factor', min: 2 }] }),
};
$('#part').addEventListener('click', (event) => {
  const kind = event.target.closest('[data-physics]')?.dataset.physics, gone = event.target.closest('[data-remove]')?.dataset.remove;
  if (kind && kind !== problem.physics) {
    // Each question keeps its own edges and limits while the page is open.
    kept[problem.physics] = { boundary: problem.boundary, requirements: problem.requirements };
    Object.assign(problem, { physics: kind, ...(kept[kind] || START[kind](problem)) }); picked = null; fillTries(); changed(true);
  }
  if (gone) { const [list, index] = gone.split('/'); problem[list].splice(+index, 1); picked = null; fillTries(); changed(true); }
});
$('#part').addEventListener('change', (event) => {
  const list = event.target.dataset.add, kind = event.target.value;
  if (event.target.localName === 'input' && event.target.dataset.path) { fillTries(); return setTimeout(drawForm); }
  if (!list || !kind) return;
  const { width: W, height: H } = problem.domain, rows = (problem[list] ??= []);
  const free = (word) => { let n = 1; while (rows.some((r) => r.id === `${word}${n}`)) n++; return `${word}${n}`; };
  const area = { x0: +(W * .35).toFixed(6), y0: +(H * .35).toFixed(6), x1: +(W * .65).toFixed(6), y1: +(H * .65).toFixed(6) };
  if (list === 'regions') rows.push({ id: free({ power: spanish ? 'fuente' : 'source', air: spanish ? 'aire' : 'air', void: spanish ? 'hueco' : 'hole', material: 'material' }[kind]), ...area,
    ...(kind === 'power' ? { power: 1 } : kind === 'air' ? { face_convection: { h: 40, t_inf: problem.face_convection?.t_inf ?? 25, sides: 2 } } : kind === 'void' ? { void: true } : { material: problem.material }) });
  if (list === 'boundary') rows.push({ edge: 'left', type: kind, ...(kind === 'temperature' ? { value: 25 } : kind === 'convection' ? { h: 8, t_inf: 25 } : kind === 'force' ? { fy: -98.1 } : {}) });
  if (list === 'requirements') rows.push({ quantity: kind, ...{ max_temperature: { max: 80 }, max_displacement: { max: 0.001 }, safety_factor: { min: 2 }, mass: { max: 0.5 }, max_von_mises: { max: 5e7 } }[kind] });
  if (list !== 'requirements') picked = `${list}/${rows.length - 1}`;
  fillTries(); changed(true);
});
$('#part-name').addEventListener('input', (event) => { problem.name = event.target.value; write(); });
$('#problem').addEventListener('change', () => run('Check', async () => { load(readJSON('#problem')); }));
const BLANK = (physics) => ({ name: '', physics, domain: { width: 0.1, height: 0.06 }, thickness: 0.004, material: 'petg', ...START[physics]({}),
  regions: physics === 'thermal' ? [{ id: spanish ? 'fuente1' : 'source1', x0: 0.035, y0: 0.02, x1: 0.065, y1: 0.04, power: 2 }] : [] });
$('#new-problem').addEventListener('click', (event) => {
  const blank = event.target.closest('[data-blank]')?.dataset.blank, example = event.target.closest('[data-example]')?.dataset.example;
  if (blank) { $('#variants').value = '[]'; $('#search').value = ''; $('#study-out').replaceChildren(); load(BLANK(blank)); }
  if (example) { $('#example').value = example; pickExample(example); }
  if (!blank && !example) return;
  $('#new-problem').open = false; tab('result');
  if (matchMedia('(max-width: 760px)').matches) panel(null);
  if (blank) $('#part-name').focus();
});

// ---------------------------------------------------------------- what can change, for variants and searches
function paths() {
  if (!problem) return [];
  const rows = [['thickness', t('Thickness'), 1000, 'mm'], ['domain.width', t('Width'), 1000, 'mm'], ['domain.height', t('Height'), 1000, 'mm'], ['material', t('Material'), 0, '']];
  for (const r of problem.regions || []) {
    if (!r.id) continue;
    if (r.power !== undefined) rows.push([`regions.${r.id}.power`, `${r.id}, ${t('Power').toLowerCase()}`, 1, 'W']);
    for (const key of ['x0', 'x1', 'y0', 'y1']) rows.push([`regions.${r.id}.${key}`, `${r.id}, ${key[0]} ${t(key[1] === '0' ? 'From' : 'To').toLowerCase()}`, 1000, 'mm']);
  }
  for (const b of problem.boundary || []) if (b.label) for (const key of ['fy', 'fx', 'value']) if (b[key] !== undefined) rows.push([`boundary.${b.label}.${key}`, `${b.label}, ${key === 'value' ? t('Temperature').toLowerCase() : key}`, 1, key === 'value' ? '°C' : 'N']);
  if (problem.face_convection) rows.push(['face_convection.t_inf', t('Air around'), 1, '°C']);
  return rows;
}
const materialName = (id) => t(materials.find((m) => m.id === id)?.label || String(id));
function changesText(changes) {
  const known = paths();
  return Object.entries(changes).map(([path, value]) => {
    const found = known.find(([key]) => key === path);
    return `${esc(found ? found[1] : path)} ${typeof value === 'number' ? fmt(found?.[2] ? +(value * found[2]).toFixed(6) : value, found?.[3] || '') : esc(materialName(value))}`;
  }).join(', ');
}
const searchData = () => { try { return JSON.parse($('#search').value) || {}; } catch { return {}; } };
function fillTries() {
  const rows = paths(), options = (list) => list.map(([path, label]) => `<option value="${esc(path)}">${esc(label)}</option>`).join(''), numbers = rows.filter(([, , scale]) => scale);
  $('#try-path').innerHTML = options(rows); $('#find-a').innerHTML = options(numbers); $('#find-b').innerHTML = '<option value="">—</option>' + options(numbers);
  $('#find-goal').innerHTML = (OBJECTIVES[problem.physics] || []).map(([q, sense, label]) => `<option value="${q}:${sense}">${t(label)}</option>`).join('');
  tryValues();
  const saved = searchData();
  for (const id of ['a-min', 'a-max', 'b-min', 'b-max']) $(`#find-${id}`).value = '';
  (saved.parameters || []).slice(0, 2).forEach((p, i) => {
    const place = 'ab'[i], scale = numbers.find(([path]) => path === p.path)?.[2], list = p.values || [p.min, p.max];
    if (!scale) return;
    $(`#find-${place}`).value = p.path; $(`#find-${place}-min`).value = +(Math.min(...list) * scale).toFixed(4); $(`#find-${place}-max`).value = +(Math.max(...list) * scale).toFixed(4);
  });
  if (!saved.parameters?.length && problem.thickness) { $('#find-a-min').value = +(problem.thickness * 500).toPrecision(3); $('#find-a-max').value = +(problem.thickness * 2000).toPrecision(3); }
  if (saved.objective?.quantity) $('#find-goal').value = `${saved.objective.quantity}:${saved.objective.sense || 'min'}`;
}
function tryValues() {
  const [path, , scale, unit] = paths().find(([key]) => key === $('#try-path').value) || [];
  if (!path) return;
  $('#try-unit').textContent = unit;
  const now = scale ? path.split('.').reduce((at, key) => (Array.isArray(at) ? at.find((r) => (r.id || r.label) === key) : at?.[key]), problem) * scale : NaN;
  $('#try-values').value = scale ? (Number.isFinite(now) ? [0.5, 0.75, 1, 1.5, 2].map((k) => String(+(now * k).toPrecision(3)).replace('.', spanish ? ',' : '.')).join('  ') : '') : 'petg  abs  aluminium_6061_t6';
}
$('#try-path').addEventListener('change', tryValues);
$('#btn-try').addEventListener('click', () => {
  const [path, label, scale, unit] = paths().find(([key]) => key === $('#try-path').value) || [];
  const parts = $('#try-values').value.split(scale ? /[\s;]+/ : /[\s,;]+/).filter(Boolean).map((v) => (scale ? +v.replace(',', '.') : v));
  if (parts.length < 2 || parts.some((v) => Number.isNaN(v))) return setStatus(t('Write at least two values'), 'bad');
  $('#variants').value = JSON.stringify(parts.map((v) => ({ name: scale ? `${label} ${fmt(v, unit)}` : materialName(v), changes: { [path]: scale ? v / scale : v } })), null, 2);
  $('#btn-compare').click();
});
let dataSearch = false;
function searchSetup() {
  if (dataSearch) { dataSearch = false; return readJSON('#search'); }
  const rows = paths(), parameters = [], saved = searchData();
  for (const place of 'ab') {
    const found = rows.find(([path]) => path === $(`#find-${place}`).value), min = $(`#find-${place}-min`).value, max = $(`#find-${place}-max`).value;
    if (found && min !== '' && max !== '') parameters.push({ path: found[0], min: +min / found[2], max: +max / found[2], steps: place === 'a' ? 7 : 5 });
  }
  if (!parameters.length) throw new Error(t('Choose what can change'));
  const [quantity, sense] = $('#find-goal').value.split(':');
  const setup = { ...(saved.holdout?.length ? { holdout: saved.holdout } : {}), parameters, objective: { quantity, sense } };
  $('#search').value = JSON.stringify(setup, null, 2);
  return setup;
}
$('#btn-search-data').addEventListener('click', () => { dataSearch = true; $('#btn-search').click(); });

// ----------------------------------------------------------------- drawing
const STOPS = [[0, 0, 4], [59, 15, 112], [140, 41, 129], [222, 73, 104], [254, 159, 109], [252, 253, 191]];
function rgbOf(t) {
  t = Math.min(1, Math.max(0, t)) * (STOPS.length - 1);
  const i = Math.min(STOPS.length - 2, Math.floor(t)), f = t - i, a = STOPS[i], b = STOPS[i + 1];
  return a.map((v, k) => Math.round(v + (b[k] - v) * f));
}
const tone = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
// The part as it is described: outline, holes, sources, supports and loads. Over the map when there is one.
function draw() {
  const cv = $('#cv'), F = current?.field, size = problem?.domain;
  const P = F || (size?.width > 0 && size?.height > 0 ? { width: +size.width, height: +size.height, regions: problem.regions } : null);
  if (!P || !cv.clientWidth) return;
  const dpr = window.devicePixelRatio || 1, Wpx = cv.clientWidth, pad = 34, room = Math.max(220, $('#stage').clientHeight - 270);
  const s = Math.min((Wpx - 2 * pad) / P.width, (Math.min(560, room) - 2 * pad) / P.height), Hpx = P.height * s + 2 * pad;
  cv.width = Wpx * dpr; cv.height = Hpx * dpr; cv.style.height = Hpx + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, Wpx, Hpx);
  const ox = (Wpx - P.width * s) / 2, oy = Hpx - pad, ink = tone('--hoard-tinta'), soft = tone('--hoard-tinta-3'), accent = tone('--hoard-acento');
  drawn = { ox, oy, s };
  if (F) paintField(g, F, { ox, oy, s, dpr, soft });
  else {
    g.fillStyle = tone('--hoard-tecla'); g.fillRect(ox, oy - P.height * s, P.width * s, P.height * s);
    for (const r of P.regions || []) if (r.void) g.clearRect(ox + r.x0 * s, oy - r.y1 * s, (r.x1 - r.x0) * s, (r.y1 - r.y0) * s);
  }
  $('.legend').hidden = !F;
  g.lineWidth = 1; g.font = '12px ' + getComputedStyle(document.body).fontFamily; g.strokeStyle = soft;
  if (!F) g.strokeRect(ox, oy - P.height * s, P.width * s, P.height * s);
  (P.regions || []).forEach((r, index) => {
    const x = ox + r.x0 * s, y = oy - r.y1 * s, w = (r.x1 - r.x0) * s, h = (r.y1 - r.y0) * s, lit = picked === 'regions/' + index;
    if (r.void && !lit) return;
    g.setLineDash(lit ? [] : [3, 3]); g.lineWidth = lit ? 2 : 1; g.strokeStyle = lit ? accent : F ? 'rgba(255,255,255,.7)' : soft; g.strokeRect(x, y, w, h); g.setLineDash([]);
    if (w < 26 || r.void) return;
    const text = String(r.id), wide = g.measureText(text).width;
    if (F) { g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect(x + 1, y + 1, Math.min(w - 2, wide + 8), 17); }
    g.fillStyle = F ? '#fff' : ink; g.fillText(text, x + 5, y + 14, w - 8);
  });
  (problem?.boundary || []).forEach((b, index) => mark(g, b, { ox, oy, s, W: P.width, H: P.height, colour: picked === 'boundary/' + index ? accent : ink }));
  for (const p of problem?.probes || []) { g.beginPath(); g.arc(ox + p.x * s, oy - p.y * s, 3.5, 0, 7); g.fillStyle = ink; g.fill(); g.strokeStyle = tone('--hoard-base'); g.lineWidth = 1; g.stroke(); }
}
function paintField(g, F, { ox, oy, s, dpr, soft }) {
  const key = $('#field-sel').value in F.values ? $('#field-sel').value : Object.keys(F.values)[0], vals = F.values[key], cv = g.canvas;
  let k = 0, lo = Infinity, hi = -Infinity;
  if ($('#deform').checked && F.ux) {
    const umax = Math.max(...F.ux.map(Math.abs), ...F.uy.map(Math.abs));
    k = umax > 0 ? 0.08 * Math.max(F.width, F.height) / umax : 0;
  }
  const X = (i) => ox + (F.x[i] + k * (F.ux ? F.ux[i] : 0)) * s, Y = (i) => oy - (F.y[i] + k * (F.uy ? F.uy[i] : 0)) * s;
  for (const v of vals) { if (v < lo) lo = v; if (v > hi) hi = v; }
  const span = hi - lo || 1;
  // Smooth shading: rasterise every sub-triangle and interpolate the nodal values.
  const img = g.getImageData(0, 0, cv.width, cv.height), D = img.data, Wd = cv.width, Hd = cv.height;
  const LUT = Array.from({ length: 256 }, (_, i) => rgbOf(i / 255));
  for (const [a, b, c] of F.triangles) {
    const ax = X(a) * dpr, ay = Y(a) * dpr, bx = X(b) * dpr, by = Y(b) * dpr, cx = X(c) * dpr, cy = Y(c) * dpr;
    const det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
    if (Math.abs(det) < 1e-9) continue;
    const va = (vals[a] - lo) / span, vb = (vals[b] - lo) / span, vc = (vals[c] - lo) / span;
    const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))), x1 = Math.min(Wd - 1, Math.ceil(Math.max(ax, bx, cx)));
    const y0 = Math.max(0, Math.floor(Math.min(ay, by, cy))), y1 = Math.min(Hd - 1, Math.ceil(Math.max(ay, by, cy)));
    for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) {
      const qx = px + 0.5, qy = py + 0.5;
      const l2 = ((qx - ax) * (cy - ay) - (cx - ax) * (qy - ay)) / det, l3 = ((bx - ax) * (qy - ay) - (qx - ax) * (by - ay)) / det, l1 = 1 - l2 - l3;
      if (l1 < -1e-6 || l2 < -1e-6 || l3 < -1e-6) continue;
      const col = LUT[Math.max(0, Math.min(255, Math.round((l1 * va + l2 * vb + l3 * vc) * 255)))], o = (py * Wd + px) * 4;
      D[o] = col[0]; D[o + 1] = col[1]; D[o + 2] = col[2]; D[o + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  if (k) { g.strokeStyle = soft; g.setLineDash([4, 4]); g.strokeRect(ox, oy - F.height * s, F.width * s, F.height * s); g.setLineDash([]); }
  const u = unitOf(key === 'temperature' ? 'max_temperature' : key === 'displacement' ? 'max_displacement' : 'max_von_mises');
  $('#lg-min').textContent = fmt(lo, u); $('#lg-max').textContent = fmt(hi, u);
}
// Supports as hatching, loads as an arrow, temperature and air as a line beside the edge.
function mark(g, b, { ox, oy, s, W, H, colour }) {
  const along = ['left', 'right'].includes(b.edge), from = (+b.from || 0) * s, to = (b.to ?? (along ? H : W)) * s;
  const at = (d, out) => (b.edge === 'left' ? [ox - out, oy - d] : b.edge === 'right' ? [ox + W * s + out, oy - d] : b.edge === 'bottom' ? [ox + d, oy + out] : [ox + d, oy - H * s - out]);
  g.strokeStyle = g.fillStyle = colour; g.lineWidth = 2; g.beginPath(); g.moveTo(...at(from, 2)); g.lineTo(...at(to, 2)); g.stroke(); g.lineWidth = 1;
  if (b.type === 'fixed') { g.beginPath(); for (let d = from; d <= to; d += 7) { g.moveTo(...at(d, 2)); g.lineTo(...at(d + 5, 9)); } g.stroke(); }
  if (b.type !== 'force') return;
  const size = Math.hypot(b.fx || 0, b.fy || 0);
  if (!size) return;
  const [x, y] = at((from + to) / 2, 10), dx = (b.fx || 0) / size, dy = -(b.fy || 0) / size;
  g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx * 20, y + dy * 20); g.stroke();
  g.beginPath(); g.moveTo(x + dx * 28, y + dy * 28); g.lineTo(x + dx * 18 - dy * 5, y + dy * 18 + dx * 5); g.lineTo(x + dx * 18 + dy * 5, y + dy * 18 - dx * 5); g.fill();
}
$('#cv').addEventListener('click', (event) => {
  if (!drawn || !problem) return;
  const box = $('#cv').getBoundingClientRect(), x = (event.clientX - box.x - drawn.ox) / drawn.s, y = (drawn.oy - (event.clientY - box.y)) / drawn.s;
  const index = (problem.regions || []).findLastIndex((r) => x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1);
  pickRow(index < 0 ? null : 'regions/' + index);
});
$('#field-sel').addEventListener('change', draw);
$('#deform').addEventListener('change', draw);
window.addEventListener('resize', draw);

function showResult(res) {
  const replay = $('#replay-result');
  replay.hidden = !res.replayed;
  if (res.replayed) {
    const message = res.field ? 'Field recomputed from the saved input.' : 'The recomputed result has no field map.';
    replay.innerHTML = `${t(message)} <a href="${recordHref(res.record_id)}">${t('Back to saved solve')}</a>`;
  }
  current = res; $('#result').hidden = false;
  const keys = Object.keys(res.field?.values || {}), before = $('#field-sel').value;
  $('#field-sel').innerHTML = keys.map((k) => `<option value="${esc(k)}">${esc(t(k.replace('_', ' ')))}</option>`).join('');
  if (keys.includes(before)) $('#field-sel').value = before;
  $('#field-sel').hidden = keys.length < 2;
  $('#deform').parentElement.hidden = res.physics !== 'elastic';
  const S = res.summary, rows = [], add = (label, v, u, cls = '') => rows.push(`<dt>${esc(t(label))}</dt><dd class="${cls}">${fmt(v, u)}</dd>`);
  const closes = (label, residual) => rows.push(`<dt>${t(label)}</dt><dd class="${residual < 1e-6 ? '' : 'bad'}" title="${residual}">${t(residual < 1e-6 ? 'closes' : 'does not close')}</dd>`);
  const said = res.verdict === 'pass' ? 'Meets every limit' : res.verdict === 'fail' ? 'Does not meet the limits' : 'No limits set';
  $('#verdict').innerHTML = `<b>${res.physics === 'thermal' ? fmt(S.max_temperature, '°C') : fmt(S.max_displacement, 'm')}</b><span class="${res.verdict === 'pass' ? 'ok' : res.verdict === 'fail' ? 'bad' : 'muted'}">${esc(t(said))}</span>`;
  if (res.physics === 'thermal') {
    add('max temperature', S.max_temperature, '°C'); add('min temperature', S.min_temperature, '°C');
    for (const [r, v] of Object.entries(S.region_avg_temperature || {})) add(spanish ? `media en ${r}` : `mean in ${r}`, v, '°C');
    add('heat in (sources + flux)', S.heat_balance.sources_W + S.heat_balance.flux_in_W, 'W'); closes('Heat balance', S.heat_balance.relative_residual);
  } else {
    add('max displacement', S.max_displacement, 'm'); add('max von Mises (averaged)', S.max_von_mises, 'Pa');
    add('safety factor vs yield', S.safety_factor, '', S.safety_factor >= 1 ? '' : 'bad'); add('mass', S.mass, 'kg');
    add('applied force Fy', S.equilibrium.applied_fy, 'N'); add('reaction Fy', S.equilibrium.reaction_fy, 'N'); closes('Force balance', S.equilibrium.relative_residual);
  }
  rows.push(`<dt>${t('mesh')}</dt><dd>${res.mesh.elements.toLocaleString(language)} T6, ${res.mesh.unknowns.toLocaleString(language)} ${t('unknowns')}</dd>`);
  $('#stats').innerHTML = rows.join('');
  $('#reqs').innerHTML = res.requirements.length ? reqTable(res.requirements) : `<p class="muted">${t('No requirements stated.')}</p>`;
  $('#probes').innerHTML = res.probes.length ? `<h2>${t('Probes')}</h2><table class="h-tabla"><tr><th>${t('probe')}</th><th>x, y</th><th>${t('values')}</th></tr>${res.probes.map((p) => `<tr><td>${esc(p.id)}</td><td>${fmt(p.x, 'm')}, ${fmt(p.y, 'm')}</td><td>${p.error ? esc(p.error) : Object.entries(p).filter(([k]) => !['id', 'x', 'y'].includes(k)).map(([k, v]) => `${esc(t(k.replace('_', ' ')))} ${fmt(v, PROBE[k] || '')}`).join(', ')}</td></tr>`).join('')}</table>` : '';
  $('#assumptions').innerHTML = res.assumptions.map((a) => `<li>${readOnlyText(assumption(a))}</li>`).join('');
  $('#saved-as').innerHTML = res.record_id ? `<a href="${recordHref(res.record_id)}">${t('Saved as record')}</a>` : `<span class="muted">${t('Not saved')}</span>`;
  requestAnimationFrame(draw);
}
const PROBE = { temperature: '°C', displacement: 'm', ux: 'm', uy: 'm', von_mises: 'Pa', sxx: 'Pa', syy: 'Pa', sxy: 'Pa' };
function assumption(text) {
  if (!spanish) return text;
  let found = text.match(/^Two-dimensional model of the (\S+) m x (\S+) m profile with uniform thickness (\S+) m\.$/);
  if (found) return `Modelo plano de ${fmt(+found[1], 'm')} por ${fmt(+found[2], 'm')} con un grosor uniforme de ${fmt(+found[3], 'm')}.`;
  found = text.match(/^Material (\S+) \((.*)\): (.*) — nominal values/);
  return found ? `${t(found[2])}: ${found[3]}. Son valores nominales: confírmalos con la hoja del proveedor.` : t(text);
}
const reqTable = (reqs) => `<table class="h-tabla"><tr><th>quantity</th><th>limit</th><th>value</th><th></th></tr>${reqs.map((r) => `<tr><td>${esc(quantityName(r.quantity))}</td><td>${r.max !== undefined ? '≤ ' + fmt(r.max, unitOf(r.quantity)) : ''}${r.min !== undefined ? '≥ ' + fmt(r.min, unitOf(r.quantity)) : ''}</td><td>${fmt(r.value, unitOf(r.quantity))}</td><td class="${r.ok ? 'ok' : 'bad'}">${r.ok ? 'meets' : 'fails'}</td></tr>`).join('')}</table>`;

$('#btn-check').addEventListener('click', async () => { let valid = false; await run('Check', async () => {
  const r = await api('/api/check', { problem: readJSON('#problem') });
  if (r.status !== 'valid') { const e = new Error(r.error); e.questions = r.questions; throw e; }
  valid = true;
}); if (valid) setStatus(t('Problem is complete and valid.'), 'ok'); });
$('#btn-solve').addEventListener('click', () => run('Solve', async () => { clearTimeout(liveTimer); liveTurn++; showResult(await api('/api/solve', { problem: readJSON('#problem') })); tab('result'); loadRecords(); }));
$('#btn-refine').addEventListener('click', () => run('Refinement study', async () => {
  const r = await api('/api/refinement', { problem: readJSON('#problem'), levels: [1, 2, 4] });
  const qs = Object.entries(r.quantities);
  $('#study-out').innerHTML = `<h2>Mesh refinement</h2><table class="h-tabla"><tr><th>level</th><th>element size</th><th>unknowns</th>${qs.map(([q]) => `<th>${esc(quantityName(q))}</th>`).join('')}</tr>
    ${r.levels.map((l) => `<tr><td>×${l.refine}</td><td>${fmt(l.size, 'm')}</td><td>${l.unknowns}</td>${qs.map(([q]) => `<td>${fmt(l.values[q], unitOf(q))}</td>`).join('')}</tr>`).join('')}</table>
    <table class="h-tabla"><tr><th>quantity</th><th>status</th><th>observed order</th><th>extrapolated</th><th>estimated error</th></tr>
    ${qs.map(([q, v]) => `<tr><td>${esc(quantityName(q))}</td><td class="${(v.status || '').startsWith('not') ? 'bad' : 'ok'}">${esc(t(v.status || '—'))}</td><td>${fmt(v.observed_order)}</td><td>${fmt(v.extrapolated, unitOf(q))}</td><td>${fmt(v.estimated_error_last)}</td></tr>`).join('')}</table>
    <p class="muted">${t('A peak that keeps growing is a singular point (a sharp corner, the end of a clamped edge), not a prediction of failure.')}</p><p><a href="${recordHref(r.record_id)}">${t('Saved as record')}</a></p>`;
  tab('study'); loadRecords();
}));
$('#btn-compare').addEventListener('click', () => run('Comparison', async () => {
  const r = await api('/api/compare', { problem: readJSON('#problem'), variants: readJSON('#variants') });
  const qs = [...new Set(r.variants.flatMap((v) => (v.requirements || []).map((x) => x.quantity)))];
  $('#study-out').innerHTML = `<h2>Variants</h2><p><a class="h-btn" href="/studies/${encodeURIComponent(r.record_id)}">${t('Solve a saved variant')}</a></p><table class="h-tabla"><tr><th>variant</th>${qs.map((q) => `<th>${esc(quantityName(q))}</th>`).join('')}<th>verdict</th></tr>
    ${r.variants.map((v) => `<tr><td>${esc(v.name)}</td>${qs.map((q) => { const x = (v.requirements || []).find((y) => y.quantity === q); return `<td class="${x ? (x.ok ? '' : 'bad') : ''}">${x ? fmt(x.value, unitOf(q)) : '—'}</td>`; }).join('')}<td class="${v.verdict === 'pass' ? 'ok' : 'bad'}">${esc(t(v.verdict))}${v.error ? ': ' + esc(v.error) : ''}</td></tr>`).join('')}</table>
    <p>${t('Meet every requirement')}: <b>${r.passing.length ? r.passing.map(esc).join(', ') : t('none')}</b></p><p><a href="${recordHref(r.record_id)}">${t('Saved as record')}</a></p>`;
  tab('study'); loadRecords();
}));
$('#btn-search').addEventListener('click', () => run('Design search', async () => {
  const s = searchSetup();
  const r = await api('/api/search', { problem: readJSON('#problem'), ...s });
  const oq = r.objective.quantity, tq = r.tradeoff_quantity;
  const front = new Set(r.frontier_ids);
  const fin = r.finalists.map((f) => `<tr><td>${changesText(f.changes)}</td><td>${fmt(f.search_objective, unitOf(oq))}</td><td>${fmt(f.fine_objective, unitOf(oq))}</td><td class="${f.fine_verdict === 'pass' ? 'ok' : 'bad'}">${esc(t(f.fine_verdict))}</td><td>${f.holdout.map((h) => `<span class="${h.verdict === 'pass' ? 'ok' : 'bad'}">${esc(h.name)}: ${esc(t(h.verdict))}</span>`).join('<br>') || '—'}</td><td class="${f.accepted ? 'ok' : 'bad'}">${f.accepted ? 'accepted' : 'rejected'}</td></tr>`).join('');
  const rows = r.candidates.filter((c) => front.has(c.id)).sort((a, b) => a.objective - b.objective)
    .map((c) => `<tr><td>${changesText(c.changes)}</td><td>${fmt(c.objective, unitOf(oq))}</td><td>${fmt(c.second, unitOf(tq || ''))}</td></tr>`).join('');
  $('#study-out').innerHTML = `<h2>Design search</h2>
    ${r.finalists.length ? `<p><a class="h-btn" href="/studies/${encodeURIComponent(r.record_id)}">${t('Solve a saved variant')}</a></p>` : ''}
    <p>${r.evaluated} ${t('candidates tried')}, ${r.feasible} ${t('meet the limits')}.</p>
    <p>${t('Recommended')}: <b class="${r.recommended ? 'ok' : 'bad'}">${r.recommended ? changesText(r.recommended.changes) : t('no candidate survived the checks')}</b></p>
    <h2>Finalists re-checked</h2><table class="h-tabla"><tr><th>parameters</th><th>${esc(quantityName(oq))}</th><th>fine mesh</th><th>fine mesh</th><th>held-out cases</th><th></th></tr>${fin}</table>
    <h2>Trade-off</h2><table class="h-tabla"><tr><th>parameters</th><th>${esc(quantityName(oq))}</th><th>${esc(tq ? quantityName(tq) : '')}</th></tr>${rows}</table>
    <p><a href="${recordHref(r.record_id)}">${t('Saved as record')}</a></p>`;
  tab('study'); loadRecords();
}));

$('#btn-import').addEventListener('click', () => run('Import', async () => {
  const body = { problem: readJSON('#problem') };
  const res = parseFloat($('#import-res').value);
  if (res > 0) body.resolution_mm = res;
  const file = $('#stl-file').files[0], id = $('#vulcan-id').value.trim();
  if (file) {
    const buf = new Uint8Array(await file.arrayBuffer());
    let bin = ''; for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
    body.stl_base64 = btoa(bin); body.name = file.name.replace(/\.stl$/i, '');
  } else if (id) body.model_id = id;
  else throw new Error(spanish ? 'Elige un STL o pon la dirección de un modelo de Vulcan.' : 'Choose an STL or give the address of a Vulcan model.');
  const r = await api('/api/import', body), rep = r.report;
  load(r.problem);
  const far = rep.volume_difference >= 0.02, count = rep.triangles.toLocaleString(language), thick = fmt(rep.bbox['xyz'.indexOf(rep.thin_axis)], 'm'), step = fmt(rep.resolution[0], 'm'), off = fmt(rep.volume_difference * 100);
  $('#import-report').innerHTML = `<p class="${far ? 'warn' : ''}">${spanish ? `${count} triángulos, grosor ${thick}, ${rep.void_rectangles} huecos con pasos de ${step}. El volumen difiere un ${off} %.`
    : `${count} triangles, thickness ${thick}, ${rep.void_rectangles} voids in steps of ${step}. The volume differs by ${off} %.`}</p>`;
  $('#new-problem').open = false; tab('result');
}));

function arrive(target, title) {
  const update = () => {
    const active = document.querySelector('[data-hoard-arrived]');
    if (active && active !== target) active.removeAttribute('data-hoard-arrived');
    target.setAttribute('data-hoard-arrived', '');
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    $('#arrival-status').textContent = title
      ? (spanish ? `Abierto desde la familia: ${title}` : `Opened from the family: ${title}`) : '';
    clearTimeout(arrive.timer);
    arrive.timer = setTimeout(() => target.removeAttribute('data-hoard-arrived'), 4000);
  };
  requestAnimationFrame(update);
}

function showLoadError(container, missing, retry) {
  container.replaceChildren();
  const note = document.createElement('p');
  note.className = 'bad';
  note.textContent = t(missing ? 'This item is no longer available.' : 'Could not load this item.');
  container.append(note);
  if (!missing) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'h-btn';
    button.textContent = t('Retry');
    button.addEventListener('click', retry, { once: true });
    container.append(button);
  }
}

function prepareReadOnly(container) {
  localize(container);
  container.querySelectorAll('table').forEach((table) => {
    if (table.parentElement.classList.contains('table-scroll')) return;
    const frame = document.createElement('div');
    frame.className = 'table-scroll';
    frame.setAttribute('role', 'region');
    frame.setAttribute('aria-label', t('Results table'));
    frame.tabIndex = 0;
    table.before(frame);
    frame.append(table);
  });
}

const linked = new URLSearchParams(location.search);
const readOnlyText = (value) => `<hoard-links describe="off" lang="${language}">${esc(value)}</hoard-links>`;

async function loadRefs(selected = null) {
  const pane = $('#pane-refs');
  try {
    const refs = await api('/api/references');
    const exact = selected === null ? null : refs.find((row) => row.id === selected);
    if (selected !== null && !exact) {
      pane.innerHTML = `<div tabindex="-1"><p class="bad">${t('This item is no longer available.')}</p>
        <a href="/?view=references">${t('Back to references')}</a></div>`;
      arrive(pane.firstElementChild);
      return;
    }
    pane.innerHTML = `${exact ? `<a href="/?view=references">${t('Back to references')}</a>` : ``}
      ${(exact ? [exact] : refs).map((row, i) => `<article class="record-heading" tabindex="-1" aria-labelledby="ref-title-${i}">
        <h2 id="ref-title-${i}">${esc(t(row.name))}</h2><div class="detail-actions">
          <button type="button" class="h-btn" data-ref="${esc(row.id)}">${t('Verify')}</button>
          ${exact ? `<button type="button" class="h-btn" data-copy="reference">${t('Copy address')}</button>` :
            `<a href="${familyHref('reference', row.id)}">${t('Open reference')}</a>`}
        </div><div class="reference-result"></div></article>`).join('')}`;
    pane.querySelectorAll('[data-ref]').forEach((button) => {
      button.addEventListener('click', () => run(t('Verify'), async () => {
        const v = await api('/api/references/' + encodeURIComponent(button.dataset.ref), {});
        const result = button.closest('article').querySelector('.reference-result');
        result.innerHTML = `<table class="h-tabla"><tr><th>quantity</th><th>reference</th><th>Maxwell</th><th>error</th><th>source</th></tr>
          ${v.checks.map((c) => `<tr><td>${esc(c.quantity)}</td><td>${fmt(c.reference)}</td><td>${fmt(c.value)}</td><td class="${c.ok ? 'ok' : 'bad'}">${(c.relative_error * 100).toFixed(4)} %</td><td class="muted">${readOnlyText(c.source)}</td></tr>`).join('')}</table>
          ${v.changed_condition ? `<p class="muted">${t('Changed condition')} ${esc(JSON.stringify(v.changed_condition.changes))}: ${fmt(v.changed_condition.before)} → ${fmt(v.changed_condition.after)} (${t('expected')} ${fmt(v.changed_condition.expected)}) <span class="${v.changed_condition.ok ? 'ok' : 'bad'}">${t(v.changed_condition.ok ? 'responds as expected' : 'unexpected')}</span></p>` : ''}
          <p class="${v.ok ? 'ok' : 'bad'}">${t(v.ok ? 'Reference passes' : 'Reference fails')}.
          <a href="${recordHref(v.record_id)}">${t('Record')}</a></p>`;
      }));
    });
    if (exact) {
      copyAddresses.reference = exact.uri;
      if ($('#tab-refs').getAttribute('aria-selected') === 'true') arrive(pane.querySelector('article'), t(exact.name));
    }
  } catch (error) {
    showLoadError(pane, false, () => loadRefs(selected));
  }
}

function recordTitle(record) {
  const name = String(record.name || '').trim();
  if (name && name !== record.kind && name !== record.input?.case) return name;
  return `${t(record.kind)}, Maxwell, ${record.created?.slice(0, 10) || '—'}`;
}

function renderRecord(record) {
  const out = record.output || {};
  const facts = [['kind', record.kind], ['saved', when(record.created)], ['physics', out.physics], ['verdict', out.verdict]]
    .filter(([, value]) => value !== undefined && value !== null);
  const title = recordTitle(record);
  $('#record-title').innerHTML = readOnlyText(title);
  $('#record-json').href = '/api/records/' + encodeURIComponent(record.id);
  $('#record-studies').href = '/studies/' + encodeURIComponent(record.id);
  $('#record-actions').hidden = false;
  const replay = $('#replay-record');
  replay.hidden = !(record.kind === 'solve' && record.input?.problem);
  replay.onclick = () => replayRecord(record.id);
  $('#record-open').toggleAttribute('data-private', record.private);
  copyAddresses.record = record.uri;
  const summary = Object.entries(out.summary || {}).filter(([, value]) => typeof value === 'number');
  const notes = out.assumptions?.length ? out.assumptions : (out.note ? [out.note] : []);
  $('#record-body').innerHTML = `<p class="muted">${facts.map(([key, value]) => `${t(key)}: ${esc(t(value))}`).join(', ')}</p>
    ${record.kind === 'solve' && record.input?.problem?.domain ? `<a href="/?record=${encodeURIComponent(record.id)}&view=field"><img class="map" alt="${t('View recomputed field')}" src="/api/records/${encodeURIComponent(record.id)}/field.png"></a>` : ''}
    ${summary.length ? `<h2>${t('Summary')}</h2><dl>${summary.map(([key, value]) => `<dt>${esc(quantityName(key))}</dt><dd>${fmt(value, unitOf(key))}</dd>`).join('')}</dl>` : ''}
    ${notes.length ? `<h2>${t('Assumptions')}</h2><ul class="notes">${notes.map((note) => `<li>${readOnlyText(assumption(note))}</li>`).join('')}</ul>` : ''}`;
  const related = $('#family-related');
  related.setAttribute('lang', language);
  related.setAttribute('private-label', t('Private item: the memory is not asked.'));
  related.setAttribute('uri', record.uri);
  related.setAttribute('item-title', title);
  related.hidden = !record.private && !record.related;
  return title;
}

async function openRecord(id) {
  const detail = $('#record-open');
  detail.hidden = false;
  $('#record-list').hidden = true;
  $('#record-title').textContent = t('Loading…');
  $('#record-body').replaceChildren();
  let title;
  try {
    const rec = await api('/api/records/' + encodeURIComponent(id));
    if (Array.isArray(rec.input?.variants)) $('#variants').value = JSON.stringify(rec.input.variants, null, 2);
    if (rec.kind === 'search') {
      const { problem, ...search } = rec.input;
      $('#search').value = JSON.stringify(search, null, 2);
    }
    if (rec.editable_problem) { if (rec.editable_problem.domain?.width) load(rec.editable_problem); else $('#problem').value = JSON.stringify(rec.editable_problem, null, 2); }
    title = renderRecord(rec);
  } catch (error) {
    $('#record-title').textContent = t('Records');
    showLoadError($('#record-body'), error.status === 404, () => openRecord(id));
  }
  if ($('#tab-records').getAttribute('aria-selected') === 'true') arrive(detail, title);
}
async function replayRecord(id) {
  const status = $('#record-replay-status');
  status.hidden = false;
  status.textContent = t('Recomputing the saved mesh…');
  busy(true);
  try {
    clearTimeout(liveTimer); liveTurn++;
    showResult(await api('/api/records/' + encodeURIComponent(id) + '/replay', { field: true })); tab('result');
    status.hidden = true;
    $('#replay-result').focus();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    busy(false);
    prepareReadOnly($('#pane-result'));
  }
}

const when = (iso) => (iso && !Number.isNaN(Date.parse(iso)) ? new Intl.DateTimeFormat(language, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }).format(new Date(iso)) : '');
let recordsRequest, recordRows = [];
function sideList() {
  const wanted = $('#records-search').value.trim().toLowerCase(), here = linked.get('record');
  const rows = recordRows.filter((row) => !wanted || recordTitle(row).toLowerCase().includes(wanted));
  $('#records-side').innerHTML = rows.map((row) => `<a class="h-fila row2" href="${recordHref(row.id)}" data-hoard-thing="${esc(row.uri)}" data-hoard-type="document" data-hoard-title="${esc(recordTitle(row))}"${row.id === here ? ' aria-current="true"' : ''}><span>${esc(recordTitle(row))}</span><small>${esc(t(row.kind))}, ${esc(when(row.created))}</small></a>`).join('')
    || `<p class="muted">${t('No saved studies yet.')}</p>`;
  $('#state-line').textContent = `${recordRows.length} ${t('studies')}`;
}
$('#records-search').addEventListener('input', sideList);
function loadRecords() {
  if (recordsRequest) return recordsRequest;
  const list = $('#record-list');
  recordsRequest = api('/api/records?limit=60').then((rows) => {
    recordRows = rows; sideList();
    list.innerHTML = rows.length ? `<table class="h-tabla"><tr><th>${t('name')}</th><th>${t('kind')}</th><th>${t('when')}</th></tr>
      ${rows.map((row) => `<tr><td><a href="${recordHref(row.id)}">${esc(recordTitle(row))}</a></td><td>${esc(t(row.kind))}</td><td>${esc(when(row.created))}</td></tr>`).join('')}</table>`
      : `<p class="h-vacio">${t('No saved studies yet.')}</p>`;
    prepareReadOnly(list);
  }).catch(() => showLoadError(list, false, loadRecords)).finally(() => { recordsRequest = null; });
  return recordsRequest;
}

document.addEventListener('click', async (event) => {
  const address = copyAddresses[event.target.closest('[data-copy]')?.dataset.copy];
  if (!address) return;
  try {
    await navigator.clipboard.writeText(address);
    $('#arrival-status').textContent = t('Address copied');
  } catch {
    $('#arrival-status').textContent = t('Could not copy the address');
  }
});

window.hoardCopilot = {
  context: async () => ({
    editor: { kind: 'physical_problem', draft: $('#problem').value,
      variants: $('#variants').value, search: $('#search').value },
    view: { selected_example: $('#example').value,
      last_operation: lastOperation && structuredClone(lastOperation) },
  }),
};
materials = await api('/api/materials').catch(() => []);
tab('result');
const linkedRecord = linked.get('record');
const linkedExample = linked.get('example');
const linkedReference = linked.get('reference');
const view = linked.get('view');
if (linkedRecord !== null) {
  tab('records');
  openRecord(linkedRecord).then(() => {
    if (view === 'field' && !$('#replay-record').hidden) replayRecord(linkedRecord);
  });
} else {
  loadExamples(linkedExample).catch(() => showExampleError(false));
  if (linkedReference !== null || view === 'references') {
    tab('refs');
  } else if (view === 'records') selectTab('records');
}
loadRefs(linkedRecord === null && linkedExample === null ? linkedReference : null);
loadRecords();

const command = (id, es, en, run, extra = {}) => ({ id, title: { es, en }, run, ...extra });
window.hoardGestures = Object.assign(window.hoardGestures || {}, {
  ctrlK: true,
  actions: (things) => {
    const own = things.length === 1 && things[0].app === 'maxwell' ? things[0] : null;
    return [
      ...(own ? [command('field', 'Ver el mapa de este estudio', 'See the map of this study', () => { location.href = `/?record=${encodeURIComponent(own.id)}&view=field`; }, { icon: 'eye' }),
        command('send', 'Comparar o enviar este estudio', 'Compare or send this study', () => { location.href = '/studies/' + encodeURIComponent(own.id); }, { icon: 'chart' })] : []),
      command('solve', 'Guardar este cálculo', 'Save this calculation', () => $('#btn-solve').click(), { icon: 'ok' }),
      command('mesh', 'Comprobar si la malla basta', 'Check whether the mesh is fine enough', () => $('#btn-refine').click(), { icon: 'grid' }),
      command('heat', 'Pieza nueva que se calienta', 'New part that heats up', () => $('[data-blank=thermal]').click(), { icon: 'plus' }),
      command('force', 'Pieza nueva que sujeta peso', 'New part that holds weight', () => $('[data-blank=elastic]').click(), { icon: 'plus' }),
    ];
  },
  open: (thing) => { if (thing.app !== 'maxwell') return false; location.href = familyHref(thing.kind, thing.id); },
});
