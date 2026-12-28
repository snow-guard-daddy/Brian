// The review page: scene, controls and frame loop. Loading and posing are in aircraft.js, materials in surface.js.
import * as THREE from 'three';
import { OrbitControls } from './lib/OrbitControls.js';
import { HDRLoader } from './lib/HDRLoader.js';
import { Aircraft } from './aircraft.js';
import { Surface, CHANNELS } from './surface.js';

const $ = id => document.getElementById(id), RAD = Math.PI / 180;
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const small = matchMedia('(pointer:coarse)').matches || (navigator.deviceMemory ?? 8) <= 4;

// ---- State. "want" is what the sliders ask for, "now" is what is drawn after easing.
const REST = { rpm: 0, heave: 0, pitch: 0, roll: 0, cone: 3, lag: 0, tailPitch: 4, teeter: 0, stabilator: 0, gearMain: 0, gearTail: 0, swivel: 0, wheels: 0, doors: 0, height: 0, attitude: 0, gunYaw: 0, gunPitch: 0, tadsYaw: 0, tadsPitch: 0, pnvsYaw: 0, pnvsPitch: 0 };
const S = { key: 'uh60m', tab: 'move', channel: 'paint', thermal: '', engine: 'off', solid: false, wire: false, lamps: true, fast: true, day: 1, sun: 305, pose: 'Parked', options: {}, want: { ...REST } };
const now = { ...REST };
let spec, ac, surf, exercise = false, selected = '', dirty = 3, spinMain = 38, spinTail = 25, wheelAngle = 0, clock = 0, bladePitch = [], heating = false;
const loaded = {};

// name, spec channel that sets the limits, unit, step, group. "scale" converts slider units to spec units.
const CONTROLS = [
  ['rpm', 'Rotor speed', '%', 1, 'Rotor', 0, 105], ['heave', 'Collective (swashplate height)', 'cm', .1, 'Rotor', 'swash_heave', 100], ['pitch', 'Cyclic forward and back', '°', .5, 'Rotor', 'swash_pitch'],
  ['roll', 'Cyclic left and right', '°', .5, 'Rotor', 'swash_roll'], ['cone', 'Blade coning at full speed', '°', .1, 'Rotor', 0, 12], ['lag', 'Blade lead and lag', '°', .5, 'Rotor', 'main_blade_1_lag'], ['tailPitch', 'Tail rotor pitch', '°', .5, 'Rotor', 'tail_blade_1_pitch'], ['teeter', 'Tail rotor teeter', '°', .5, 'Rotor', 'tail_teeter_a'],
  ['gunYaw', 'Gun left and right', '°', .5, 'Gun and sensors', 'gun_yaw'], ['gunPitch', 'Gun up and down', '°', .5, 'Gun and sensors', 'gun_pitch'], ['tadsYaw', 'Targeting sight left and right', '°', .5, 'Gun and sensors', 'tads_yaw'], ['tadsPitch', 'Targeting sight up and down', '°', .5, 'Gun and sensors', 'tads_pitch'], ['pnvsYaw', 'Night-vision sensor left and right', '°', .5, 'Gun and sensors', 'pnvs_yaw'], ['pnvsPitch', 'Night-vision sensor up and down', '°', .5, 'Gun and sensors', 'pnvs_pitch'],
  ['height', 'Height above ground', 'm', .1, 'Airframe', 0, 8], ['attitude', 'Nose up and down (in the air)', '°', .5, 'Airframe', -15, 15], ['stabilator', 'Stabilator', '°', .5, 'Airframe', 'stabilator'], ['gearMain', 'Main gear squeeze', '°', .1, 'Airframe', 'gear_main_compress'], ['gearTail', 'Tail gear squeeze', '°', .1, 'Airframe', 'gear_tail_compress'], ['swivel', 'Tail wheel turn', '°', 1, 'Airframe', 'gear_tail_swivel'], ['wheels', 'Wheel speed', 'rpm', 1, 'Airframe', 0, 120], ['doors', 'Cabin doors', 'm', .05, 'Airframe', 'cabin_door'],
].map(([id, label, unit, step, group, a, b]) => typeof a === 'string' ? { id, label, unit, step, group, channel: a, scale: b ?? 1 } : { id, label, unit, step, group, min: b === undefined ? 0 : a, max: b });

