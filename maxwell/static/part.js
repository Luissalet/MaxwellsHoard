// The part as fields over the same data as the JSON of the commission: measures, areas, edges and limits, drawn while they
// change and solved at once without saving. Trying values and looking for the best design are set here too.
// The page's own script (index.html) keeps the examples, the results and the words; this one adds to them.
/* global $, esc, t, translations, spanish, language, fmt, unitOf, api, setStatus, showQuestions, showResult, showMaterial, readJSON, tab, materials */
for (const [english, said] of Object.entries({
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
})) if (!translations.has(english)) translations.set(english, said);

const SCALE = { m: [1000, 'mm'], Pa: [1e-6, 'MPa'] };
const show = (v, unit = '') => (typeof v === 'number' && SCALE[unit] ? fmt(v * SCALE[unit][0], SCALE[unit][1]) : fmt(v, unit));
const AIR = [[8, 'Still air'], [15, 'Some draught'], [40, 'Fan']];
const QUANTITY = { max_temperature: 'Maximum temperature', max_displacement: 'Maximum displacement', max_von_mises: 'Peak stress', safety_factor: 'Safety', mass: 'Mass' };
const OBJECTIVES = { thermal: [['max_temperature', 'min', 'Lowest temperature']], elastic: [['mass', 'min', 'Lowest mass'], ['max_displacement', 'min', 'Lowest displacement'], ['safety_factor', 'max', 'Highest safety']] };
function quantityName(q) {
  const [name, where] = q.split(':');
  if (name === 'region_avg_temperature') return spanish ? `Media en ${where}` : `Mean in ${where}`;
  if (name.startsWith('probe')) return `${where} ${t((q.split(':')[2] || name.slice(6)).replace('_', ' '))}`;
  return QUANTITY[name] ? t(QUANTITY[name]) : t(name.replaceAll('_', ' '));
}
let problem = null, liveTimer = 0, liveTurn = 0, drawn = null, picked = null;
const mm = (v) => (typeof v === 'number' ? +(v * 1000).toFixed(6) : '');
const field = (label, path, value, unit = '', extra = '') => `<label class="pf"><span>${t(label)}</span><span class="with-unit"><input type="number" step="any" data-path="${path}" value="${value ?? ''}" ${extra}><small>${unit}</small></span></label>`;
const choice = (label, path, value, rows) => `<label class="pf"><span>${t(label)}</span><select data-path="${path}">${rows.map(([key, text]) => `<option value="${esc(key)}"${String(key) === String(value) ? ' selected' : ''}>${esc(t(text))}</option>`).join('')}</select></label>`;
const materialRows = () => [...materials.map((m) => [m.id, m.label]), ...Object.entries(problem.materials || {}).filter(([key]) => !materials.some((m) => m.id === key)).map(([key, m]) => [key, m.label || key])];
const EDGES = [['left', 'left'], ['right', 'right'], ['top', 'top'], ['bottom', 'bottom']];
const EDGE_KIND = { fixed: 'Support', force: 'Weight', pressure: 'Load', temperature: 'Fixed temperature', convection: 'Air along the edge', flux: 'Heat', insulated: 'Edge', free: 'Edge' };
const regionKind = (r) => (r.void ? 'Hole' : r.power !== undefined || r.q !== undefined ? 'Heat source' : r.face_convection ? 'Ventilated area' : 'Other material');
const airRows = (h) => [...(h === undefined ? [['', '—']] : []), ...AIR, ...(h !== undefined && !AIR.some(([value]) => value === h) ? [[h, `${h} W/m²K`]] : [])];
function row(path, title, about, body) {
  return `<details class="item" data-row="${path}"${picked === path ? ' open' : ''}><summary><span>${esc(title)}</span><small>${esc(about)}</small></summary><div class="fields">${body}<button type="button" class="hoard-btn small" data-remove="${path}">${t('Remove')}</button></div></details>`;
}
function regionRow(r, i) {
  const kind = regionKind(r), base = `regions.${i}`;
  const about = r.power !== undefined ? show(r.power, 'W') : `${show(r.x1 - r.x0, 'm')} × ${show(r.y1 - r.y0, 'm')}`;
  return row(`regions/${i}`, r.id || `${t(kind)} ${i + 1}`, `${t(kind).toLowerCase()}, ${about}`, `
    ${r.power !== undefined ? field('Power', base + '.power', r.power, 'W') : ''}${r.face_convection ? choice('Cooling by air', base + '.face_convection.h', r.face_convection.h, airRows(r.face_convection.h)) : ''}
    ${kind === 'Other material' ? choice('Material', base + '.material', r.material, materialRows()) : ''}
    <div class="corners">${[['x0', 'x'], ['x1', 'x'], ['y0', 'y'], ['y1', 'y']].map(([key, axis]) => `<label><small>${axis} ${t(key.endsWith('0') ? 'From' : 'To').toLowerCase()}</small><input type="number" step="any" data-mm data-path="${base}.${key}" value="${mm(r[key])}"></label>`).join('')}</div>`);
}
function edgeRow(b, i) {
  const base = `boundary.${i}`, along = ['left', 'right'].includes(b.edge) ? problem.domain?.height : problem.domain?.width;
  const value = b.type === 'force' ? show(Math.hypot(b.fx || 0, b.fy || 0), 'N') : b.type === 'temperature' ? show(b.value, '°C') : '';
  return row(`boundary/${i}`, b.label || t(EDGE_KIND[b.type]), [`${t('Edge').toLowerCase()} ${t(b.edge)}`, value].filter(Boolean).join(', '), `
    ${choice('Edge', base + '.edge', b.edge, EDGES)}
    ${b.type === 'force' ? `<label class="pf"><span>${t('Weight')}</span><span class="with-unit"><input type="number" step="any" data-kg data-path="${base}.fy" value="${+(-(b.fy || 0) / 9.81).toFixed(3)}"><small>kg</small></span></label>${field('Sideways', base + '.fx', b.fx ?? 0, 'N')}` : ''}
    ${b.type === 'temperature' ? field('Temperature', base + '.value', b.value, '°C') : ''}${b.type === 'pressure' ? field('Load', base + '.p', b.p, 'Pa') : ''}${b.type === 'flux' ? field('Heat', base + '.q', b.q, 'W/m²') : ''}
    ${b.type === 'convection' ? choice('Cooling by air', base + '.h', b.h, airRows(b.h)) + field('Air', base + '.t_inf', b.t_inf, '°C') : ''}
    <div class="corners two">${['from', 'to'].map((key) => `<label><small>${t(key === 'from' ? 'From' : 'To')}</small><input type="number" step="any" data-mm data-path="${base}.${key}" placeholder="${key === 'from' ? 0 : mm(along)}" value="${b[key] === undefined ? '' : mm(b[key])}"></label>`).join('')}</div>`);
}
function limitRow(q, i) {
  const bound = q.max !== undefined ? 'max' : 'min', unit = unitOf(q.quantity), scaled = SCALE[unit], name = quantityName(q.quantity);
  return `<div class="limit"><span title="${esc(name)}">${esc(name)}</span><small>${bound === 'max' ? '≤' : '≥'}</small><input type="number" step="any" data-scale="${scaled?.[0] || 1}" data-path="requirements.${i}.${bound}" aria-label="${esc(name)}, ${t(bound === 'max' ? 'at most' : 'at least')}" value="${+(q[bound] * (scaled?.[0] || 1)).toPrecision(6)}"><small>${scaled?.[1] || unit}</small><button type="button" class="hoard-btn small" data-remove="requirements/${i}" aria-label="${t('Remove')}: ${esc(name)}">×</button></div>`;
}
function drawForm() {
  const p = problem, thermal = p.physics === 'thermal', at = $('#part'), focus = document.activeElement?.dataset?.path;
  const missing = Object.keys(QUANTITY).filter((q) => (thermal ? ['max_temperature'] : ['max_displacement', 'safety_factor', 'mass', 'max_von_mises']).includes(q) && !(p.requirements || []).some((r) => r.quantity === q));
  const add = (list, name, rows) => (rows.length ? `<select class="add" data-add="${list}" aria-label="${t('Add')}: ${t(name)}"><option value="">${t('Add')}</option>${rows.map(([key, text]) => `<option value="${key}">${esc(t(text))}</option>`).join('')}</select>` : '');
  at.innerHTML = `<div class="row" role="group" id="physics">${[['thermal', 'Heat'], ['elastic', 'Force']].map(([key, text]) => `<button type="button" class="hoard-btn${p.physics === key ? ' hoard-btn-primary' : ''}" data-physics="${key}" aria-pressed="${p.physics === key}">${t(text)}</button>`).join('')}</div>
    <section>${[['Width', 'domain.width', p.domain?.width], ['Height', 'domain.height', p.domain?.height], ['Thickness', 'thickness', p.thickness]].map(([label, path, value]) => field(label, path, mm(value), 'mm', 'data-mm')).join('')}
    ${thermal ? choice('Cooling by air', 'face_convection.h', p.face_convection?.h, airRows(p.face_convection?.h)) + field('Air around', 'face_convection.t_inf', p.face_convection?.t_inf, '°C')
      : `<label class="pf"><span>${t('Own weight')}</span><span><input type="checkbox" data-gravity ${p.gravity ? 'checked' : ''}></span></label>`}</section>
    <section><header><h2>${t('Areas')}</h2>${add('regions', 'Areas', [...(thermal ? [['power', 'Heat source'], ['air', 'Ventilated area']] : []), ['void', 'Hole'], ['material', 'Other material']])}</header>${(p.regions || []).map(regionRow).join('')}</section>
    <section><header><h2>${t('Edges')}</h2>${add('boundary', 'Edges', thermal ? [['temperature', 'Fixed temperature'], ['convection', 'Air along the edge']] : [['fixed', 'Support'], ['force', 'Weight']])}</header>${(p.boundary || []).map(edgeRow).join('')}</section>
    <section><header><h2>${t('Limits')}</h2>${add('requirements', 'Limits', missing.map((q) => [q, QUANTITY[q]]))}</header>${(p.requirements || []).map(limitRow).join('')}</section>`;
  if (document.activeElement !== $('#part-name')) $('#part-name').value = p.name || '';
  if (focus) at.querySelector(`[data-path="${CSS.escape(focus)}"]`)?.focus();
}
function put(path, value) {
  const keys = path.split('.'), last = keys.pop();
  const node = keys.reduce((at, key) => (at[key] ??= {}), problem);
  if (value === undefined) delete node[last]; else node[last] = value;
}
let writing = false;
const write = () => { $('#problem').value = JSON.stringify(problem, null, 2); writing = true; showMaterial(); writing = false; };
function changed(redraw = false) {
  write();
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
      setStatus(''); showQuestions(error);
    }
  }, 350);
}
function load(next, solve = true) { problem = structuredClone(next); picked = null; write(); drawForm(); fillTries(); draw(); if (solve) live(); }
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
const BLANK = (physics) => ({ name: '', physics, domain: { width: 0.1, height: 0.06 }, thickness: 0.004, material: 'petg', ...START[physics]({}),
  regions: physics === 'thermal' ? [{ id: spanish ? 'fuente1' : 'source1', x0: 0.035, y0: 0.02, x1: 0.065, y1: 0.04, power: 2 }] : [] });
