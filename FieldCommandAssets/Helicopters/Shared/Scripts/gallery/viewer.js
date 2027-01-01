// Interactive viewer of the preview gallery. Bundled into index.html by gallery.py so the page opens straight from disk.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const D = window.FC_DATA, $ = (s) => document.querySelector(s);
const box = $("#stage"), note = $("#note");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
let r;
try { r = new THREE.WebGLRenderer({ antialias: true }); } catch (e) { note.textContent = "This browser cannot show 3D. The pictures below still work."; }

if (r) {
  r.setPixelRatio(Math.min(devicePixelRatio, 2));
  r.toneMapping = THREE.ACESFilmicToneMapping;
  r.shadowMap.enabled = true;
  r.shadowMap.type = THREE.PCFShadowMap;
  box.prepend(r.domElement);
  const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(38, 1, .05, 400), ctl = new OrbitControls(cam, r.domElement);
  ctl.enableDamping = true;
  ctl.maxDistance = 90;
  sc.background = new THREE.Color(0x8f979c);
  sc.fog = new THREE.Fog(0x8f979c, 60, 190);
  sc.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
  sc.environmentIntensity = .55;
  const sun = new THREE.DirectionalLight(0xfff1dc, 3.1);
  sun.position.set(14, 22, 10);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -.0004;
  sun.shadow.normalBias = .02;
  sc.add(sun, new THREE.HemisphereLight(0xcfdce6, 0x5b5546, .8));
  const floor = new THREE.Mesh(new THREE.CircleGeometry(190, 64), new THREE.MeshStandardMaterial({ color: 0x74736d, roughness: .95 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  sc.add(floor);

  const cache = {};
  let cur = null, mixer = null, clock = new THREE.Timer(), view = null, wire = false, action = null, token = 0;

  const script = (src) => new Promise((ok, no) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = no; document.head.append(s); });
  async function bytes(key) {
    window.FC_MODELS = window.FC_MODELS || {};
    if (!window.FC_MODELS[key]) await script(`models/${key}.js`);
    const t = atob(window.FC_MODELS[key]);
    delete window.FC_MODELS[key];
    const a = new Uint8Array(t.length);
    for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i);
    return a.buffer;
  }

  async function open(key) {
    const my = ++token;
    note.textContent = "Loading " + D[key].title;
    document.querySelectorAll("#tabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.k === key));
    try {
      if (!cache[key]) {
        const g = await new GLTFLoader().parseAsync(await bytes(key), "");
        g.scene.traverse((o) => {
          if (!o.isMesh) return;
          o.castShadow = o.receiveShadow = true;
          o.frustumCulled = false;
          let p = o;
          while (p && p.userData.part === undefined) p = p.parent;
          o.userData.tag = p ? p.userData : {};
          if (/Glass/.test(o.material.name)) { o.castShadow = false; o.material.depthWrite = false; }
          if (/Blur/.test(o.material.name)) { o.castShadow = false; }
        });
        cache[key] = g;
      }
    } catch (e) { if (my === token) note.textContent = "The model file could not be opened. Keep the models folder next to this page."; return; }
    if (my !== token) return;
    if (cur) sc.remove(cache[cur].scene);
    cur = key;
    sc.add(cache[key].scene);
    mixer = new THREE.AnimationMixer(cache[key].scene);
    action = null;
    panel(key);
    config(Object.keys(D[key].configs)[0]);
    setWire(wire);
    frame(key);
    note.textContent = "";
  }

  function frame(key) {
    const v = D[key].camera;
    cam.position.set(...v.pos);
    ctl.target.set(...v.at);
    ctl.update();
  }

  const cap = (s) => s[0].toUpperCase() + s.slice(1);

  function config(n) {
    const on = new Set(D[cur].configs[n].modules), only = D[cur].grid;
    const b = new THREE.Box3();
    cache[cur].scene.traverse((o) => {
      if (!o.isMesh) return;
      const t = o.userData.tag;
      o.visible = t.fx ? false : !t.module || on.has(t.module);
      if (only && o.visible) b.expandByObject(o);
    });
    document.querySelectorAll("#configs button").forEach((x) => x.setAttribute("aria-pressed", x.dataset.k === n));
    $("#about").textContent = cap(D[cur].configs[n].use);
    if (only && !b.isEmpty()) {
      const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()).length();
      ctl.target.copy(c);
      cam.position.copy(c).add(new THREE.Vector3(.55, .38, .75).normalize().multiplyScalar(s * 1.15 + 1.5));
      ctl.update();
    }
  }

  function play(n) {
    const c = cache[cur].animations.find((a) => a.name === n), was = action;
    document.querySelectorAll("#clips button").forEach((x) => x.setAttribute("aria-pressed", x.dataset.k === n));
    mixer.stopAllAction();
    if (was && was.getClip().name === n && n) { action = null; mixer.update(0); document.querySelectorAll("#clips button").forEach((x) => x.setAttribute("aria-pressed", false)); return; }
    action = mixer.clipAction(c);
    action.setLoop(D[cur].clips[n].loop ? THREE.LoopRepeat : THREE.LoopOnce);
    action.clampWhenFinished = true;
    action.reset().play();
    $("#about").textContent = cap(D[cur].clips[n].use);
    if (/^Ramp/.test(n)) { cam.position.set(-16, 3.4, -7); ctl.target.set(-5, 1.8, 0); ctl.update(); }   // look at the part that moves
  }

  function setWire(w) {
    wire = w;
    if (cur) cache[cur].scene.traverse((o) => { if (o.isMesh) o.material.wireframe = w; });
    $("#wire").setAttribute("aria-pressed", w);
  }

  const button = (t, k, f) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.dataset.k = k; b.onclick = f; return b; };
  function panel(key) {
    $("#configs").replaceChildren(...Object.keys(D[key].configs).map((n) => button(n.replace(/_/g, " ").replace(/([a-z])([A-Z])/g, "$1 $2"), n, () => config(n))));
    const have = new Set(cache[key].animations.map((a) => a.name)), names = Object.keys(D[key].clips).filter((n) => have.has(n));
    $("#clips").replaceChildren(...names.map((n) => button(n.replace(/_/g, " "), n, () => play(n))));
    $("#clipbox").hidden = !names.length;
    $("#facts").replaceChildren(...D[key].facts.flatMap(([a, b]) => { const t = document.createElement("dt"), d = document.createElement("dd"); t.textContent = a; d.textContent = b; return [t, d]; }));
  }
  $("#tabs").replaceChildren(...Object.keys(D).map((k) => button(D[k].title, k, () => open(k))));
  $("#wire").onclick = () => setWire(!wire);
  $("#reset").onclick = () => frame(cur);
  $("#seat").onclick = () => { const s = D[cur].seat; if (!s) return; cam.position.set(...s.pos); ctl.target.set(...s.at); ctl.update(); };

  const size = () => { const w = box.clientWidth, h = box.clientHeight; r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); };
  new ResizeObserver(size).observe(box);
  size();
  r.setAnimationLoop(() => { clock.update(); const dt = Math.min(clock.getDelta(), .1); if (mixer) mixer.update(dt); $("#seat").hidden = !(cur && D[cur].seat); ctl.update(); r.render(sc, cam); });
  window.FC = { open, config, play, step: (s) => mixer.update(s), time: () => action && action.time, ready: () => note.textContent === "" && cur, info: () => r.info.render };
  open(location.hash.slice(1) in D ? location.hash.slice(1) : Object.keys(D)[0]);
}

// picture viewer
const dlg = $("#big");
document.querySelectorAll("figure a").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); $("#big img").src = a.href; $("#big img").alt = a.dataset.t; $("#big p").textContent = a.dataset.t; dlg.showModal(); }));
dlg.addEventListener("click", () => dlg.close());