const POSES = {
  Parked: [{}, 'off'],
  'Ground idle': [{ rpm: 100, cone: 1.5, heave: -1, gearMain: 3, gearTail: 4 }, 'idle'],
  Hover: [{ rpm: 100, cone: 5, heave: 2.2, tailPitch: 14, height: 4, attitude: 4, stabilator: 40 }, 'flight'],
  Cruise: [{ rpm: 100, cone: 4.2, heave: 3, pitch: 4, tailPitch: 7, height: 6, attitude: -4, stabilator: 2 }, 'flight'],
};
const DROOP = -2.2;                              // blades sag a little when stopped

// ---- Scene
const canvas = $('view');
let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); }
catch { $('loadname').textContent = 'This browser cannot show 3D'; $('loadnote').textContent = 'Turn on hardware acceleration, or open the page in Chrome or Edge.'; $('bar').remove(); throw new Error('No WebGL'); }
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, .1, 4000);
const orbit = new OrbitControls(camera, canvas);
Object.assign(orbit, { enableDamping: true, dampingFactor: .12, minDistance: .8, maxDistance: 70, zoomToCursor: true });
orbit.addEventListener('change', () => { dirty = Math.max(dirty, 2); });
const sun = new THREE.DirectionalLight(0xffffff, 4.4);
sun.castShadow = true; sun.shadow.mapSize.setScalar(small ? 2048 : 4096); sun.shadow.bias = -.0002; sun.shadow.normalBias = .012;
Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 70 });
scene.add(sun, sun.target);
const sunEnv = new THREE.Vector3(0, 1, 0), HAZE = new THREE.Color(.41, .43, .49), THERMAL_SKY = new THREE.Color();
const ground = new THREE.Mesh(new THREE.CircleGeometry(3000, 96).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ roughness: .9, map: concrete() }));
ground.receiveShadow = true;
const coldGround = new THREE.MeshBasicMaterial({ toneMapped: false, fog: false });
const dayGround = ground.material;
scene.add(ground); scene.fog = new THREE.Fog(HAZE.clone(), 60, 420);

function concrete() {                                           // seamless mottled concrete with 4 m slab joints
  const n = 1024, c = el('canvas', { width: n, height: n }), g = c.getContext('2d'), im = g.createImageData(n, n);
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const f = new Float32Array(n * n);
  for (let o = 4, amp = 1; o <= 256; o *= 2, amp *= .62) {
    const k = Float32Array.from({ length: o * o }, rnd);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = x / n * o, v = y / n * o, i = u | 0, j = v | 0, a = u - i, b = v - j, s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b), p = (I, J) => k[(J % o) * o + I % o];
      f[y * n + x] += amp * ((p(i, j) * (1 - s) + p(i + 1, j) * s) * (1 - t) + (p(i, j + 1) * (1 - s) + p(i + 1, j + 1) * s) * t - .5);
    }
  }
  for (let i = 0; i < n * n; i++) {
    const x = i % n, y = i / n | 0, joint = Math.min(x % 256, y % 256) < 1 ? .72 : 1, v = (116 + 26 * f[i] + 7 * (rnd() - .5)) * joint;
    im.data.set([v, v * .985, v * .95, 255], i * 4);
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.setScalar(6000 / 16); t.anisotropy = 8;
  return t;
}

async function sky() {
  const t = await new HDRLoader().setDataType(THREE.FloatType).loadAsync('blender/assets/preview_sky.hdr'), { data, width: w, height: h } = t.image;
  // Take the sun out of the picture and make it a real light, so it can cast a shadow at the same strength.
  let best = 0, bx = 0, by = 0; const E = [0, 0, 0];
  for (let y = 0; y < h; y++) {
    const d = (2 * Math.PI / w) * (Math.PI / h) * Math.sin((y + .5) / h * Math.PI);
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4, m = Math.max(data[i], data[i + 1], data[i + 2]);
      if (m > best) { best = m; bx = x; by = y; }
      if (m > 12) for (let c = 0; c < 3; c++) { E[c] += data[i + c] * d; data[i + c] *= 12 / m; }
    }
  }
  const az = ((bx + .5) / w - .5) * 2 * Math.PI, up = (.5 - (by + .5) / h) * Math.PI;
  sunEnv.set(Math.cos(az) * Math.cos(up), Math.sin(up), Math.sin(az) * Math.cos(up));
  const top = Math.max(...E); sun.color.setRGB(...E.map(e => e / top)); sun.userData.full = top;
  t.mapping = THREE.EquirectangularReflectionMapping; t.needsUpdate = true;
  scene.environment = scene.background = t; scene.userData.sky = t;
}

