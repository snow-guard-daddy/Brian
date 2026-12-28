// What the surface shows: finished paint, one texture channel, plain grey, or heat. Plus the rotor blur and see-through glass.
import * as THREE from 'three';

export const CHANNELS = { paint: 'Finished', grey: 'Plain grey', basecolor: 'Base colour', normal: 'Normal', ao: 'Occlusion', roughness: 'Roughness', metallic: 'Metallic', emissive: 'Emissive', heatmask: 'Heat mask' };
const MODE = { basecolor: 0, normal: 1, ao: 2, roughness: 3, metallic: 4, emissive: 5, heatmask: 6, thermal: 7 };
const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
const shared = { mode: { value: 0 }, black: { value: 0 } };       // uniforms every inspection material reads
const grey = new THREE.MeshStandardMaterial({ color: 0x8f8f8c, roughness: .55 });

const VERT = `
#include <common>
#include <skinning_pars_vertex>
varying vec2 vUv2; varying vec3 vN, vV;
void main() {
  vUv2 = uv;
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <skinning_vertex>
  vec4 mv = modelViewMatrix * vec4(transformed, 1.);
  vN = normalMatrix * objectNormal; vV = -mv.xyz;
  gl_Position = projectionMatrix * mv;
}`;
const FRAG = `
uniform sampler2D tBase, tNormal, tOrm, tEmis, tHeat;
uniform vec3 tint; uniform int mode; uniform float heat, black, hasOrm, hasNormal, hasEmis, hasHeat;
varying vec2 vUv2; varying vec3 vN, vV;
void main() {
  vec3 c;
  vec4 orm = hasOrm > .5 ? texture2D(tOrm, vUv2) : vec4(1., .05, 0., 1.);
  if (mode == 0) c = pow(texture2D(tBase, vUv2).rgb * tint, vec3(1. / 2.2));
  else if (mode == 1) c = hasNormal > .5 ? texture2D(tNormal, vUv2).rgb : vec3(.5, .5, 1.);
  else if (mode == 2) c = vec3(orm.r);
  else if (mode == 3) c = vec3(orm.g);
  else if (mode == 4) c = vec3(orm.b);
  else if (mode == 5) c = hasEmis > .5 ? pow(texture2D(tEmis, vUv2).rgb, vec3(1. / 2.2)) : vec3(0.);
  else {
    float mask = hasHeat > .5 ? texture2D(tHeat, vUv2).r : .5;
    if (mode == 6) c = vec3(mask);
    else {
      // heat shown = part heat * (0.5 + mask). The slight falloff at grazing angles keeps the shape readable.
      float h = heat * (.5 + mask) * mix(.80, 1., abs(dot(normalize(vN), normalize(vV))));
      c = vec3(clamp(black > .5 ? 1. - h : h, 0., 1.));
    }
  }
  gl_FragColor = vec4(c, 1.);
}`;

function inspector(mesh, part) {
  const m = mesh.userData.lit;
  const mat = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, side: m.side,
    uniforms: {
      mode: shared.mode, black: shared.black, tint: { value: m.color ?? new THREE.Color(1, 1, 1) },
      tBase: { value: m.map ?? white }, tNormal: { value: m.normalMap ?? white }, tOrm: { value: m.roughnessMap ?? white }, tEmis: { value: m.emissiveMap ?? white }, tHeat: { value: m.userData.heat ?? white },
      hasOrm: { value: +!!m.roughnessMap }, hasNormal: { value: +!!m.normalMap }, hasEmis: { value: +!!m.emissiveMap }, hasHeat: { value: +!!m.userData.heat },
      heat: { value: 0 },
    },
  });
  mat.onBeforeRender = () => {};
  mesh.onBeforeRender = () => { mat.uniforms.heat.value = part.heat; mat.uniformsNeedUpdate = true; };
  return mat;
}

// Glass fades its tint, but never its reflections.
function clearGlass(m) {
  m.depthWrite = false;
  m.onBeforeCompile = s => {
    s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `
      float shine = max3(totalSpecular), a2 = clamp(diffuseColor.a + shine, 0., 1.);
      outgoingLight = (totalDiffuse * diffuseColor.a + totalSpecular + totalEmissiveRadiance) / max(a2, .001);
      diffuseColor.a = a2;
      #include <opaque_fragment>`);
  };
}

// The blur disc: each blade becomes a soft wedge as wide as it travels in one frame, thinned so the same blade area is spread over it.
function blurMaterial(angles, chord, inner, outer) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true,
    uniforms: { ang: { value: angles }, chord: { value: chord }, span: { value: new THREE.Vector2(inner, outer) }, smear: { value: .4 }, cone: { value: 0 }, amount: { value: 0 }, light: { value: 1 }, heat: { value: -1 }, black: shared.black },
    vertexShader: `uniform float cone; varying vec3 vP;
      void main() { vP = position; vec3 p = position; p.y += length(p.xz) * tan(cone); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`,
    fragmentShader: `uniform float ang[4]; uniform float chord, smear, amount, light, heat, black; uniform vec2 span; varying vec3 vP;
      void main() {
        float r = length(vP.xz), t = atan(vP.z, vP.x), a = 0.;
        for (int i = 0; i < 4; i++) {
          float d = abs(mod(t - ang[i] + 3.14159265, 6.2831853) - 3.14159265), w = smear * .5 + chord * .5 / r;
          a = max(a, (1. - smoothstep(w * .55, w, d)) * min(.92, chord / (r * max(smear, .001))));
        }
        a = mix(a, a * .55 + .12 * chord * 2. / r, .4) * smoothstep(span.x, span.x * 1.25, r) * (1. - smoothstep(span.y * .985, span.y, r));
        vec3 c = vec3(.022, .023, .021) * light;
        if (heat >= 0.) c = vec3(black > .5 ? 1. - heat : heat);
        gl_FragColor = vec4(c, a * amount);
        if (heat < 0.) { gl_FragColor.rgb = pow(gl_FragColor.rgb, vec3(1. / 2.2)); }
      }`,
  });
}

