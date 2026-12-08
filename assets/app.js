{
  const STATUS = { intact: 'Intact', threatened: 'Threatened', cut_down: 'Cut down' };
  const SPECIES = { bar_pipal: 'Bar-pipal pair', pipal: 'Pipal', bar: 'Bar', unknown: 'Tree not recorded' };
  const css = getComputedStyle(document.documentElement);
  const col = (k) => css.getPropertyValue('--' + k).trim();
  const COLORS = { intact: col('intact'), threatened: col('threatened'), cut_down: col('cut_down') };
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (id) => document.getElementById(id);

  const state = {
    status: new Set(['intact', 'threatened', 'cut_down']),
    species: new Set(Object.keys(SPECIES)),
    cands: true, verified: false, district: '', q: '',
  };
  try { Object.assign(state, JSON.parse(localStorage.getItem('chautari-filters') || '{}'), {}); } catch (e) {}
  // Sets do not survive JSON; rebuild them.
  state.status = new Set(state.status instanceof Set ? state.status : state.status || Object.keys(STATUS));
  state.species = new Set(state.species instanceof Set ? state.species : state.species || Object.keys(SPECIES));
  const save = () => {
    try {
      localStorage.setItem('chautari-filters', JSON.stringify({ ...state, status: [...state.status], species: [...state.species], q: '' }));
    } catch (e) {}
  };

  // ---------- map ----------
  const NEPAL = L.latLngBounds([26.3, 80.0], [30.5, 88.3]);
  const phone = matchMedia('(max-width:760px)').matches;
  const fitOpts = () => (phone ? { paddingTopLeft: [8, 60], paddingBottomRight: [8, 8] } : { padding: [10, 10] });
  const map = L.map('map', { zoomControl: true, preferCanvas: true, minZoom: 5, maxBounds: NEPAL.pad(0.8), zoomSnap: 0.25 })
    .fitBounds(NEPAL, fitOpts());
  let moved = false;
  map.on('dragstart zoomstart', (e) => { if (e.originalEvent !== undefined || e.type === 'dragstart') moved = true; });
  map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');

  const bases = {
    osm: L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }),
    sat: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
      maxZoom: 19, attribution: 'Imagery © Esri, Maxar, Earthstar Geographics',
    }),
    plain: null,
  };
  let base = 'osm', tileOk = false, tileErr = 0;
  Object.values(bases).forEach((l) => l && l
    .on('tileload', () => { tileOk = true; })
    .on('tileerror', () => { if (++tileErr > 6 && !tileOk) { setBase('plain'); note('Basemap tiles could not load here, so the map shows district outlines only.'); } }));

  const districtPane = map.createPane('districts');
  districtPane.style.zIndex = 350;
  let districtLayer = null;

  function setBase(name) {
    Object.values(bases).forEach((l) => l && map.hasLayer(l) && map.removeLayer(l));
    base = name;
    if (bases[name]) bases[name].addTo(map);
    if (districtLayer) districtLayer.setStyle(districtStyle());
    document.querySelectorAll('.basemaps button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.base === name)));
  }
  const dark = () => matchMedia('(prefers-color-scheme: dark)').matches && document.documentElement.dataset.theme !== 'light' || document.documentElement.dataset.theme === 'dark';
  function districtStyle() {
    const plain = base === 'plain';
    return {
      pane: 'districts', weight: plain ? 1 : 0.8,
      color: base === 'sat' ? '#ffffffaa' : plain ? (dark() ? '#3d4b43' : '#b9b1a1') : '#5a6b6155',
      fillColor: dark() ? '#18201c' : '#f7f5ef', fillOpacity: plain ? 1 : 0, interactive: false,
    };
  }
  document.querySelectorAll('.basemaps button').forEach((b) => b.addEventListener('click', () => setBase(b.dataset.base)));
  setBase('osm');

  // ---------- markers ----------
  const clusters = L.markerClusterGroup({
    maxClusterRadius: 46, showCoverageOnHover: false, spiderfyOnMaxZoom: true, chunkedLoading: true,
    iconCreateFunction(c) {
      const counts = { intact: 0, threatened: 0, cut_down: 0, cand: 0 };
      c.getAllChildMarkers().forEach((m) => { counts[m.options.kind === 'tree_candidate' ? 'cand' : m.options.status]++; });
      const n = c.getChildCount();
      let at = 0;
      const stops = [['intact', COLORS.intact], ['threatened', COLORS.threatened], ['cut_down', COLORS.cut_down], ['cand', '#8a978f']]
        .map(([k, color]) => { const a = at; at += (counts[k] / n) * 360; return `${color} ${a}deg ${at}deg`; }).join(',');
      return L.divIcon({ html: `<div class="cl" style="background:conic-gradient(${stops})"><b>${n}</b></div>`, className: '', iconSize: [44, 44] });
    },
  }).addTo(map);

  let all = [];
  function markerFor(f) {
    const p = f.properties, [lon, lat] = f.geometry.coordinates;
    const cand = p.kind === 'tree_candidate';
    const color = COLORS[p.status] || COLORS.intact;
    const m = L.circleMarker([lat, lon], {
      radius: cand ? 6 : 8, weight: cand ? 2.5 : 2,
      color: cand ? (base === 'sat' ? '#fff' : '#55645b') : '#fff',
      fillColor: cand ? '#ffffff' : color, fillOpacity: cand ? 0.35 : 0.95,
      status: p.status, kind: p.kind,
    });
    m.bindPopup(() => popup(p, lat, lon), { maxWidth: 300 });
    return m;
  }
  function popup(p, lat, lon) {
    const cand = p.kind === 'tree_candidate';
    const title = p.name || (cand ? 'Lone tree, possible chautari' : 'Unnamed chautari');
    const tags = [
      cand ? '<span class="tag">Possible chautari</span>' : `<span class="tag s-${esc(p.status)}">${esc(STATUS[p.status] || p.status)}</span>`,
      `<span class="tag">${esc(SPECIES[p.species] || 'Tree not recorded')}</span>`,
      p.verified ? '<span class="tag">Field-verified</span>' : '<span class="tag">Unverified</span>',
      p.source === 'demo' ? '<span class="tag">Sample pin</span>' : '',
    ].join('');
    const src = p.source === 'osm' ? `From <a href="${esc(p.osm_url)}" target="_blank" rel="noopener">OpenStreetMap</a>` :
      p.source === 'commons' ? `From <a href="${esc(p.photo_page)}" target="_blank" rel="noopener">Wikimedia Commons</a>` :
      p.source === 'demo' ? 'Sample pin for the preview' : 'Community submission';
    const photo = /^https:\/\/(upload|thumb)\.wikimedia\.org\//.test(p.photo || '') ?
      `<a href="${esc(p.photo_page)}" target="_blank" rel="noopener"><img class="photo" src="${esc(p.photo)}" alt="${esc(title)}" loading="lazy" onerror="this.remove()"></a>${p.photo_credit ? `<p class="credit">Photo: ${esc(p.photo_credit)}</p>` : ''}` : '';
    const el = document.createElement('div');
    el.className = 'pop';
    el.innerHTML = `${photo}<h3>${esc(title)}</h3>${p.name_ne ? `<p class="ne" lang="ne">${esc(p.name_ne)}</p>` : ''}
      <div class="tags">${tags}</div>
      ${p.note ? `<p>${esc(p.note)}</p>` : ''}
      <p class="meta">${p.district ? esc(p.district) + ' district · ' : ''}<span class="coords">${lat.toFixed(5)}, ${lon.toFixed(5)}</span><br>${src}</p>
      <button type="button">Copy coordinates</button><a class="report" target="_blank" rel="noopener" href="${esc(reportUrl(p, lat, lon))}">Report a problem</a>`;
    el.querySelector('button').addEventListener('click', (e) => copy(`${lat.toFixed(6)}, ${lon.toFixed(6)}`, e.target));
    return el;
  }
  function reportUrl(p, lat, lon) {
    const q = new URLSearchParams({
      template: 'wrong-pin.yml',
      title: `Wrong pin: ${p.name || p.id}`,
      pin: `${p.id} · ${p.name || 'unnamed'} · ${lat.toFixed(5)}, ${lon.toFixed(5)}`,
    });
    return 'https://github.com/Nishani53/chautari-atlas/issues/new?' + q.toString();
  }
  function copy(text, btn) {
    const done = (msg) => { btn.textContent = msg; setTimeout(() => { btn.textContent = 'Copy coordinates'; }, 1600); };
    try { navigator.clipboard.writeText(text).then(() => done('Copied'), () => done(text)); } catch (e) { done(text); }
  }

  function matches(f) {
    const p = f.properties;
    if (p.kind === 'tree_candidate') { if (!state.cands) return false; }
    else if (!state.status.has(p.status)) return false;
    if (!state.species.has(SPECIES[p.species] ? p.species : 'unknown')) return false;
    if (state.verified && !p.verified) return false;
    if (state.district && p.district !== state.district) return false;
    if (state.q) {
      const hay = `${p.name} ${p.name_ne} ${p.district} ${p.note}`.toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  }
  function render() {
    clusters.clearLayers();
    const shown = all.filter((x) => matches(x.f));
    clusters.addLayers(shown.map((x) => x.m));
    // Counts reflect every filter except status, so the tiles show what a click would add.
    const counts = { intact: 0, threatened: 0, cut_down: 0 };
    const pool = all.filter((x) => x.f.properties.kind !== 'tree_candidate');
    pool.forEach((x) => {
      const p = x.f.properties;
      const keep = state.species.has(SPECIES[p.species] ? p.species : 'unknown') && (!state.verified || p.verified) &&
        (!state.district || p.district === state.district) && (!state.q || `${p.name} ${p.name_ne} ${p.district} ${p.note}`.toLowerCase().includes(state.q));
      if (keep && counts[p.status] !== undefined) counts[p.status]++;
    });
    Object.entries(counts).forEach(([k, v]) => { $('n-' + k).textContent = v.toLocaleString(); });
    const nc = shown.filter((x) => x.f.properties.kind === 'tree_candidate').length;
    $('shown').textContent = all.length
      ? `Showing ${(shown.length - nc).toLocaleString()} chautari${shown.length - nc === 1 ? '' : 's'}${state.cands ? ` and ${nc.toLocaleString()} lone tree${nc === 1 ? '' : 's'}` : ''} of ${all.length.toLocaleString()} pins.`
      : 'No pins yet.';
    save();
  }

  // ---------- controls ----------
  document.querySelectorAll('.stat').forEach((b) => {
    const s = b.dataset.status;
    const sync = () => { b.classList.toggle('on', state.status.has(s)); b.setAttribute('aria-pressed', String(state.status.has(s))); };
    sync();
    b.addEventListener('click', () => { state.status.has(s) ? state.status.delete(s) : state.status.add(s); sync(); render(); });
  });
  document.querySelectorAll('#species button').forEach((b) => {
    const s = b.dataset.sp;
    const sync = () => b.setAttribute('aria-pressed', String(state.species.has(s)));
    sync();
    b.addEventListener('click', () => { state.species.has(s) ? state.species.delete(s) : state.species.add(s); sync(); render(); });
  });
  $('cands').checked = state.cands;
  $('verified').checked = state.verified;
  $('cands').addEventListener('change', (e) => { state.cands = e.target.checked; render(); });
  $('verified').addEventListener('change', (e) => { state.verified = e.target.checked; render(); });
  let qt;
  $('q').addEventListener('input', (e) => { clearTimeout(qt); qt = setTimeout(() => { state.q = e.target.value.trim().toLowerCase(); render(); }, 150); });
  $('district').addEventListener('change', (e) => {
    state.district = e.target.value; render();
    if (phone && state.district) setDrawer(false);
    if (districtLayer) {
      const hit = districtLayer.getLayers().find((l) => l.feature.properties.district === state.district);
      map.flyToBounds(hit ? hit.getBounds() : NEPAL, { ...fitOpts(), duration: 0.6 });
    }
  });

  // Phone: the panel is a left drawer. It opens by itself on a first visit.
  const panel = $('panel'), app = document.querySelector('.app');
  const setDrawer = (open) => {
    app.classList.toggle('open', open);
    $('menu-btn').setAttribute('aria-expanded', String(open));
    if (phone) panel.toggleAttribute('inert', !open);
  };
  $('menu-btn').addEventListener('click', () => setDrawer(true));
  $('close-btn').addEventListener('click', () => setDrawer(false));
  $('scrim').addEventListener('click', () => setDrawer(false));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && app.classList.contains('open')) setDrawer(false); });
  if (phone) {
    let seen = false;
    try { seen = !!localStorage.getItem('chautari-drawer-seen'); localStorage.setItem('chautari-drawer-seen', '1'); } catch (e) {}
    setDrawer(!seen);
  }

  // Add / pick a spot
  const addDlg = $('add-dlg'), aboutDlg = $('about-dlg');
  $('add').addEventListener('click', () => addDlg.showModal());
  $('about-btn').addEventListener('click', () => aboutDlg.showModal());
  let picking = false;
  addDlg.addEventListener('close', () => { if (addDlg.returnValue === 'pick') startPick(); });
  function startPick() {
    picking = true; $('pickbar').hidden = false; document.querySelector('.mapwrap').classList.add('picking');
    setDrawer(false);
  }
  function stopPick() { picking = false; $('pickbar').hidden = true; document.querySelector('.mapwrap').classList.remove('picking'); }
  $('pick-cancel').addEventListener('click', stopPick);
  map.on('click', (e) => {
    if (!picking) return;
    stopPick();
    const { lat, lng } = e.latlng;
    const el = document.createElement('div');
    el.className = 'pop';
    el.innerHTML = `<h3>New chautari spot</h3><p class="meta"><span class="coords">${lat.toFixed(6)}, ${lng.toFixed(6)}</span></p>
      <p>Keep these coordinates with your photo. You will be able to submit them here once the form opens.</p><button type="button">Copy coordinates</button>`;
    el.querySelector('button').addEventListener('click', (ev) => copy(`${lat.toFixed(6)}, ${lng.toFixed(6)}`, ev.target));
    L.popup({ maxWidth: 300 }).setLatLng(e.latlng).setContent(el).openOn(map);
  });

  const notes = new Set();
  function note(msg) {
    if (notes.has(msg)) return;
    notes.add(msg);
    const b = $('banner'), el = document.createElement('p');
    el.textContent = msg; b.append(el); b.hidden = false;
  }

  // ---------- data ----------
  const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  Promise.all([get('data/districts.geojson'), get('data/chautaris.geojson'), get('data/osm_seed.geojson'), get('data/commons_photos.geojson'), get('data/status.json')]).then(([d, mine, osm, photos, status]) => {
    if (d) {
      districtLayer = L.geoJSON(d, { style: districtStyle }).addTo(map);
      const names = d.features.map((f) => f.properties.district).sort();
      $('district').insertAdjacentHTML('beforeend', names.map((n) => `<option>${esc(n)}</option>`).join(''));
      if (names.includes(state.district)) $('district').value = state.district; else state.district = '';
    }
    let feats = [...((mine && mine.features) || []), ...((osm && osm.features) || [])];
    // A Commons photo within 80 m of an existing pin decorates that pin; otherwise it becomes its own pin.
    const near = (a, b) => {
      const [x1, y1] = a.geometry.coordinates, [x2, y2] = b.geometry.coordinates;
      const dx = (x2 - x1) * 111320 * Math.cos((y1 * Math.PI) / 180), dy = (y2 - y1) * 110540;
      return dx * dx + dy * dy < 80 * 80;
    };
    ((photos && photos.features) || []).forEach((ph) => {
      const host = feats.find((f) => !f.properties.photo && near(f, ph));
      if (host) Object.assign(host.properties, { photo: ph.properties.photo, photo_page: ph.properties.photo_page, photo_credit: ph.properties.photo_credit });
      else feats.push(ph);
    });
    const last = (status && status.checked) || [osm, photos].map((x) => x && x.metadata && x.metadata.fetched).filter(Boolean).sort().pop();
    if (/^\d{4}-\d{2}-\d{2}$/.test(last || '')) {
      const [y, m, dd] = last.split('-').map(Number);
      $('live').textContent = 'Checked ' + new Date(y, m - 1, dd).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
    }
    all = feats.filter((f) => f.geometry && f.geometry.type === 'Point').map((f) => ({ f, m: markerFor(f) }));
    render();
    if (!moved) { map.invalidateSize(); map.fitBounds(NEPAL, fitOpts()); }
  });
}