const daylight = () => S.day ** 1.6 * .97 + .03;             // the slider's bottom end is a moonlit night
function light() {
  const turn = S.sun * RAD - Math.atan2(sunEnv.z, sunEnv.x), day = daylight(), hot = !!S.thermal;
  scene.environmentRotation.set(0, -turn, 0); scene.backgroundRotation.set(0, -turn, 0);
  sun.userData.dir = sunEnv.clone().applyEuler(scene.environmentRotation);
  sun.intensity = (sun.userData.full ?? 4.4) * day; scene.environmentIntensity = scene.backgroundIntensity = .95 * day;
  scene.fog.color.copy(HAZE).multiplyScalar(day);
  renderer.toneMappingExposure = 1.35 * (1 + 1.4 * (1 - S.day));   // eyes adjust to the dark
  const ambient = spec.thermal.ambient_background, flip = v => S.thermal === 'black' ? 1 - v : v;
  scene.background = hot ? THERMAL_SKY.setRGB(...Array(3).fill(flip(.05)), THREE.SRGBColorSpace) : scene.userData.sky;
  coldGround.color.setRGB(...Array(3).fill(flip(ambient)), THREE.SRGBColorSpace);
  ground.material = hot ? coldGround : dayGround;
  dirty = 3;
}

// ---- Camera: [target x, y, z, direction x, y, z, distance]. In this frame +X is the nose and +Z is the right side.
const VIEWS = {
  'Three-quarter': [-1.2, 2.0, 0, 1, .16, -.66, 23], Side: [-1.6, 2.2, 0, 0, .06, -1, 30], Front: [0, 2.2, 0, 1, .07, 0, 26], Rear: [-2.6, 2.2, 0, -1, .2, -.62, 25], Top: [-1.4, 2, 0, -.001, 1, 0, 42],
  Nose: [3.6, 1.7, 0, 1, .16, -.62, 7.5], 'Rotor head': [0, 3.4, 0, .8, .32, -.8, 5.2], Engine: [-.8, 2.45, -.6, .55, .3, -1, 8], Tail: [-9.2, 2.8, 0, -.5, .12, 1, 9], 'Landing gear': [1.5, .7, -1.1, .8, .16, -1, 5],
  Stores: [-.1, 1.4, -1.8, .75, .06, -1, 6.5], Gun: [2.75, .75, 0, 1, .03, -.5, 5.4],
};
let ease = null, view = 'Three-quarter';
function look(name, snap) {
  view = name;
  const [x, y, z, dx, dy, dz0, d] = VIEWS[name], dz = name === 'Tail' && S.key === 'ah64e' ? -dz0 : dz0, t = new THREE.Vector3(x, y + ac.group.position.y, z), wide = Math.max(1, 1.5 / camera.aspect);
  const p = new THREE.Vector3(dx, dy, dz).normalize().multiplyScalar(d * (d > 15 ? wide : Math.sqrt(wide))).add(t);
  const still = snap || matchMedia('(prefers-reduced-motion:reduce)').matches;
  if (still) { orbit.target.copy(t); camera.position.copy(p); orbit.update(); ease = null; } else ease = { t, p, k: 0, t0: orbit.target.clone(), p0: camera.position.clone() };
  press($('views'), name); dirty = 3;
}
const press = (box, value) => { for (const b of box.children) b.setAttribute('aria-pressed', b.dataset.v === value); };
canvas.addEventListener('pointerdown', () => { ease = null; });

