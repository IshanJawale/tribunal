// The throne hall behind the page. Decoration only: the page works without it (C28).
// It listens for "tribunal:seat" events and never learns what a judge decided (C29).
import * as T from "/static/vendor/three.min.js";

const STILL = matchMedia("(prefers-reduced-motion: reduce)");
const FROST = 0xa9c4dc;
const EMBER = 0xff8a35;
const NIGHT = 0x0f161e;

// Seat positions: the defence left of the aisle, the prosecution right, the judges ahead.
const FIRES = {
  "jon-snow": [-4.3, 0, 2.6],
  "tyrion-lannister": [-4.3, 0, -3.4],
  "daenerys-targaryen": [4.3, 0, 2.6],
  "grey-worm": [4.3, 0, -3.4],
  "judge-a": [-3.1, 0.35, -9.2],
  "judge-b": [0, 0.35, -8.4],
  "judge-c": [3.1, 0.35, -9.2],
};
const HEAT = { waiting: 0.31, working: 0.55, ok: 1, failed: 0, not_run: 0 };

// A repeatable random source, so the hall is the same ruin on every visit.
let seed = 7;
const rnd = (min = 0, max = 1) => {
  seed = (seed * 16807) % 2147483647;
  return min + (max - min) * (seed / 2147483647);
};

const canvas = document.querySelector("#hall");
const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.5;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFShadowMap;

const scene = new T.Scene();
scene.background = new T.Color(NIGHT);
scene.fog = new T.FogExp2(NIGHT, 0.021);
const camera = new T.PerspectiveCamera(42, 1, 0.1, 160);
const clock = { t: 0, last: 0 };
const time = { value: 0 };

/* ---------- materials ---------- */

function stoneTexture(slabs) {
  const size = 1024;
  const sheet = document.createElement("canvas");
  sheet.width = sheet.height = size;
  const g = sheet.getContext("2d");
  g.fillStyle = "#808080";
  g.fillRect(0, 0, size, size);
  for (let i = 0; i < 9000; i += 1) {
    const v = Math.round(rnd(70, 180));
    g.fillStyle = `rgba(${v},${v},${v},${rnd(0.03, 0.16)})`;
    const r = rnd(1, 16);
    g.beginPath();
    g.ellipse(rnd(0, size), rnd(0, size), r, r * rnd(0.3, 1), rnd(0, 3), 0, 7);
    g.fill();
  }
  if (slabs) {
    const step = size / 4;
    for (let row = 0; row < 4; row += 1) {
      for (let col = 0; col < 4; col += 1) {
        const x = col * step + (row % 2 ? step / 2 : 0);
        const v = Math.round(rnd(60, 190));
        g.fillStyle = `rgba(${v},${v},${v},.28)`;
        g.fillRect(x, row * step, step, step);
        g.fillRect(x - size, row * step, step, step);
        g.strokeStyle = "rgba(0,0,0,.85)";
        g.lineWidth = 5;
        g.strokeRect(x, row * step, step, step);
        g.strokeRect(x - size, row * step, step, step);
      }
    }
  }
  g.strokeStyle = "rgba(10,10,10,.42)";
  for (let i = 0; i < 9; i += 1) {
    let x = rnd(0, size);
    let y = rnd(0, size);
    g.lineWidth = rnd(0.8, 2.6);
    g.beginPath();
    g.moveTo(x, y);
    for (let k = 0; k < 9; k += 1) g.lineTo((x += rnd(-42, 42)), (y += rnd(-8, 46)));
    g.stroke();
  }
  const texture = new T.CanvasTexture(sheet);
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.anisotropy = 8;
  return texture;
}

const slabs = stoneTexture(true);
slabs.repeat.set(5, 11);
const rough = stoneTexture(false);
rough.repeat.set(2, 4);
const masonry = stoneTexture(true);
masonry.repeat.set(11, 2.6);
const floorStone = new T.MeshStandardMaterial({
  color: 0x434c56, map: slabs, bumpMap: slabs, bumpScale: 1.6, roughnessMap: slabs, roughness: 0.72, metalness: 0.08,
});
const stone = new T.MeshStandardMaterial({
  color: 0x7d8893, map: rough, bumpMap: rough, bumpScale: 3, roughness: 0.93,
});
const wallStone = new T.MeshStandardMaterial({ color: 0x6c7782, map: masonry, bumpMap: masonry, bumpScale: 2, roughness: 0.95 });
const steel = new T.MeshStandardMaterial({ color: 0x8b949e, metalness: 0.92, roughness: 0.36 });
const iron = new T.MeshStandardMaterial({ color: 0x23272c, metalness: 0.8, roughness: 0.55 });

// Something for the steel to reflect: cold sky above, a little fire below.
function reflections() {
  const room = new T.Scene();
  room.background = new T.Color(0x0b1016);
  const panel = (color, power, position, scale) => {
    const mesh = new T.Mesh(new T.PlaneGeometry(1, 1),
      new T.MeshBasicMaterial({ color: new T.Color(color).multiplyScalar(power), side: T.DoubleSide }));
    mesh.position.set(...position);
    mesh.scale.set(...scale, 1);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  };
  panel(FROST, 5, [0, 9, -3], [7, 5]);
  panel(FROST, 1.6, [-9, 2, 0], [2, 8]);
  panel(FROST, 1.6, [9, 2, 0], [2, 8]);
  panel(EMBER, 1.4, [0, -4, 9], [12, 2]);
  const generator = new T.PMREMGenerator(renderer);
  const map = generator.fromScene(room, 0.03).texture;
  generator.dispose();
  return map;
}
scene.environment = reflections();
scene.environmentIntensity = 0.34;