$('#part-new').addEventListener('click', (event) => {
  const kind = event.target.closest('[data-blank]')?.dataset.blank;
  if (!kind) return;
  $('#variants').value = '[]'; $('#search').value = '';
  load(BLANK(kind)); $('#part-name').focus();
});
// What an example, a record, an import or the person writes in the JSON comes back to the fields.
function read() {
  if (writing) return;
  let next = null;
  try { next = JSON.parse($('#problem').value); } catch { /* half written: the fields wait */ }
  $('#part-box').hidden = !(next?.domain?.width > 0 && next.domain.height > 0);
  if ($('#part-box').hidden) return;
  clearTimeout(liveTimer); liveTurn++;
  problem = next; picked = null; drawForm(); fillTries(); draw();
}
document.addEventListener('maxwell-problem', read);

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
  $('#variants').value = JSON.stringify(parts.map((v) => ({ name: scale ? `${label} ${show(v, unit)}` : materialName(v), changes: { [path]: scale ? v / scale : v } })), null, 2);
  $('#btn-compare').click();
});
function searchSetup() {
  const rows = paths(), parameters = [], saved = searchData();
  for (const place of 'ab') {
    const found = rows.find(([path]) => path === $(`#find-${place}`).value), min = $(`#find-${place}-min`).value, max = $(`#find-${place}-max`).value;
    if (found && min !== '' && max !== '') parameters.push({ path: found[0], min: +min / found[2], max: +max / found[2], steps: place === 'a' ? 7 : 5 });
  }
  if (!parameters.length) throw new Error(t('Choose what can change'));
  const [quantity, sense] = $('#find-goal').value.split(':');
  const setup = { ...(saved.holdout?.length ? { holdout: saved.holdout } : {}), parameters, objective: { quantity, sense } };
  $('#search').value = JSON.stringify(setup, null, 2);
}
function changesText(changes) {
  const known = paths();
  return Object.entries(changes).map(([path, value]) => {
    const found = known.find(([key]) => key === path);
    return `${esc(found ? found[1] : path)} ${typeof value === 'number' ? show(found?.[2] ? +(value * found[2]).toFixed(6) : value, found?.[3] || '') : esc(materialName(value))}`;
  }).join(', ');
}
window.maxwellPart = { quantityName, changesText };
$('#btn-find').addEventListener('click', () => {
  try { searchSetup(); } catch (error) { return setStatus(error.message, 'bad'); }
  $('#btn-search').click();
});