// ---- Controls
function buttons(box, entries, onPick) {
  box.replaceChildren(...entries.map(([v, label]) => { const b = el('button', { type: 'button', textContent: label }); b.dataset.v = v; b.onclick = () => onPick(v); return b; }));
}
function slider(id, label, unit, min, max, step, value, onInput) {
  const out = el('output', { htmlFor: `s-${id}` }), r = el('input', { type: 'range', id: `s-${id}`, min, max, step });
  const digits = step < .1 ? 2 : step < 1 ? 1 : 0, text = v => `${(+v).toFixed(digits)}${unit === '°' || unit === '%' ? '' : ' '}${unit}`;
  const row = el('div', { className: 'row' }, el('label', { htmlFor: r.id, textContent: label }), out, r);
  row.set = v => { r.value = v; out.textContent = text(v); r.setAttribute('aria-valuetext', text(v)); };
  r.oninput = () => { row.set(r.value); onInput(+r.value); };
  row.set(value);
  return row;
}
const rows = {};
function limits(c) {
  if (!c.channel) return [c.min, c.max];
  const d = ac.channels[c.channel];
  return d && [d.min * c.scale, d.max * c.scale];
}
function buildMotion() {
  const box = $('motion'); box.replaceChildren();
  for (const group of ['Rotor', 'Gun and sensors', 'Airframe']) {
    const list = CONTROLS.filter(c => c.group === group && limits(c));
    if (!list.some(c => c.channel) && group !== 'Airframe') continue;
    const wrap = el('div', { className: 'sliders' });
    for (const c of list) {
      const [lo, hi] = limits(c);
      wrap.append(rows[c.id] = slider(c.id, c.label, c.unit, lo, hi, c.step, S.want[c.id], v => { S.want[c.id] = v; exercise = false; S.pose = ''; press($('poses'), ''); dirty = 3; }));
    }
    box.append(el('h2', { textContent: group }), wrap);
  }
}
const showWants = () => { for (const c of CONTROLS) if (limits(c)) rows[c.id].set(S.want[c.id]); };
function pose(name) {
  S.pose = name; exercise = name === 'Move everything';
  if (!exercise) { S.want = { ...REST, ...POSES[name][0] }; engine(POSES[name][1]); showWants(); } else { S.want = { ...S.want, rpm: Math.max(S.want.rpm, 12) }; clock = 0; }
  press($('poses'), name); dirty = 3;
}
function engine(v) { S.engine = v; press($('engine'), v); dirty = 3; }
function thermal(v) { S.thermal = v; press($('thermal'), v); $('heatscale').className = v; surf.show(S.channel, v); glassGone(); light(); }
function channel(v) { S.channel = v; press($('channels'), v); surf.show(v, S.thermal); if (S.thermal) thermal(''); glassGone(); dirty = 3; }
function glassGone() { for (const p of Object.values(ac.parts)) for (const m of p.meshes) if (p.spec.render === 'glass') m.visible = !m.userData.hideGlass; }
function tab(v) { S.tab = v; for (const b of $('tabs').children) { const on = b.dataset.v === v; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; $(`tab-${b.dataset.v}`).hidden = !on; } }

const FIT = { esss: 'External stores wings', stores: 'Hellfires and rocket pods', longbow: 'Longbow radar' };
function options() {                                            // "no_longbow" parts show only when that option is off
  const on = S.options[S.key] ??= Object.fromEntries(ac.options().map(o => [o, ac.spec.default_options.includes(o)]));
  const fit = () => {
    for (const p of Object.values(ac.parts)) {
      const o = p.spec.optional;
      if (o && p.spec.render !== 'fx') p.node.visible = o.startsWith('no_') ? !on[o.slice(3)] : on[o];
    }
  };
  fit();
  $('fit').replaceChildren(el('h2', { textContent: 'Fitted' }), ...ac.options().filter(o => !o.startsWith('no_')).map(o => {
    const i = el('input', { type: 'checkbox', id: `fit-${o}`, checked: on[o] });
    i.onchange = () => { on[o] = i.checked; fit(); wires(); dirty = 3; };
    return el('label', { className: 'check' }, i, FIT[o] ?? o);
  }));
}
const wires = () => { surf.wire(S.wire, selected); for (const w of surf.wires) w.visible = ac.parts[w.userData.of.userData.part].node.visible; };
const facts = (box, list) => box.replaceChildren(...list.flatMap(([k, v]) => [el('dt', { textContent: k }), el('dd', { textContent: v })]));
const nice = n => { const s = n.replace(ac.prefix, '').replaceAll('_', ' '); return s[0].toUpperCase() + s.slice(1); };
function choose(name) {
  selected = name; $('part').value = name; wires(); dirty = 3;
  const p = ac.parts[name];
  if (!p) return facts($('about'), []);
  const h = p.spec.heat;
  facts($('about'), [['Name in every tool', name], ['Moves with bone', p.spec.bone], ['Texture set', p.meshes[0].userData.lit.name.split('_light_')[0].replace(ac.prefix, '')], ['Triangles', p.tris.toLocaleString()], ['Heat: off, idle, flight', `${h.off}, ${h.idle}, ${h.flight}`], ['Warm-up time', `${h.tau_s} s`]]);
}