/* ---------- the ruin ---------- */

const dummy = new T.Object3D();
function many(geometry, material, places, shadow = true) {
  const mesh = new T.InstancedMesh(geometry, material, places.length);
  places.forEach(({ p, r = [0, 0, 0], s = [1, 1, 1] }, i) => {
    dummy.position.set(...p);
    dummy.rotation.set(...r);
    dummy.scale.set(...s);
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
  });
  mesh.castShadow = mesh.receiveShadow = shadow;
  mesh.frustumCulled = false;
  scene.add(mesh);
  return mesh;
}

// A clustered column: a lathe whose radius ripples into shafts. A broken one ends jagged.
function columnGeometry(height, broken) {
  const profile = [[1.25, 0], [1.25, 0.35], [1.02, 0.55], [1.02, 0.8], [0.8, 1], [0.74, 1.4]];
  for (let i = 1; i < 10; i += 1) profile.push([0.74, 1.4 + ((height - 2.6) * i) / 9]);
  if (!broken) profile.push([0.82, height - 0.9], [1.08, height - 0.4], [1.2, height]);
  const g = new T.LatheGeometry(profile.map(([x, y]) => new T.Vector2(x, y)), 48);
  const at = g.attributes.position;
  for (let i = 0; i < at.count; i += 1) {
    const [x, y, z] = [at.getX(i), at.getY(i), at.getZ(i)];
    const angle = Math.atan2(z, x);
    const ripple = y > 0.9 && y < height - 0.7 ? 1 + 0.13 * Math.abs(Math.cos(angle * 4)) : 1;
    const jag = broken && y > height - 2.6 ? Math.sin(angle * 3 + height) * 0.8 + Math.sin(angle * 7) * 0.35 : 0;
    at.setXYZ(i, x * ripple, y + jag, z * ripple);
  }
  g.computeVertexNormals();
  return g;
}

const ROWS = [8, 2, -4, -10, -16, 14, 20];
const whole = [];
const ruined = [];
for (const z of ROWS) {
  for (const side of [-1, 1]) {
    const broken = (z === 2 && side === 1) || (z === -4 && side === -1) || (z === 14 && side === -1);
    (broken ? ruined : whole).push({ p: [side * 7.6, 0, z], r: [0, rnd(0, 6), 0] });
  }
}
many(columnGeometry(13, false), stone, whole);
many(columnGeometry(7.4, true), stone, ruined);

// Pointed ribs across the nave. The roof between them is gone.
const rib = (side, reach) => {
  const points = [];
  for (let i = 0; i <= 10; i += 1) {
    const u = (i / 10) * reach;
    points.push(new T.Vector3(side * 7.6 * (1 - u ** 1.35), 13 + 6 * Math.sin((u * Math.PI) / 2), 0));
  }
  return new T.TubeGeometry(new T.CatmullRomCurve3(points), 20, 0.5, 4);
};
for (const [z, left, right] of [[20, 1, 1], [14, 0, 0.7], [8, 1, 1], [2, 0.55, 0], [-4, 0, 0.62], [-10, 0.8, 0.5], [-16, 1, 1]]) {
  for (const [side, reach] of [[-1, left], [1, right]]) {
    if (!reach) continue;
    const mesh = new T.Mesh(rib(side, reach), stone);
    mesh.position.z = z;
    mesh.castShadow = true;
    scene.add(mesh);
  }
}

const floor = new T.Mesh(new T.PlaneGeometry(34, 74), floorStone);
floor.rotation.x = -Math.PI / 2;
floor.position.z = 4;
floor.receiveShadow = true;
scene.add(floor);

// Outer walls, with tall lancet windows of cold light behind the columns.
function lancet(width, height) {
  const s = new T.Shape();
  s.moveTo(-width / 2, 0);
  s.lineTo(-width / 2, height * 0.72);
  s.quadraticCurveTo(-width / 2, height * 0.9, 0, height);
  s.quadraticCurveTo(width / 2, height * 0.9, width / 2, height * 0.72);
  s.lineTo(width / 2, 0);
  return new T.ShapeGeometry(s, 10);
}
const glass = new T.ShaderMaterial({
  transparent: true, depthWrite: false, side: T.DoubleSide,
  vertexShader: `varying vec3 v; varying float far; void main(){ v=position; vec4 q=vec4(position,1.);
    #ifdef USE_INSTANCING
    q=instanceMatrix*q;
    #endif
    vec4 m=modelViewMatrix*q; far=-m.z; gl_Position=projectionMatrix*m; }`,
  fragmentShader: `varying vec3 v; varying float far; void main(){
    float bar=smoothstep(.03,.07,abs(v.x))*smoothstep(.05,.09,abs(fract(v.y/1.5)-.5));
    float up=smoothstep(0.,8.5,v.y);
    gl_FragColor=vec4(mix(vec3(.10,.17,.24),vec3(.42,.58,.72),up)*mix(.25,1.,bar), .9*exp(-far*.014)); }`,
});
const windows = [];
for (const z of [17, 11, 5, -1, -7, -13]) {
  for (const side of [-1, 1]) windows.push({ p: [side * 12.4, 2.6, z], r: [0, -side * (Math.PI / 2), 0] });
  many(lancet(2.2, 8.5), glass, windows.splice(0), false);
}
for (const side of [-1, 1]) {
  const wall = new T.Mesh(new T.PlaneGeometry(74, 17), wallStone);
  wall.position.set(side * 12.6, 8.5, 4);
  wall.rotation.y = -side * (Math.PI / 2);
  scene.add(wall);
}

