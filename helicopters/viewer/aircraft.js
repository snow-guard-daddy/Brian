// Loads one helicopter and poses it from the shared spec. Nothing about the aircraft is written here:
// bones, axes, limits and heat all come from shared/helo_spec.json, the file Blender and Unreal also use.
import * as THREE from 'three';
import { GLTFLoader } from './lib/GLTFLoader.js';

const RAD = Math.PI / 180;
const toGltf = ([x, y, z]) => new THREE.Vector3(x, z, -y);       // spec frame (+X forward, +Y left, +Z up) to glTF
const Y = new THREE.Vector3(0, 1, 0);
const q1 = new THREE.Quaternion(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), m1 = new THREE.Matrix4();

async function download(url, onBytes) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url} gave error ${res.status}`);
  const parts = [], reader = res.body.getReader();
  let n = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value); n += value.length; onBytes(n);
  }
  const all = new Uint8Array(n);
  let at = 0;
  for (const p of parts) { all.set(p, at); at += p.length; }
  return all.buffer;
}

function shrink(tex, cap) {                                      // phones: smaller textures, or the browser runs out of memory
  const im = tex.image;
  if (!im || im.width <= cap) return;
  const c = document.createElement('canvas');
  c.width = c.height = cap;
  c.getContext('2d').drawImage(im, 0, 0, cap, cap);
  tex.source = new THREE.Source(c);
  tex.needsUpdate = true;
}

export class Aircraft {
  static async load(key, spec, { cap = 4096, onBytes = () => {} } = {}) {
    const buf = await download(`export/glb/${key}.glb`, onBytes);
    const saved = self.createImageBitmap;
    self.createImageBitmap = undefined;                          // makes the loader use <img>, which hosted pages allow
    let gltf;
    try { gltf = await new GLTFLoader().parseAsync(buf, ''); } finally { self.createImageBitmap = saved; }
    const a = new Aircraft(key, spec, gltf);
    await a.collect(cap);
    return a;
  }

  constructor(key, spec, gltf) {
    this.key = key; this.spec = spec.aircraft[key]; this.gltf = gltf;
    this.dim = Object.fromEntries(Object.entries(this.spec.dimensions).map(([k, v]) => [k, v.value]));
    this.prefix = this.spec.part_prefix;
    this.group = new THREE.Group();                              // carries height and attitude; the model inside stays in its own frame
    this.group.add(gltf.scene);
    this.bones = {}; this.channels = {}; this.parts = {};
    gltf.scene.updateMatrixWorld(true);
    for (const b of this.spec.bones) {
      const o = gltf.scene.getObjectByName(b.name);
      if (!o) throw new Error(`Bone ${b.name} is missing from ${key}.glb`);
      const inv = o.getWorldQuaternion(new THREE.Quaternion()).invert();
      this.bones[b.name] = {
        spec: b, o, pos: o.position.clone(), quat: o.quaternion.clone(), world: o.matrixWorld.clone(),
        dofs: b.dofs.map(d => ({ ...d, local: toGltf(d.axis).applyQuaternion(inv).normalize() })),
      };
      for (const d of b.dofs) (this.channels[d.channel] ??= { ...d, bones: [] }).bones.push(b.name);
    }
    this.links = this.spec.bones.filter(b => b.aim_at).map(b => {
      const horn = toGltf(b.aim_point), blade = this.bones[b.aim_at];
      return { link: this.bones[b.name], blade, local: horn.clone().applyMatrix4(blade.world.clone().invert()), length: horn.distanceTo(toGltf(b.head)) };
    });
    this.bladeAzimuth = Object.fromEntries(this.spec.bones.filter(b => /^main_blade_\d_flap$/.test(b.name)).map(b => [b.name, b.azimuth_deg]));
  }

  async collect(cap) {
    const parser = this.gltf.parser, seen = new Set();
    for (const p of this.spec.parts) {
      const node = this.gltf.scene.getObjectByName(p.name);
      if (!node) throw new Error(`Part ${p.name} is missing from ${this.key}.glb`);
      const meshes = [];
      node.traverse(o => { if (o.isMesh) meshes.push(o); });
      this.parts[p.name] = { spec: p, node, meshes, heat: p.heat.off, tris: meshes.reduce((n, m) => n + m.geometry.index.count / 3, 0) };
      for (const m of meshes) {
        m.frustumCulled = false; m.castShadow = m.receiveShadow = p.render !== 'fx' && p.render !== 'glass';
        m.userData.part = p.name; m.userData.lit = m.material;
        const i = m.material.userData.heatmask_texture;
        if (i !== undefined) m.material.userData.heat ??= await parser.getDependency('texture', i);
      }
    }
    for (const { meshes } of Object.values(this.parts)) for (const m of meshes) {
      const x = m.material;
      for (const t of [x.map, x.normalMap, x.roughnessMap, x.metalnessMap, x.aoMap, x.emissiveMap, x.userData.heat]) {
        if (!t || seen.has(t)) continue;
        seen.add(t); shrink(t, cap); t.anisotropy = 8;
      }
    }
    this.textures = seen;
  }

  // Blender's rig.drive: each channel turns or slides its bone about the axis given in the spec, on top of the rest pose.
  // Every angle is in degrees, spins included; slides are in metres. Returns blade pitch per blade, in degrees.
  pose(values) {
    for (const b of Object.values(this.bones)) {
      b.o.quaternion.copy(b.quat); b.o.position.copy(b.pos);
      for (const d of b.dofs) {
        const v = values[d.channel];
        if (!v) continue;
        if (d.type === 'translate') b.o.position.add(v1.copy(d.local).multiplyScalar(v).applyQuaternion(b.quat));
        else b.o.quaternion.multiply(q1.setFromAxisAngle(d.local, v * RAD));
      }
    }
    this.group.updateMatrixWorld(true);
    return this.solveLinks();
  }

  // Blender's rig.solve_links: find the blade pitch that keeps each pitch link at its true length, then aim the link at the horn.
  solveLinks() {
    return this.links.map(({ link, blade, local, length }) => {
      const base = v1.setFromMatrixPosition(link.o.matrixWorld).clone(), m = blade.o.matrixWorld.clone();
      const at = deg => v2.copy(local).applyMatrix4(m1.makeRotationY(deg * RAD)).applyMatrix4(m);
      let lo = -30, hi = 45;
      for (let i = 0; i < 40; i++) {
        const mid = (lo + hi) / 2;
        if (at(mid).distanceTo(base) < length) lo = mid; else hi = mid;
      }
      blade.o.quaternion.copy(blade.quat).multiply(q1.setFromAxisAngle(Y, lo * RAD));
      const aim = at(lo).sub(base).normalize().transformDirection(m1.copy(link.o.matrixWorld).invert());
      link.o.quaternion.copy(link.quat).multiply(q1.setFromUnitVectors(Y, aim));
      blade.o.updateMatrixWorld(true); link.o.updateMatrixWorld(true);
      return lo;
    });
  }

  // Sit on the wheels: find the pitch and height that put main and tail wheels on y = 0, so squeezing the gear lowers the aircraft.
  stand(height, attitude) {
    const g = this.group;
    g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); g.updateMatrixWorld(true);
    const w = n => v1.setFromMatrixPosition(this.bones[n].o.matrixWorld).clone();
    const M = w('wheel_main_l'), T = w('wheel_tail');
    M.y -= this.dim.main_wheel_radius; T.y -= this.dim.tail_wheel_radius;
    const air = THREE.MathUtils.smoothstep(height, 0, 1);
    const a = -Math.atan2(M.y - T.y, M.x - T.x) * (1 - air) + attitude * RAD * air;
    g.rotation.z = a;
    const low = p => p.x * Math.sin(a) + p.y * Math.cos(a);
    g.position.y = height - Math.min(low(M), low(T));
    g.updateMatrixWorld(true);
  }

  // Thermal response from the spec: heat += (target - heat) * (1 - exp(-dt / tau))
  warm(state, dt, instant) {
    let moving = false;
    for (const p of Object.values(this.parts)) {
      const target = p.spec.heat[state], k = instant ? 1 : 1 - Math.exp(-dt / p.spec.heat.tau_s);
      p.heat += (target - p.heat) * k;
      if (Math.abs(target - p.heat) > .0015) moving = true;
    }
    return moving;
  }

  options() { return [...new Set(this.spec.parts.map(p => p.optional).filter(Boolean))]; }

  dispose() {
    for (const p of Object.values(this.parts)) for (const m of p.meshes) m.geometry.dispose();
    for (const t of this.textures) t.dispose();
  }
}