// Click a part. Every part follows one bone, so test the ray in each part's rest pose instead of skinning on the processor.
const ray = new THREE.Raycaster(), probe = new THREE.Mesh();
function partAt(x, y) {
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((x - r.left) / r.width * 2 - 1, 1 - (y - r.top) / r.height * 2), camera);
  let best = null;
  for (const [name, p] of Object.entries(ac.parts)) {
    if (!p.node.visible || p.spec.render === 'fx') continue;
    const b = ac.bones[p.spec.bone];
    probe.matrixWorld.multiplyMatrices(b.o.matrixWorld, b.world.clone().invert());
    for (const m of p.meshes) {
      if (!m.visible) continue;
      probe.geometry = m.geometry; probe.material = m.userData.lit;
      const [hit] = ray.intersectObject(probe, false);
      if (hit && (!best || hit.distance < best.distance)) best = { name, distance: hit.distance };
    }
  }
  return best?.name ?? '';
}
let down = null;
canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (!down || !ac || e.button || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
  const name = partAt(e.clientX, e.clientY);
  choose(name === selected ? '' : name);
  if (selected) tab('parts');
});

// ---- Switching aircraft
let turn = 0;
async function open(key) {
  const me = ++turn;
  S.key = key; press($('pick'), key);
  $('loadname').textContent = `Loading the ${spec.aircraft[key].display_name}`; $('load').hidden = !!loaded[key];
  if (ac) { scene.remove(ac.group); if (small) { ac.dispose(); delete loaded[ac.key]; } }
  try {
    const total = { uh60m: 19.9, ah64e: 20.3 }[key];
    const got = loaded[key] ??= await Aircraft.load(key, spec, { cap: small ? 1024 : 4096, onBytes: n => { if (me !== turn) return; const m = n / 1e6; $('bar').firstChild.style.width = `${Math.min(100, m / total * 100)}%`; $('loadnote').textContent = m >= total - .1 ? 'Unpacking textures' : `${m.toFixed(1)} of ${total} MB`; } });
    if (me !== turn) return;
    ac = got;
  } catch (e) { $('loadname').textContent = 'The helicopter did not load'; $('loadnote').textContent = e.message; throw e; }
  surf = ac.surface ??= new Surface(ac);
  scene.add(ac.group);
  for (const c of CONTROLS) { const l = limits(c); if (l) S.want[c.id] = THREE.MathUtils.clamp(S.want[c.id], ...l); }
  buildMotion(); options(); selected = '';
  $('part').replaceChildren(el('option', { value: '', textContent: 'Choose a part' }), ...Object.keys(ac.parts).filter(n => ac.parts[n].spec.render !== 'fx').sort().map(n => el('option', { value: n, textContent: nice(n) })));
  choose(''); buttons($('views'), Object.keys(VIEWS).filter(v => (v !== 'Stores' && v !== 'Gun') || key === 'ah64e').map(v => [v, v]), v => look(v));
  const used = Object.values(ac.parts);
  facts($('stats'), [['Triangles', used.reduce((n, p) => n + p.tris, 0).toLocaleString()], ['Parts', used.length], ['Bones', ac.spec.bones.length], ['Main rotor', `${ac.dim.main_rotor_diameter.toFixed(2)} m`], ['Length, rotors turning', `${ac.dim.overall_length.toFixed(2)} m`], ['Rotor speed at 100%', `${Math.round(ac.spec.flight.main_rotor_rpm.value)} rpm`]]);
  surf.show(S.channel, S.thermal); glassGone(); ac.warm(S.engine, 0, true);
  step(0); look(VIEWS[view] && (key === 'ah64e' || !['Stores', 'Gun'].includes(view)) ? view : 'Three-quarter', true); light();
  $('load').hidden = true;
}