// The far wall: a great round window, seven spokes, and open sky.
const face = new T.Shape();
face.moveTo(-15, 0);
face.lineTo(-15, 15);
[[-11, 17], [-9, 15.6], [-6, 18.6], [-2, 17.4], [1, 19.4], [4, 17], [8, 18.8], [10, 15.4], [15, 16.4]]
  .forEach(([x, y]) => face.lineTo(x, y));
face.lineTo(15, 0);
const eye = new T.Path();
eye.absarc(0, 10.4, 4.5, 0, Math.PI * 2, true);
face.holes.push(eye);
const farWall = new T.Mesh(new T.ShapeGeometry(face, 48), new T.MeshStandardMaterial({ color: 0x59646f, map: rough, roughness: 0.95 }));
farWall.position.z = -20;
scene.add(farWall);

const tracery = new T.Group();
tracery.position.set(0, 10.4, -19.8);
for (const [radius, tube] of [[4.55, 0.26], [1.15, 0.12], [3.1, 0.07]]) {
  tracery.add(new T.Mesh(new T.TorusGeometry(radius, tube, 8, 72), iron));
}
for (let i = 0; i < 7; i += 1) {
  const spoke = new T.Mesh(new T.BoxGeometry(0.13, 3.4, 0.13), iron);
  const angle = (i / 7) * Math.PI * 2;
  spoke.position.set(Math.sin(angle) * 2.83, Math.cos(angle) * 2.83, 0);
  spoke.rotation.z = -angle;
  tracery.add(spoke);
}
scene.add(tracery);

const NOISE = `
  float hash(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
  float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
  float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*noise(p); p=mat2(1.6,1.2,-1.2,1.6)*p+17.; a*=.5; } return s; }`;
const UV = "varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }";

const sky = new T.Mesh(new T.PlaneGeometry(260, 150), new T.ShaderMaterial({
  uniforms: { t: time }, vertexShader: UV, depthWrite: false,
  fragmentShader: `uniform float t; varying vec2 vUv; ${NOISE} void main(){
    vec2 p=(vUv-vec2(.5,.508))*vec2(26.,15.);
    vec2 q=p*1.1+vec2(t*.035,t*.008); float cloud=fbm(q+1.7*vec2(fbm(q*.8+3.),fbm(q*.8+9.))); float halo=exp(-dot(p,p)*.55);
    vec3 c=mix(vec3(.045,.075,.11),vec3(.36,.48,.60),cloud*.75);
    c+=vec3(.62,.72,.80)*halo*(.35+.75*cloud);
    gl_FragColor=vec4(c,1.); }`,
}));
sky.position.set(0, 14, -56);
scene.add(sky);

/* ---------- the throne of swords ---------- */

for (let i = 0; i < 5; i += 1) {
  const step = new T.Mesh(new T.BoxGeometry(10 - i * 1.35, 0.36, 6.4 - i * 0.8), stone);
  step.position.set(0, 0.18 + i * 0.36, -14.2 - i * 0.18);
  step.castShadow = step.receiveShadow = true;
  scene.add(step);
}
const block = (w, h, d, x, y, z, tilt = 0) => {
  const mesh = new T.Mesh(new T.BoxGeometry(w, h, d), iron);
  mesh.position.set(x, y, z);
  mesh.rotation.x = tilt;
  mesh.castShadow = mesh.receiveShadow = true;
  scene.add(mesh);
};
block(1.9, 0.95, 1.5, 0, 2.25, -14.7);
block(1.5, 2.3, 0.3, 0, 3.6, -15.6, -0.08);
block(0.36, 0.7, 1.5, -1.05, 3, -14.7);
block(0.36, 0.7, 1.5, 1.05, 3, -14.7);

