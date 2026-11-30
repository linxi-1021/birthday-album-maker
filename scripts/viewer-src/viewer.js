// Classic-script bundle: no server, dynamic imports, installation or CDN at viewing time.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const el = id => document.getElementById(id);
const status = el('status'), stage = el('stage'), spin = el('spin'), reset = el('reset');
async function unpack({parts, bytes, sha256}) {
  const chunks = [];
  window.ALBUM_MODEL_PART = text => chunks.push(Uint8Array.from(atob(text), c => c.charCodeAt(0)));
  try {
    for (let i=0; i<parts; i++) {
      await new Promise((resolve, reject) => {
        const s = document.createElement('script'); s.src = `parts/${String(i).padStart(4,'0')}.js`;
        s.onload = () => { s.remove(); resolve(); }; s.onerror = () => { s.remove(); reject(Error(`缺少模型分片 ${i}`)); };
        document.head.append(s);
      });
      if (chunks.length !== i+1) throw Error(`模型分片 ${i} 不完整`);
      if (i % 8 === 0) status.textContent = `正在拼好手办 · ${Math.round((i+1)*100/parts)}%`;
    }
  } finally { delete window.ALBUM_MODEL_PART; }
  if (!globalThis.DecompressionStream) throw Error('请用支持 gzip 解压的现代浏览器');
  const stream = new Blob(chunks).stream(); chunks.length = 0;
  const buffer = await new Response(stream.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  if (buffer.byteLength !== bytes) throw Error('模型长度不符');
  if (globalThis.crypto?.subtle) {
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
    if (Array.from(digest, b => b.toString(16).padStart(2,'0')).join('') !== sha256) throw Error('模型校验未通过');
  }
  return buffer;
}
async function start() {
  const buffer = await unpack(window.ALBUM_MODEL); status.textContent = '正在还原形状和材质…';
  const manager = new THREE.LoadingManager(); let resourceFailed = false;
  manager.onError = () => { resourceFailed = true; };
  const {scene: mesh} = await new GLTFLoader(manager).parseAsync(buffer, '');
  if (resourceFailed) throw Error('材质读取失败，请检查内嵌贴图');
  const scene = new THREE.Scene(); scene.add(mesh);
  const box = new THREE.Box3().setFromObject(mesh), sphere = box.getBoundingSphere(new THREE.Sphere());
  if (!Number.isFinite(sphere.radius) || sphere.radius <= 0) throw Error('没有可展示的网格');
  const r = sphere.radius;
  const camera = new THREE.PerspectiveCamera(32, 1, r/100, r*100);
  const renderer = new THREE.WebGLRenderer({antialias:true, alpha:true, preserveDrawingBuffer:false});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5)); const canvas = renderer.domElement;
  canvas.tabIndex = 0; canvas.setAttribute('aria-label','三维手办。拖动或用左右方向键旋转，双指或滚轮缩放。'); stage.prepend(canvas);
  const ctr = new OrbitControls(camera, canvas); ctr.enablePan = false; ctr.minDistance = r*.35; ctr.maxDistance = r*60;
  scene.add(new THREE.HemisphereLight(0xfffbef,0xb4a69b,1.7));
  for (const [x,y,z,power] of [[2,3,4,2],[-3,1,1,1.1],[1,2,-3,1.3]]) {
    const light = new THREE.DirectionalLight(0xffffff,power); light.position.set(x,y,z); scene.add(light);
  }
  let active = false, visible = true, raf = 0, last = 0;
  function render(now) {
    raf=0; if (document.hidden || !visible) return;
    if (active) ctr.update(last ? Math.min((now-last)/1000,.1) : 1/60);
    last=now; renderer.render(scene,camera); if (active) draw();
  }
  function draw() { if (!raf && visible && !document.hidden) raf=requestAnimationFrame(render); }
  function rotate(on) { active=on; ctr.autoRotate=on; spin.setAttribute('aria-pressed',String(on)); last=0; draw(); }
  function home() {
    rotate(false); const a=Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov/2))*Math.min(1,camera.aspect));
    ctr.target.copy(sphere.center); camera.position.copy(new THREE.Vector3(.25,.12,1).normalize().multiplyScalar(r*1.08/Math.sin(a)).add(ctr.target));
    ctr.update(); draw();
  }
  function resize() { const w=Math.max(1,stage.clientWidth),h=Math.max(1,stage.clientHeight); renderer.setSize(w,h,false); camera.aspect=w/h; camera.updateProjectionMatrix(); }
  resize(); home(); let firstResize=true;
  new ResizeObserver(() => { resize(); if (firstResize) {home();firstResize=false;} draw(); }).observe(stage);
  ctr.addEventListener('change',draw); ctr.addEventListener('start',() => rotate(false));
  canvas.onkeydown = e => {
    if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)) return;
    e.preventDefault(); rotate(false); const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(ctr.target));
    if (e.key==='ArrowLeft') s.theta-=.14; if (e.key==='ArrowRight') s.theta+=.14;
    if (e.key==='ArrowUp') s.phi-=.14; if (e.key==='ArrowDown') s.phi+=.14;
    s.makeSafe(); camera.position.setFromSpherical(s).add(ctr.target); ctr.update(); draw();
  };
  new IntersectionObserver(([entry]) => {visible=entry.isIntersecting;last=0;draw();}).observe(stage);
  document.addEventListener('visibilitychange',()=>{last=0;draw();});
  spin.onclick = () => rotate(!active); reset.onclick = home;
  canvas.addEventListener('webglcontextlost', () => { status.hidden=false;status.textContent='图形上下文已丢失，请重新打开手办。';spin.disabled=reset.disabled=true;rotate(false); });
  status.hidden=true;spin.disabled=reset.disabled=false;draw();
}
start().catch(err => {status.hidden=false; status.textContent=`不能展示手办：${err.message}。请检查发布包是否完整，以及浏览器是否支持 WebGL 2。`;});