// ---- Motion: from the smoothed controls to spec channels
function channelsFor(n) {
  const speed = Math.min(1, n.rpm / 100), firm = speed * speed, out = {
    main_rotor_spin: spinMain, tail_rotor_spin: spinTail, wheel_main_spin: wheelAngle, wheel_tail_spin: wheelAngle * ac.dim.main_wheel_radius / ac.dim.tail_wheel_radius,
    swash_heave: n.heave / 100, swash_pitch: n.pitch, swash_roll: n.roll, stabilator: n.stabilator, gear_main_compress: n.gearMain, gear_tail_compress: n.gearTail, gear_tail_swivel: n.swivel, cabin_door: n.doors,
    gun_yaw: n.gunYaw, gun_pitch: n.gunPitch, tads_yaw: n.tadsYaw, tads_pitch: n.tadsPitch, pnvs_yaw: n.pnvsYaw, pnvs_pitch: n.pnvsPitch, tail_teeter_a: n.teeter, tail_teeter_b: -n.teeter,
  };
  const cone = DROOP + (n.cone - DROOP) * firm;
  for (let i = 1; i <= 4; i++) {
    // The spinning disc tips the way the stick points: over the tail (azimuth 0) the blade rises for forward cyclic, on the right (90) it drops for right cyclic.
    const psi = (ac.bladeAzimuth[`main_blade_${i}_flap`] + spinMain) * RAD;
    out[`main_blade_${i}_flap`] = cone + .6 * firm * (n.pitch * Math.cos(psi) - n.roll * Math.sin(psi));
    out[`main_blade_${i}_lag`] = n.lag; out[`tail_blade_${i}_pitch`] = n.tailPitch;
  }
  out.cone = cone;
  return out;
}
function step(dt) {
  if (exercise) {
    clock += dt;
    CONTROLS.forEach((c, i) => {
      const l = limits(c);
      if (!l || ['rpm', 'attitude', 'height', 'cone'].includes(c.id)) return;
      const k = c.id === 'swivel' ? .25 : ['lag', 'teeter'].includes(c.id) ? .5 : 1, mid = Math.min(Math.max(0, l[0]), l[1]), w = Math.sin(clock * (.5 + .045 * i) );
      S.want[c.id] = mid + k * (w > 0 ? w * (l[1] - mid) : -w * (l[0] - mid));
    });
    showWants();
  }
  let moving = exercise;
  for (const k in now) {
    const gap = S.want[k] - now[k], rate = k === 'rpm' ? .9 : k === 'height' ? 1.2 : 7;
    if (Math.abs(gap) < 1e-3) { now[k] = S.want[k]; continue; }
    now[k] += gap * (dt ? 1 - Math.exp(-dt * rate) : 1); moving = true;
  }
  const f = ac.spec.flight, main = f.main_rotor_rpm.value * now.rpm / 100, tail = f.tail_rotor_rpm.value * now.rpm / 100;
  spinMain = (spinMain + main * 6 * dt) % 360; spinTail = (spinTail + tail * 6 * dt) % 360; wheelAngle = (wheelAngle + now.wheels * 6 * dt) % (360 * 100);
  const ch = channelsFor(now), y0 = ac.group.position.y;
  bladePitch = ac.pose(ch); ac.stand(now.height, now.attitude);
  if (dt) { const dy = ac.group.position.y - y0; if (dy) for (const v of [orbit.target, camera.position, ...(ease ? [ease.t, ease.p, ease.t0, ease.p0] : [])]) v.y += dy; }
  const day = daylight();
  surf.spin('main', main, ch.cone, S.solid, day, S.thermal); surf.spin('tail', tail, 0, S.solid, day, S.thermal);
  surf.lamps(S.lamps, performance.now() / 1000);
  heating = ac.warm(S.engine, dt * (S.fast ? 20 : 1));
  for (const w of surf.wires) w.visible = w.userData.of.visible && ac.parts[w.userData.of.userData.part].node.visible;
  return moving || now.rpm > .05 || now.wheels > .5 || (S.lamps && !S.thermal && S.channel === 'paint') || (heating && S.thermal);
}

let last = 0, hotAt = 0;
function frame(t) {
  const dt = Math.min(.1, (t - last) / 1000); last = t;
  if (!ac || !ac.group.parent) return;
  const busy = step(dt);
  if (ease) {
    ease.k = Math.min(1, ease.k + dt / .7); const k = 1 - (1 - ease.k) ** 3;
    orbit.target.lerpVectors(ease.t0, ease.t, k); camera.position.lerpVectors(ease.p0, ease.p, k);
    if (ease.k === 1) ease = null; dirty = 3;
  }
  orbit.update();
  if (camera.position.y < .15) camera.position.y = .15;
  if (S.tab === 'thermal' && t - hotAt > 400) {
    hotAt = t;
    facts($('hot'), Object.entries(ac.parts).filter(([, p]) => p.spec.render !== 'fx' && p.node.visible).sort((a, b) => b[1].heat - a[1].heat).slice(0, 5).map(([n, p]) => [nice(n), p.heat.toFixed(2)]));
  }
  if (!busy && dirty <= 0) return;
  dirty--;
  draw();
}
function draw() {
  const d = sun.userData.dir ?? sunEnv, c = ac.group.position;
  sun.target.position.set(-1.4, c.y * .5, 0); sun.position.copy(d).multiplyScalar(35).add(sun.target.position);
  renderer.render(scene, camera);
}
function size() {
  const w = $('stage').clientWidth, h = $('stage').clientHeight;
  if (!w || !h) return;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = 3;
}
new ResizeObserver(size).observe($('stage'));