// ---------------------------------------------------------------- the part as it is described
const tone = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
function draw() {
  const cv = $('#plan'), P = problem?.domain;
  if (!(P?.width > 0 && P?.height > 0) || !cv.clientWidth) return;
  const dpr = window.devicePixelRatio || 1, Wpx = cv.clientWidth, pad = 34, s = Math.min((Wpx - 2 * pad) / P.width, 190 / P.height), Hpx = P.height * s + 2 * pad;
  cv.width = Wpx * dpr; cv.height = Hpx * dpr; cv.style.height = Hpx + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, Wpx, Hpx);
  const ox = (Wpx - P.width * s) / 2, oy = Hpx - pad, ink = tone('--hoard-text'), soft = tone('--hoard-text-dim'), accent = tone('--hoard-accent');
  drawn = { ox, oy, s };
  g.fillStyle = tone('--hoard-elevated'); g.fillRect(ox, oy - P.height * s, P.width * s, P.height * s);
  for (const r of problem.regions || []) if (r.void) g.clearRect(ox + r.x0 * s, oy - r.y1 * s, (r.x1 - r.x0) * s, (r.y1 - r.y0) * s);
  g.lineWidth = 1; g.font = '12px ' + getComputedStyle(document.body).fontFamily; g.strokeStyle = soft;
  g.strokeRect(ox, oy - P.height * s, P.width * s, P.height * s);
  (problem.regions || []).forEach((r, index) => {
    const x = ox + r.x0 * s, y = oy - r.y1 * s, w = (r.x1 - r.x0) * s, h = (r.y1 - r.y0) * s, lit = picked === 'regions/' + index;
    g.setLineDash(lit ? [] : [3, 3]); g.lineWidth = lit ? 2 : 1; g.strokeStyle = lit ? accent : soft; g.strokeRect(x, y, w, h); g.setLineDash([]);
    if (w < 26 || r.void) return;
    g.fillStyle = ink; g.fillText(String(r.id), x + 5, y + 14, w - 8);
  });
  (problem.boundary || []).forEach((b, index) => mark(g, b, { ox, oy, s, W: P.width, H: P.height, colour: picked === 'boundary/' + index ? accent : ink }));
  for (const p of problem.probes || []) { g.beginPath(); g.arc(ox + p.x * s, oy - p.y * s, 3.5, 0, 7); g.fillStyle = ink; g.fill(); }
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
$('#plan').addEventListener('click', (event) => {
  if (!drawn || !problem) return;
  const box = $('#plan').getBoundingClientRect(), x = (event.clientX - box.x - drawn.ox) / drawn.s, y = (drawn.oy - (event.clientY - box.y)) / drawn.s;
  const index = (problem.regions || []).findLastIndex((r) => x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1);
  pickRow(index < 0 ? null : 'regions/' + index);
});
$('#part-box').addEventListener('toggle', draw);
window.addEventListener('resize', draw);
for (const id of ['part-box', 'try-box', 'find-box']) localize($('#' + id));
read();
