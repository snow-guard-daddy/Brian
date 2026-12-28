// Opens the viewer in a headless browser and checks it. Needs Node and Playwright.
//     node check.js            every group, side by side
//     node check.js poses      one group: poses, looks, layout
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const root = path.join(__dirname, '..'), GROUPS = ['poses', 'looks', 'layout'];
const TYPES = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
let bad = 0;
const ok = (cond, name, detail = '') => { if (!cond) bad++; console.log(`  ${cond ? 'pass' : 'FAIL'}  ${name}${detail === '' ? '' : '  ' + detail}`); };

async function page(browser, port, width, height, opts = {}) {
  const p = await browser.newPage({ viewport: { width, height }, ...opts }), errors = [];
  p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/ReadPixels|ERR_FAILED/.test(m.text())) errors.push(m.text()); });
  p.on('pageerror', e => errors.push(e.message));
  await p.route('**/fonts.googleapis.com/**', r => r.abort());
  await p.goto(`http://localhost:${port}/${opts.hash ?? ''}`);
  await p.waitForFunction('window.viewer?.ready', { timeout: 90000 });
  await p.evaluate('viewer.still()');
  return [p, errors];
}

const groups = {
  async poses(browser, port) {                                   // same pose in, same bones out, as in Blender
    const [p, errors] = await page(browser, port, 900, 600), ref = JSON.parse(fs.readFileSync(path.join(__dirname, 'pose_reference.json')));
    for (const key of ['uh60m', 'ah64e']) {
      await p.evaluate(k => viewer.open(k), key);
      for (const [name, r] of Object.entries(ref[key])) {
        const d = await p.evaluate(r => {
          const g = viewer.ac.group; g.position.set(0, 0, 0); g.rotation.set(0, 0, 0);
          const pitch = viewer.ac.pose(r.channels); let far = 0, turn = 0, who = '';
          for (const [n, v] of Object.entries(r.bones)) {
            const e = viewer.ac.bones[n].o.matrixWorld.elements, gap = Math.hypot(e[12] - v[0], e[13] - v[1], e[14] - v[2]);
            const a = Math.max(...[[4, 3], [8, 6]].map(([c, i]) => Math.hypot(e[c] - v[i], e[c + 1] - v[i + 1], e[c + 2] - v[i + 2]))) * 180 / Math.PI;
            if (gap > far) { far = gap; who = n; } turn = Math.max(turn, a);
          }
          return { far: far * 1000, turn, who, pitch: Math.max(...pitch.map((x, i) => Math.abs(x - r.blade_pitch[i]))), n: Object.keys(r.bones).length };
        }, r);
        ok(d.far < 1 && d.turn < .1, `${key}: all ${d.n} bones match Blender in the "${name}" pose`, `worst ${d.far.toFixed(3)} mm (${d.who}), ${d.turn.toFixed(3)} deg`);
        ok(d.pitch < .02, `${key}: blade pitch from the swashplate matches`, `within ${d.pitch.toFixed(4)} deg`);
      }
      const still = await p.evaluate(() => {                     // every slider must move at least one bone (or, for coning, the blades at speed)
        const v = viewer, bones = () => Object.values(v.ac.bones).flatMap(b => b.o.matrixWorld.elements.map(x => x)), dead = [];
        const settle = () => { Object.assign(v.now, v.S.want); v.step(0); };
        for (const c of v.CONTROLS) {
          const l = v.limits(c); if (!l || c.id === 'wheels' || c.id === 'rpm') continue;
          v.pose('Parked'); v.S.want.rpm = c.id === 'cone' ? 100 : 0; v.S.want.height = c.id === 'attitude' ? 3 : 0; settle(); const a = bones();
          v.S.want[c.id] = l[1]; settle(); const b = bones();
          if (Math.max(...a.map((x, i) => Math.abs(x - b[i]))) < 1e-3) dead.push(c.id);
        }
        return dead;
      });
      ok(!still.length, `${key}: every slider moves something`, still.join());
      const g = await p.evaluate(() => { const v = viewer, out = []; for (const s of [0, 8]) { v.pose('Parked'); v.S.want.gearMain = s; Object.assign(v.now, v.S.want); v.step(0); const y = n => v.ac.bones[n].o.matrixWorld.elements[13]; out.push(y('wheel_main_l') - v.ac.dim.main_wheel_radius, y('wheel_tail') - v.ac.dim.tail_wheel_radius, v.ac.bones.main_rotor_hub.o.matrixWorld.elements[13]); } return out; });
      ok(Math.max(...[0, 1, 3, 4].map(i => Math.abs(g[i]))) < .02 && g[5] < g[2] - .03, `${key}: wheels stay on the ground and the body sinks when the gear is squeezed`, `sinks ${((g[2] - g[5]) * 100).toFixed(0)} cm`);
    }
    ok(!errors.length, 'no browser errors', errors[0] ?? '');
  },

  async looks(browser, port) {
    const [p, errors] = await page(browser, port, 900, 600);
    const sample = js => p.evaluate(`(() => { const v = viewer; ${js}; v.step(0); v.draw(); const gl = v.renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, b = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, b); let s = 0, hash = 0; for (let i = 0; i < b.length; i += 4) { s += b[i] + b[i+1] + b[i+2]; hash = (hash * 31 + b[i] * 7 + b[i+1] * 3 + b[i+2]) | 0; } return { mean: s / (b.length * .75) / 255, hash }; })()`);
    const at = (part, dir) => p.evaluate(([part, dir]) => {      // look straight at a part and read its middle pixel
      const v = viewer, T = v.THREE, m = v.ac.parts[part].meshes[0], b = new T.Box3().setFromBufferAttribute(m.geometry.attributes.position), c = b.getCenter(new T.Vector3()).applyMatrix4(v.ac.group.matrixWorld);
      v.orbit.target.copy(c); v.camera.position.copy(c).add(new T.Vector3(...dir)); v.camera.lookAt(c); v.camera.updateMatrixWorld(); v.draw();
      const gl = v.renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, n = 40, px = new Uint8Array(n * n * 4); gl.readPixels((w - n) / 2, (h - n) / 2, n, n, gl.RGBA, gl.UNSIGNED_BYTE, px);
      let s = 0; for (let i = 0; i < px.length; i += 4) s += px[i]; return s / (n * n) / 255;
    }, [part, dir]);
    for (const key of ['uh60m', 'ah64e']) {
      await p.evaluate(k => viewer.open(k), key);
      const pre = key === 'uh60m' ? 'uh60_' : 'ah64_', seen = {};
      for (const c of ['paint', 'grey', 'basecolor', 'normal', 'ao', 'roughness', 'metallic', 'emissive', 'heatmask']) seen[c] = (await sample(`v.pose('Parked'); v.look('Side', 1); v.channel('${c}')`)).hash;
      ok(new Set(Object.values(seen)).size === 9, `${key}: all nine surface views differ`);
      const wire = await p.evaluate(() => { const v = viewer; v.channel('paint'); v.surf.wire(true, ''); const n = v.surf.wires.length; v.surf.wire(false, ''); return n; });
      ok(wire > 50, `${key}: wireframe covers the model`, `${wire} meshes`);
      const blade = await p.evaluate(pre => { const v = viewer, m = v.ac.parts[pre + 'main_blade_1'].meshes[0]; return !!m.userData.lit.userData.heat?.isTexture && !!v.ac.parts[pre + 'fuselage'].meshes[0].userData.lit.userData.heat?.isTexture; }, pre);
      ok(blade, `${key}: heat masks are linked, blades included`);
      const T = {};
      for (const mode of ['white', 'black']) {
        await p.evaluate(m => { const v = viewer; v.pose('Parked'); v.engine('flight'); v.ac.warm('flight', 0, true); v.thermal(m); v.step(0); }, mode);
        T[mode] = [await at(pre + 'exhaust_l', [-.4, .5, -3]), await at(pre + 'fuselage', [0, .1, -7])];
      }
      ok(T.white[0] > T.white[1] + .25, `${key}: white hot shows the exhaust brighter than the fuselage`, T.white.map(x => x.toFixed(2)).join(' against '));
      ok(Math.abs(T.white[0] + T.black[0] - 1) < .03, `${key}: black hot is its exact opposite`);
      const heat = await p.evaluate(() => { const v = viewer, h = p => Object.values(v.ac.parts).map(q => q.heat); v.ac.warm('off', 0, true); let worst = 0; const t = 30; for (let i = 0; i < 300; i++) v.ac.warm('flight', t / 300, false); for (const q of Object.values(v.ac.parts)) { const s = q.spec.heat, want = s.flight + (s.off - s.flight) * Math.exp(-t / s.tau_s); worst = Math.max(worst, Math.abs(q.heat - want)); } return worst; });
      ok(heat < 1e-4, `${key}: parts warm up at the rate in the spec`, `worst error ${heat.toExponential(1)}`);
      const rotor = await p.evaluate(() => { const v = viewer, b = v.surf.blades.main[0], q = []; v.thermal(''); for (const r of [0, 100]) { v.pose('Parked'); v.S.want.rpm = r; Object.assign(v.now, v.S.want); v.step(0); q.push([b.visible, v.surf.blur.main.mesh.visible]); } v.S.solid = true; v.step(0); q.push([b.visible, v.surf.blur.main.mesh.visible]); v.S.solid = false; return JSON.stringify(q); });
      ok(rotor === '[[true,false],[false,true],[true,false]]', `${key}: blades swap to blur at speed, and stay solid when asked`);
      const lamps = await p.evaluate(() => { const v = viewer, f = () => v.surf.lights.filter(l => l.kind !== 'strobe').map(l => l.m.emissiveIntensity); v.surf.lamps(true, .5); const a = f(); v.surf.lamps(false, .5); return [Math.min(...a), Math.max(...f()), v.surf.lights.length]; });
      ok(lamps[0] > 0 && lamps[1] === 0, `${key}: aircraft lights switch on and off`, `${lamps[2]} light materials`);
      const opt = await p.evaluate(() => { const v = viewer, bad = []; for (const i of document.querySelectorAll('#fit input')) { const o = i.id.slice(4), vis = () => Object.values(v.ac.parts).filter(q => q.spec.optional === o).every(q => q.node.visible === i.checked); i.click(); if (!vis()) bad.push(o); document.getElementById(i.id).click(); } return bad; });
      ok(!opt.length, `${key}: optional parts switch on and off`, opt.join());
      const pick = await p.evaluate(pre => { const v = viewer; v.pose('Parked'); Object.assign(v.now, v.S.want); v.step(0); v.look('Side', 1); v.camera.updateMatrixWorld(); const m = new v.THREE.Vector3(1, 1.5, 0).applyMatrix4(v.ac.group.matrixWorld).project(v.camera), r = document.getElementById('view').getBoundingClientRect(); return v.partAt(r.left + (m.x + 1) / 2 * r.width, r.top + (1 - m.y) / 2 * r.height); }, pre);
      ok(pick.startsWith(pre), `${key}: clicking finds a part`, pick);
    }
    ok(!errors.length, 'no browser errors', errors[0] ?? '');
  },

  async layout(browser, port) {
    for (const [w, h, scheme] of [[390, 780, 'dark'], [720, 900, 'light'], [1440, 860, 'dark']]) {
      const [p, errors] = await page(browser, port, w, h, { colorScheme: scheme, hash: '#ah64e' });
      const r = await p.evaluate(() => {
        const cut = [], c = document.createElement('canvas');
        for (const t of ['move', 'surface', 'thermal', 'parts']) { viewer.tab(t); for (const b of document.querySelectorAll('#panel button, #pick button')) if (b.offsetParent && b.scrollWidth > b.clientWidth + 1) cut.push(b.textContent); }
        return { key: viewer.S.key, side: document.documentElement.scrollWidth - innerWidth, stage: document.getElementById('stage').clientHeight / innerHeight, small: [...document.querySelectorAll('button')].filter(b => b.offsetParent && b.offsetHeight < 44).length, cut };
      });
      ok(r.key === 'ah64e', `${w} px: a link ending in #ah64e opens the Apache`);
      ok(r.side <= 0 && r.stage > .5 && !r.small && !r.cut.length, `${w} px wide, ${scheme}: nothing cut off or too small to tap`, r.cut.join());
      ok(!errors.length, `${w} px: no browser errors`, errors[0] ?? '');
      await p.close();
    }
  },
};

(async () => {
  const only = process.argv[2];
  if (!only) {
    const runs = await Promise.all(GROUPS.map(g => new Promise(res => { let out = ''; const c = spawn(process.execPath, [__filename, g]); c.stdout.on('data', d => out += d); c.stderr.on('data', d => out += d); c.on('close', code => res([g, out, code])); })));
    for (const [g, out] of runs) console.log(g + '\n' + out.trimEnd());
    const failed = runs.filter(r => r[2]).length;
    console.log(failed ? `${failed} group(s) with failures` : 'ALL VIEWER CHECKS PASSED');
    process.exit(failed ? 1 : 0);
  }
  const server = http.createServer((q, r) => { const u = decodeURI(q.url.split('?')[0]), f = path.join(root, u === '/' ? 'index.html' : u); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPES[path.extname(f)] ?? 'application/octet-stream' }); r.end(d); }); });
  await new Promise(r => server.listen(0, r));
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try { await groups[only](browser, server.address().port); } catch (e) { bad++; console.log('  FAIL  ' + e.stack.slice(0, 700)); }
  await browser.close(); process.exit(bad ? 1 : 0);
})();