// ---- Start
async function start(saved) {
  const { want, ...rest } = saved?.want ? saved : {};
  Object.assign(S, rest); if (want) Object.assign(S.want, want);
  if (['uh60m', 'ah64e'].includes(location.hash.slice(1))) S.key = location.hash.slice(1);
  spec = await (await fetch('shared/helo_spec.json')).json();
  buttons($('pick'), [['uh60m', 'Black Hawk'], ['ah64e', 'Apache']], k => { if (k !== S.key) { history.replaceState(null, '', `#${k}`); open(k); } });
  $('tabs').replaceChildren(...[['move', 'Move'], ['surface', 'Surface'], ['thermal', 'Thermal'], ['parts', 'Parts']].map(([v, t]) => { const b = el('button', { type: 'button', textContent: t, role: 'tab' }); b.dataset.v = v; b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', `tab-${v}`); b.onclick = () => tab(v); return b; }));
  $('tabs').onkeydown = e => { const all = [...$('tabs').children], i = all.findIndex(b => b.dataset.v === S.tab), j = { ArrowRight: i + 1, ArrowLeft: i - 1 }[e.key]; if (j !== undefined) { const b = all[(j + 4) % 4]; tab(b.dataset.v); b.focus(); } };
  buttons($('poses'), [...Object.keys(POSES), 'Move everything'].map(p => [p, p]), pose); $('poses').lastChild.style.gridColumn = '1/-1';
  buttons($('channels'), Object.entries(CHANNELS), channel); $('channels').firstChild.style.gridColumn = '1/-1';
  buttons($('thermal'), [['', 'Off'], ['white', 'White hot'], ['black', 'Black hot']], thermal);
  buttons($('engine'), [['off', 'Off'], ['idle', 'Idling'], ['flight', 'Flying']], engine);
  $('lighting').append(slider('day', 'Daylight', '%', 0, 100, 1, S.day * 100, v => { S.day = v / 100; light(); }), slider('sun', 'Sun direction', '°', 0, 360, 1, S.sun, v => { S.sun = v; light(); }));
  for (const [id, f] of [['solid', () => {}], ['wire', wires], ['lamps', () => {}], ['fast', () => {}]]) { $(id).checked = S[id]; $(id).onchange = () => { S[id] = $(id).checked; f(); dirty = 3; }; }
  $('settle').onclick = () => { ac.warm(S.engine, 0, true); dirty = 3; };
  $('part').onchange = () => choose($('part').value);
  press($('poses'), S.pose); press($('channels'), S.channel); press($('thermal'), S.thermal); press($('engine'), S.engine); $('heatscale').className = S.thermal; tab(S.tab);
  addEventListener('hashchange', () => { const k = location.hash.slice(1); if (spec.aircraft[k] && k !== S.key) open(k); });
  await Promise.all([sky(), open(S.key)]);
  light(); size(); renderer.setAnimationLoop(frame);
  window.viewer = {                                             // for viewer/check.js
    S, now, ready: true, THREE, scene, camera, renderer, orbit, open, pose, channel, thermal, engine, tab, choose, look, partAt, light, step, draw, limits, CONTROLS,
    get ac() { return ac; }, get surf() { return surf; }, get bladePitch() { return bladePitch; },
    still(t = 0) { renderer.setAnimationLoop(null); ease = null; step(t); draw(); }, run() { renderer.setAnimationLoop(frame); },
  };
}
const hot = window.claude?.hot;
hot?.snapshot(() => JSON.parse(JSON.stringify(S)));
const boot = d => start(d).catch(e => { console.error(e); $('load').hidden = false; $('loadname').textContent = 'The viewer could not start'; $('loadnote').textContent = location.protocol === 'file:' ? 'Open it through a local web server. The steps are in docs/phase4-checklist.md.' : e.message; });
hot?.ready ? hot.ready(boot) : boot(hot?.data);