// One sword, point up, hilt at the origin: blade, guard, grip and pommel in one geometry.
function swordGeometry() {
  const at = [];
  const tri = (a, b, c) => at.push(...a, ...b, ...c);
  const prism = (w0, w1, d, y0, y1) => {
    const ring = (w, y) => [[w, y, 0], [0, y, d], [-w, y, 0], [0, y, -d]];
    const [low, high] = [ring(w0, y0), ring(w1, y1)];
    for (let i = 0; i < 4; i += 1) {
      const j = (i + 1) % 4;
      tri(low[i], high[i], low[j]);
      tri(low[j], high[i], high[j]);
    }
  };
  prism(0.075, 0.055, 0.022, 0.1, 2.5);
  prism(0.055, 0.002, 0.018, 2.5, 2.95);
  prism(0.3, 0.3, 0.05, 0.03, 0.11);
  prism(0.035, 0.035, 0.035, -0.42, 0.03);
  prism(0.07, 0.07, 0.07, -0.54, -0.42);
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.BufferAttribute(new Float32Array(at), 3));
  g.computeVertexNormals();
  return g;
}
const swords = [];
for (let layer = 0; layer < 6; layer += 1) {
  const count = 29 - layer * 3;
  for (let i = 0; i < count; i += 1) {
    const u = (i / (count - 1)) * 2 - 1;
    const lean = u * (1.42 - layer * 0.1) + rnd(-0.12, 0.12);
    const length = (1.62 - layer * 0.19 - Math.abs(u) * 0.42) * rnd(0.74, 1.14);
    swords.push({
      p: [u * 0.95, 3.25 + Math.cos(u * 1.4) * 0.75 - layer * 0.12, -15.75 + layer * 0.06],
      r: [-0.1 + rnd(-0.06, 0.06), rnd(-0.6, 0.6), -lean],
      s: [1.15, length, 1.15],
    });
  }
}
for (let row = 0; row < 2; row += 1) { // the back itself: blades side by side, hilts below the seat
  for (let i = 0; i < 14; i += 1) {
    const u = (i / 13) * 2 - 1;
    swords.push({
      p: [u * 0.86 + rnd(-0.03, 0.03), 2.05, -15.32 + row * 0.07],
      r: [-0.08, rnd(-0.6, 0.6), rnd(-0.07, 0.07) - u * 0.12],
      s: [1.5, (1.32 - row * 0.24 - u * u * 0.3) * rnd(0.88, 1.06), 1.3],
    });
  }
}
for (const side of [-1, 1]) {
  for (let i = 0; i < 24; i += 1) {
    swords.push({
      p: [side * rnd(0.95, 1.4), rnd(1.9, 2.7), rnd(-15.3, -14)],
      r: [rnd(0.5, 1.15), 0, -side * rnd(0.1, 0.85)],
      s: [1.1, rnd(0.4, 0.72), 1.1],
    });
  }
}
for (let i = 0; i < 24; i += 1) {
  const x = rnd(-4.6, 4.6);
  swords.push({
    p: [x, 0.75 + (Math.abs(x) < 3 ? 0.5 : 0), rnd(-13.6, -11.6) - (Math.abs(x) < 3 ? 0.8 : 0)],
    r: [rnd(-0.5, 0.5), rnd(0, 6), Math.PI + rnd(-0.5, 0.5)], s: [1, rnd(0.45, 0.62), 1],
  });
}
many(swordGeometry(), steel, swords);

// Fallen stone along the aisle's edges, clear of the walk to the throne.
const rubble = [];
for (let i = 0; i < 130; i += 1) {
  const side = rnd() > 0.5 ? 1 : -1;
  const size = rnd(0.08, 0.6) ** 1.4;
  rubble.push({
    p: [side * rnd(5.6, 11.5), size * 0.4, rnd(-17, 22)], r: [rnd(0, 6), rnd(0, 6), rnd(0, 6)],
    s: [size * 1.5, size, size * 1.2],
  });
}
many(new T.BoxGeometry(1, 1, 1), stone, rubble);

/* ---------- light ---------- */

scene.add(new T.HemisphereLight(0x8fabc8, 0x2a211b, 1.5));
const moon = new T.SpotLight(FROST, 900, 70, 0.42, 0.75, 1.7);
moon.position.set(5, 27, 1);
moon.target.position.set(0, 2, -13.5);
moon.castShadow = true;
moon.shadow.mapSize.set(2048, 2048);
moon.shadow.bias = -0.0006;
moon.shadow.camera.near = 6;
scene.add(moon, moon.target);
const back = new T.DirectionalLight(0x9fbdd8, 1.5);
back.position.set(0, 14, -30);
scene.add(back);
renderer.shadowMap.autoUpdate = false; // nothing that casts a shadow ever moves
renderer.shadowMap.needsUpdate = true;

const shafts = [];
for (const [x, z, width, lean, power] of [[2.4, -13, 5.4, 0.17, 0.5], [-3.6, -5, 3.4, -0.1, 0.22], [4.4, 3, 2.8, 0.2, 0.2]]) {
  const uniforms = { t: time, power: { value: power } };
  const shaft = new T.Mesh(new T.PlaneGeometry(width, 27), new T.ShaderMaterial({
    uniforms, vertexShader: UV, transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide,
    fragmentShader: `uniform float t,power; varying vec2 vUv; ${NOISE} void main(){
      float edge=pow(sin(vUv.x*3.14159),1.7); float fall=smoothstep(0.,.22,vUv.y)*mix(.35,1.,vUv.y);
      float dust=.55+.75*fbm(vec2(vUv.x*5.,vUv.y*2.2+t*.03));
      gl_FragColor=vec4(vec3(.50,.66,.80)*edge*fall*dust*power,1.); }`,
  }));
  shaft.position.set(x, 13, z);
  shaft.rotation.z = -lean;
  scene.add(shaft);
  shafts.push({ uniforms, power });
}