export class Surface {
  constructor(ac) {
    this.ac = ac; this.lights = []; this.blades = { main: [], tail: [] }; this.blur = {}; this.wires = [];
    const done = new Set();
    for (const [name, p] of Object.entries(ac.parts)) {
      const rotor = /main_blade_\d/.test(name) ? 'main' : /tail_blade_\d/.test(name) ? 'tail' : null;
      for (const m of p.meshes) {
        if (rotor) { const c = m.material.clone(); c.userData = { ...m.material.userData }; m.userData.lit = m.material = c; this.blades[rotor].push(m); }
        const lit = m.userData.lit, light = lit.name.split('_light_')[1];
        if (done.has(lit)) continue;
        done.add(lit);
        if (light) { lit.userData.full = light === 'searchlight' ? 3 : lit.emissiveIntensity; lit.emissive.set(0xffffff); this.lights.push({ kind: light, m: lit }); }
        if (p.spec.render === 'glass') clearGlass(lit);
      }
    }
    for (const kind of ['main', 'tail']) this.addBlur(kind);
  }

  addBlur(kind) {
    const ac = this.ac, p = ac.parts[`${ac.prefix}${kind}_rotor_blur`], skin = p.meshes[0], hub = ac.bones[`${kind}_rotor_hub`];
    const inv = hub.world.clone().invert(), v = new THREE.Vector3();
    const angles = ac.spec.bones.filter(b => (kind === 'main' ? /^main_blade_\d_flap$/ : /^tail_blade_\d$/).test(b.name)).map(b => {
      v.setFromMatrixPosition(ac.bones[b.name].world).applyMatrix4(inv); return Math.atan2(v.z, v.x);
    });
    const R = ac.dim[`${kind}_rotor_diameter`] / 2;
    const mesh = new THREE.Mesh(skin.geometry.clone().applyMatrix4(inv), blurMaterial(angles, ac.dim[`${kind}_rotor_chord`], R * (kind === 'main' ? .13 : .12), R));
    mesh.frustumCulled = false; mesh.renderOrder = 5; mesh.visible = false;
    mesh.userData.part = p.spec.name;
    hub.o.add(mesh);
    skin.visible = false;
    this.blur[kind] = { mesh, part: p };
  }

  // rpm in rev/min. Blades hand over to the blur once they travel far enough per frame to flicker.
  spin(kind, rpm, cone, solid, light, thermal) {
    const smear = rpm * 6 / 60 * Math.PI / 180, k = solid ? 0 : THREE.MathUtils.smoothstep(smear, .10, .26), { mesh, part } = this.blur[kind], u = mesh.material.uniforms;
    mesh.visible = k > 0;
    u.amount.value = k; u.smear.value = Math.min(smear * .8, .62); u.cone.value = cone * Math.PI / 180; u.light.value = light; u.heat.value = thermal ? part.heat : -1;
    for (const m of this.blades[kind]) {
      m.visible = k < 1; m.castShadow = k < .5;
      const x = m.userData.lit;
      if (x.transparent !== k > 0) { x.transparent = k > 0; x.needsUpdate = true; }
      x.opacity = 1 - k;
    }
  }

  show(channel, thermal) {                                       // thermal: '', 'white' or 'black'
    shared.black.value = +(thermal === 'black');
    shared.mode.value = thermal ? MODE.thermal : MODE[channel] ?? 0;
    for (const p of Object.values(this.ac.parts)) {
      const glass = p.spec.render === 'glass';
      for (const m of p.meshes) {
        if (p.spec.render === 'fx') continue;
        // Long-wave infrared does not pass through window glass, so in thermal the windows are solid.
        const plain = !thermal && (channel === 'paint' || channel === 'grey');
        m.material = plain ? (channel === 'grey' && !glass ? grey : m.userData.lit) : (m.userData.inspect ??= inspector(m, p));
        m.userData.hideGlass = glass && !plain && !thermal;
      }
    }
  }

  wire(on, only) {                                               // only: outline a single part
    for (const w of this.wires) { w.removeFromParent(); w.material.dispose(); }
    this.wires = [];
    for (const [name, p] of Object.entries(this.ac.parts)) {
      if (!(on || only === name) || p.spec.render === 'fx') continue;
      for (const m of p.meshes) {
        const w = new (m.isSkinnedMesh ? THREE.SkinnedMesh : THREE.Mesh)(m.geometry, new THREE.MeshBasicMaterial({ wireframe: true, transparent: true, opacity: only === name ? .55 : .22, color: only === name ? 0xd5de3a : 0x0b0c0a, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false }));
        if (m.isSkinnedMesh) w.bind(m.skeleton, m.bindMatrix);
        w.frustumCulled = false; w.renderOrder = 6; w.raycast = () => {};
        m.parent.add(w); this.wires.push(w); w.userData.of = m;
      }
    }
  }

  lamps(on, t) {
    for (const { kind, m } of this.lights) {
      const beat = kind === 'strobe' ? +(t % 1.2 < .09) * 5 : 1;
      m.emissiveIntensity = on ? m.userData.full * .3 * beat : 0;
    }
  }
}