// Low mist, drifting between the columns.
for (const [z, height, power] of [[-17.5, 7, 0.5], [-6.5, 3.4, 0.2], [5.5, 2.6, 0.14]]) {
  const mist = new T.Mesh(new T.PlaneGeometry(26, height), new T.ShaderMaterial({
    uniforms: { t: time, power: { value: power } }, vertexShader: UV, transparent: true, depthWrite: false,
    fragmentShader: `uniform float t,power; varying vec2 vUv; ${NOISE} void main(){
      float n=fbm(vec2(vUv.x*7.+t*.05,vUv.y*2.-t*.02)); float ends=smoothstep(0.,.14,vUv.x)*smoothstep(1.,.86,vUv.x);
      gl_FragColor=vec4(.42,.54,.66,smoothstep(.25,.8,n)*pow(1.-vUv.y,1.6)*smoothstep(0.,.1,vUv.y)*ends*power); }`,
  }));
  mist.position.set(0, height / 2, z);
  scene.add(mist);
}

/* ---------- the seven fires ---------- */

const bowl = new T.LatheGeometry([[0.05, 1.18], [0.3, 1.2], [0.52, 1.36], [0.62, 1.62], [0.66, 1.64], [0.6, 1.66], [0.44, 1.5], [0, 1.46]]
  .map(([x, y]) => new T.Vector2(x, y)), 28);
const leg = new T.CylinderGeometry(0.035, 0.05, 1.5, 6);
const smokeAndFire = `
  uniform float t,heat,smoke,seed; varying vec2 vUv; ${NOISE}
  void main(){
    float x=(vUv.x-.5)*2., y=vUv.y;
    float n=fbm(vec2(x*1.7+seed,y*2.1-t*1.55)), m=fbm(vec2(x*3.6-seed,y*4.2-t*2.7));
    float tall=.16+.80*heat, h=y/tall;
    float sway=(n-.47)*1.25*h+(m-.47)*.42*h;
    float w=.47*(.38+.62*heat)*(1.-smoothstep(.0,1.06,h))*(1.+.35*sin(h*3.1));
    float body=smoothstep(w,w*.12,abs(x+sway))*smoothstep(1.02,.2,h+(m-.5)*.5)*step(.001,heat);
    body*=smoothstep(0.,.05,y)*smoothstep(1.,.7,abs(x));
    vec3 c=mix(vec3(.75,.09,.01),vec3(1.,.42,.07),smoothstep(.05,.55,body));
    c=mix(c,vec3(1.,.86,.52),smoothstep(.55,1.,body)*(1.-h*.55));
    float puff=fbm(vec2(x*2.2+seed,y*2.4-t*.42));
    float plume=smoothstep(.42,.72,puff)*smoothstep(.55,.0,abs(x+(puff-.5)*.9)*(.9-.3*y))*smoothstep(0.,.18,y)*smoothstep(1.,.35,y);
    vec3 grey=vec3(.16,.18,.21)*plume*smoke;
    gl_FragColor=vec4(c*body*1.75*(.55+.6*heat)+grey, body*.55+plume*smoke*.55); }`;
const GLOW = "uniform float heat; varying vec2 vUv; void main(){ float d=length(vUv-.5)*2.; float g=pow(max(0.,1.-d),2.6); gl_FragColor=vec4(vec3(1.,.40,.10)*g*heat*.55,1.); }";

const fires = Object.entries(FIRES).map(([role, [x, y, z]], index) => {
  const group = new T.Group();
  group.position.set(x, y, z);
  const dish = new T.Mesh(bowl, iron);
  dish.castShadow = true;
  group.add(dish);
  for (let i = 0; i < 3; i += 1) {
    const strut = new T.Mesh(leg, iron);
    const angle = (i / 3) * Math.PI * 2 + 0.5;
    strut.position.set(Math.cos(angle) * 0.34, 0.66, Math.sin(angle) * 0.34);
    strut.rotation.set(-Math.sin(angle) * 0.3, 0, Math.cos(angle) * 0.3);
    strut.castShadow = true;
    group.add(strut);
  }
  const uniforms = { t: time, heat: { value: 0 }, smoke: { value: 0 }, seed: { value: index * 7.3 } };
  const flame = new T.Mesh(new T.PlaneGeometry(2.1, 3.1), new T.ShaderMaterial({
    uniforms, vertexShader: UV, fragmentShader: smokeAndFire, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  }));
  flame.position.y = 3.02;
  const glow = new T.Mesh(new T.PlaneGeometry(6.4, 6.4), new T.ShaderMaterial({
    uniforms, vertexShader: UV, fragmentShader: GLOW, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  }));
  glow.position.y = 2.1;
  const light = new T.PointLight(EMBER, 0, 17, 1.75);
  light.position.set(0, 2.5, 0.2);
  group.add(flame, glow, light);
  scene.add(group);
  return { role, group, flame, glow, light, uniforms, heat: 0, goal: HEAT.waiting, smoke: 0, flare: 0, top: new T.Vector3(x, y + 0.2, z) };
});

// Sparks rise from each fire in proportion to its heat.
const SPARKS = 46;
const sparkAt = new Float32Array(fires.length * SPARKS * 3);
const sparkSeed = new Float32Array(fires.length * SPARKS * 4);
fires.forEach((fire, f) => {
  for (let i = 0; i < SPARKS; i += 1) {
    const k = f * SPARKS + i;
    sparkAt.set([fire.group.position.x, fire.group.position.y + 1.7, fire.group.position.z], k * 3);
    sparkSeed.set([rnd(), rnd(-1, 1), rnd(-1, 1), f], k * 4);
  }
});
const heats = { value: fires.map(() => 0) };
const scale = { value: 1 };
const points = (attributes, material) => {
  const g = new T.BufferGeometry();
  for (const [name, [array, size]] of Object.entries(attributes)) g.setAttribute(name, new T.BufferAttribute(array, size));
  const mesh = new T.Points(g, material);
  mesh.frustumCulled = false;
  scene.add(mesh);
};
points({ position: [sparkAt, 3], seed: [sparkSeed, 4] }, new T.ShaderMaterial({
  uniforms: { t: time, heats, scale }, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  vertexShader: `uniform float t,scale,heats[7]; attribute vec4 seed; varying float a; void main(){
    float heat=heats[int(seed.w+.5)], life=fract(seed.x+t*(.16+.16*abs(seed.y)));
    vec3 p=position; float up=life*(1.6+4.6*abs(seed.z))*heat;
    p.y+=up; p.x+=seed.y*.35+sin(t*1.7+seed.x*40.+up*1.4)*.34*life; p.z+=seed.z*.35+cos(t*1.3+seed.x*70.)*.3*life;
    a=heat*heat*(1.-life)*smoothstep(0.,.06,life);
    vec4 m=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; gl_PointSize=scale*(26.+22.*seed.x)/-m.z; }`,
  fragmentShader: `varying float a; void main(){ float d=length(gl_PointCoord-.5)*2.;
    gl_FragColor=vec4(vec3(1.,.55,.18)*pow(max(0.,1.-d),2.)*a*2.2,1.); }`,
}));

// Ash, falling everywhere, drifting a little.
const ASH = 2600;
const ashAt = new Float32Array(ASH * 3);
const ashSeed = new Float32Array(ASH * 2);
for (let i = 0; i < ASH; i += 1) {
  ashAt.set([rnd(-13, 13), rnd(0, 20), rnd(-19, 27)], i * 3);
  ashSeed.set([rnd(), rnd()], i * 2);
}
points({ position: [ashAt, 3], seed: [ashSeed, 2] }, new T.ShaderMaterial({
  uniforms: { t: time, scale }, transparent: true, depthWrite: false,
  vertexShader: `uniform float t,scale; attribute vec2 seed; varying float a; void main(){
    vec3 p=position; p.y=mod(p.y-t*(.32+.5*seed.x),20.);
    p.x+=sin(t*.35+seed.y*30.)*.9; p.z+=cos(t*.28+seed.x*30.)*.7;
    vec4 m=modelViewMatrix*vec4(p,1.); float far=-m.z;
    a=(.28+.5*seed.y)*smoothstep(.6,3.,far)*exp(-far*.022); gl_Position=projectionMatrix*m;
    gl_PointSize=scale*(20.+30.*seed.y)/far; }`,
  fragmentShader: `varying float a; void main(){ float d=length(gl_PointCoord-.5)*2.;
    gl_FragColor=vec4(.76,.82,.88,smoothstep(1.,.25,d)*a); }`,
}));

/* ---------- something large passes the window ---------- */

function dragonShape() {
  const dark = new T.MeshBasicMaterial({ color: 0x111a23, side: T.DoubleSide, fog: false });
  const beast = new T.Group();
  const spine = new T.CatmullRomCurve3([[5.4, 0.7], [4.4, 1.05], [3, 0.55], [1, 0.1], [-1.4, 0.1], [-3.6, 0.5], [-6.6, 0.1], [-9, 0.7]]
    .map(([x, y]) => new T.Vector3(x, y, 0)));
  const trunk = new T.TubeGeometry(spine, 60, 1, 7);
  const at = trunk.attributes.position;
  const centre = new T.Vector3();
  for (let i = 0; i <= 60; i += 1) {
    const u = i / 60;
    spine.getPointAt(u, centre);
    const girth = u < 0.08 ? 0.2 + u * 2 : 0.1 + 0.62 * Math.exp(-(((u - 0.42) / 0.15) ** 2)) + 0.16 * (1 - u);
    for (let j = 0; j <= 7; j += 1) {
      const k = i * 8 + j;
      at.setXYZ(k, centre.x + (at.getX(k) - centre.x) * girth, centre.y + (at.getY(k) - centre.y) * girth, at.getZ(k) * girth);
    }
  }
  beast.add(new T.Mesh(trunk, dark));
  const jaw = new T.Shape([[5.2, 0.95], [5.9, 0.85], [6.5, 0.5], [5.9, 0.46], [6.3, 0.2], [5.3, 0.36], [4.9, 0.6], [4.5, 1.5]].map((p) => new T.Vector2(...p)));
  beast.add(new T.Mesh(new T.ShapeGeometry(jaw), dark));
  const wings = [1, -1].map((side) => {
    // The inner panel hangs from the shoulder and the outer one from the wrist.
    const inner = new T.Shape();
    inner.moveTo(1.7, 0);
    inner.lineTo(2.5, 4);
    inner.lineTo(-1.1, 4);
    inner.quadraticCurveTo(-0.7, 2, -2, 0);
    const outer = new T.Shape();
    outer.moveTo(2.5, 0);
    outer.quadraticCurveTo(1.7, 3.6, -1.4, 6.4);
    outer.quadraticCurveTo(-0.6, 4, -1.8, 3.3);
    outer.quadraticCurveTo(-0.5, 2, -1.1, 0);
    const shoulder = new T.Group();
    const wrist = new T.Group();
    wrist.position.y = 4;
    wrist.add(new T.Mesh(new T.ShapeGeometry(outer, 8), dark));
    shoulder.add(new T.Mesh(new T.ShapeGeometry(inner, 8), dark), wrist);
    shoulder.position.set(0.6, 0.4, side * 0.35);
    beast.add(shoulder);
    return { side, shoulder, wrist };
  });
  scene.add(beast);
  return { beast, wings };
}
const dragon = dragonShape();
const PASS = 24; // seconds between passes
function fly(t) {
  const along = ((t + 15) % PASS) / 7.5; // crosses in 7.5 seconds, then stays away
  const { beast, wings } = dragon;
  beast.visible = along < 1;
  if (!beast.visible) return 0;
  const way = Math.floor((t + 15) / PASS) % 2 ? 1 : -1;
  beast.position.set(way * (along * 2 - 1) * 25, 13 + Math.sin(along * Math.PI) * 3.4, -41 + Math.sin(along * 3) * 3);
  beast.rotation.set(0, way === 1 ? 0.24 : Math.PI - 0.24, Math.cos(along * Math.PI) * 0.16);
  const beat = t * 4.1;
  for (const { side, shoulder, wrist } of wings) {
    shoulder.rotation.x = side * (0.85 + Math.sin(beat) * 0.62);
    wrist.rotation.x = side * (0.2 + Math.sin(beat - 1.1) * 0.55);
  }
  return Math.max(0, 1 - Math.abs(along - 0.5) * 4.4); // how much of the light it blocks
}

/* ---------- camera ---------- */

// One view for each section of the page. The camera glides between them with the scroll.
const VIEWS = {
  gate: { p: [0, 3.1, 14.5], look: [0, 2.5, -16] },
  charge: { p: [-2.6, 2.5, 15.5], look: [1.6, 4.4, -15] },
  council: { p: [0, 3.3, 14.2], look: [0, 3.2, -14] },
  rulings: { p: [0, 3.1, -1.5], look: [0, 5.4, -16] },
  arguments: { p: [0, 5.4, 9], look: [0, 3, -12] },
  ledger: { p: [0, 7.5, 3], look: [0, 10.3, -20] },
};
const stops = [...document.querySelectorAll("[data-view]")];
const now = { p: new T.Vector3(0, 13, 33), look: new T.Vector3(0, 9, -16) };
const aim = { p: new T.Vector3(), look: new T.Vector3() };
const other = new T.Vector3();
const pointer = { x: 0, y: 0, sx: 0, sy: 0 };
const ease = (u) => u * u * (3 - 2 * u);

function readScroll() {
  const middle = innerHeight / 2;
  const shown = stops.filter((node) => !node.hidden);
  let from = shown[0];
  let to = shown[0];
  let u = 0;
  for (let i = 0; i < shown.length; i += 1) {
    const box = shown[i].getBoundingClientRect();
    if (box.top <= middle) {
      from = to = shown[i];
      const left = box.bottom - middle; // begin to turn half a screen before the section ends
      if (shown[i + 1] && left < innerHeight * 0.5) {
        to = shown[i + 1];
        u = ease(T.MathUtils.clamp(1 - left / (innerHeight * 0.5), 0, 1));
      }
    }
  }
  const a = VIEWS[from.dataset.view];
  const b = VIEWS[to.dataset.view];
  aim.p.set(...a.p).lerp(other.set(...b.p), u);
  aim.look.set(...a.look).lerp(other.set(...b.look), u);
}

function resize() {
  const [w, h] = [innerWidth, innerHeight];
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6) * quality.scale);
  renderer.setSize(w, h, false);
  scale.value = h / 900 * renderer.getPixelRatio();
  camera.aspect = w / h;
  // Keep both rows of fires in view on a tall screen.
  const wide = Math.tan(T.MathUtils.degToRad(23));
  camera.fov = T.MathUtils.clamp(2 * T.MathUtils.radToDeg(Math.atan(wide / camera.aspect)), 42, 78);
  camera.updateProjectionMatrix();
  if (calm()) still();
}

/* ---------- names above the fires ---------- */

const plates = new Map([...document.querySelectorAll(".fire")].map((node) => [node.dataset.fire, node]));
const spot = new T.Vector3();
function placeNames() {
  if (innerWidth < 900) return;
  for (const fire of fires) {
    const node = plates.get(fire.role);
    if (!node) continue;
    spot.copy(fire.top).project(camera);
    const room = innerWidth - node.offsetWidth - 6; // never off the edge of a narrow window
    const x = Math.min(room, Math.max(6, ((spot.x + 1) / 2) * innerWidth - fire.aside * node.offsetWidth));
    node.style.transform = `translate(${x}px, ${((1 - spot.y) / 2) * innerHeight}px)`;
  }
}

/* ---------- frames ---------- */

const quality = { scale: 1, frames: 0, spent: 0, since: 0, tooSlow: false };
let frame = 0;
const calm = () => STILL.matches || quality.tooSlow;
function watchSpeed(dt) {
  if (performance.now() - quality.since < 2000) return; // the first frames also build the shaders
  quality.frames += 1;
  quality.spent += dt;
  if (quality.frames < 50 && quality.spent < 1.5) return;
  const mean = quality.spent / quality.frames;
  quality.frames = quality.spent = 0;
  if (mean > 0.06 && quality.scale < 1) {
    quality.tooSlow = true; // no graphics card, most likely: a sharp still picture instead
    quality.scale = 1;
    cancelAnimationFrame(frame);
    resize();
  } else if (mean > 0.026 && quality.scale > 0.5) {
    quality.scale -= 0.2; // fewer pixels rather than fewer frames
    resize();
  }
}

function update(dt) {
  const t = (time.value = clock.t);
  const follow = 1 - Math.exp(-dt * 2.1);
  readScroll();
  now.p.lerp(aim.p, follow);
  now.look.lerp(aim.look, follow);
  pointer.sx += (pointer.x - pointer.sx) * (1 - Math.exp(-dt * 2.6));
  pointer.sy += (pointer.y - pointer.sy) * (1 - Math.exp(-dt * 2.6));
  camera.position.set(
    now.p.x + pointer.sx * 0.85 + Math.sin(t * 0.21) * 0.12,
    now.p.y - pointer.sy * 0.4 + Math.sin(t * 0.33) * 0.07, now.p.z);
  camera.lookAt(now.look.x + pointer.sx * 0.3, now.look.y, now.look.z);

  fires.forEach((fire, i) => {
    fire.heat += (fire.goal - fire.heat) * (1 - Math.exp(-dt * 2.4));
    fire.flare *= Math.exp(-dt * 1.5);
    fire.smoke += (fire.smoking - fire.smoke || 0) * (1 - Math.exp(-dt * 1.2));
    const flicker = 0.86 + 0.1 * Math.sin(t * 9 + i * 5) + 0.07 * Math.sin(t * 21.7 + i * 2);
    const heat = Math.min(1.3, fire.heat + fire.flare * 0.35);
    fire.uniforms.heat.value = heat;
    fire.uniforms.smoke.value = fire.smoke;
    heats.value[i] = heat;
    fire.light.intensity = 36 * heat ** 1.5 * flicker * (1 + fire.flare);
    for (const part of [fire.flame, fire.glow]) {
      part.rotation.y = Math.atan2(camera.position.x - fire.group.position.x, camera.position.z - fire.group.position.z);
    }
  });
  const dark = fly(t);
  moon.intensity = 900 * (1 - 0.72 * dark);
  shafts.forEach(({ uniforms, power }) => { uniforms.power.value = power * (1 - 0.7 * dark); });
  renderer.render(scene, camera);
  placeNames();
}

function loop(ms) {
  frame = requestAnimationFrame(loop);
  const dt = Math.min(0.05, (ms - clock.last) / 1000 || 0.016);
  watchSpeed((ms - clock.last) / 1000 || 0.016);
  if (calm()) return;
  clock.last = ms;
  clock.t += dt;
  update(dt);
}
function still() { // one finished picture: no fall, no flicker, no travel (C30)
  clock.t = 40;
  pointer.x = pointer.y = 0;
  update(30);
}
function play() {
  cancelAnimationFrame(frame);
  quality.frames = quality.spent = 0;
  clock.last = quality.since = performance.now();
  if (calm()) still();
  else if (!document.hidden) frame = requestAnimationFrame(loop);
}

fires.forEach((fire) => {
  fire.smoking = 0;
  const [x, , z] = FIRES[fire.role];
  fire.aside = z < 0 ? 0.5 : x < 0 ? 0.78 : 0.22; // the front names stand clear of the notice
});
document.addEventListener("tribunal:seat", ({ detail }) => {
  const fire = fires.find((f) => f.role === detail.role);
  if (!fire) return;
  fire.goal = HEAT[detail.status] ?? HEAT.waiting;
  fire.smoking = detail.status === "failed" ? 1 : 0;
  if (detail.status === "ok") fire.flare = 1;
  if (calm()) still();
});
addEventListener("resize", resize);
let settle = 0;
addEventListener("scroll", () => {
  if (!calm()) return;
  clearTimeout(settle);
  settle = setTimeout(still, 120); // redraw once the reader stops, not all the way down
}, { passive: true });
addEventListener("pointermove", (e) => {
  if (e.pointerType === "touch") return;
  pointer.x = (e.clientX / innerWidth) * 2 - 1;
  pointer.y = (e.clientY / innerHeight) * 2 - 1;
}, { passive: true });
document.addEventListener("visibilitychange", play);
STILL.addEventListener("change", play);
canvas.addEventListener("webglcontextlost", () => {
  cancelAnimationFrame(frame);
  document.documentElement.classList.remove("hall-ready");
});

resize();
readScroll();
document.documentElement.classList.add("hall-ready");
play();
