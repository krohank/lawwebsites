/* Real-time 3D brass scales of justice. Bundled by build.py, loaded only when scrolled near. */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, Vector2, Vector3, Color, Quaternion,
  LatheGeometry, CylinderGeometry, TorusGeometry, SphereGeometry, BoxGeometry, TubeGeometry,
  PlaneGeometry, CircleGeometry, CatmullRomCurve3, MeshStandardMaterial, MeshBasicMaterial,
  PMREMGenerator, DirectionalLight, CanvasTexture, BufferGeometry, Float32BufferAttribute,
  Points, PointsMaterial, InstancedMesh, Matrix4, ACESFilmicToneMapping, SRGBColorSpace,
  DoubleSide, BackSide, AdditiveBlending
} from 'three';

export function mount(host, opts = {}) {
  const reduce = opts.reduce;
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  host.appendChild(renderer.domElement);
  renderer.domElement.setAttribute('aria-hidden', 'true');

  const scene = new Scene();
  const camera = new PerspectiveCamera(30, 1, 0.1, 100);

  /* studio reflections built from a few soft boxes */
  const env = new Scene();
  const dome = new Mesh(new SphereGeometry(20, 32, 16), new MeshBasicMaterial({ color: 0x0d1a33, side: BackSide }));
  env.add(dome);
  const softbox = (color, k, w, h, x, y, z) => {
    const m = new MeshBasicMaterial({ color: new Color(color).multiplyScalar(k), side: DoubleSide });
    const p = new Mesh(new PlaneGeometry(w, h), m);
    p.position.set(x, y, z); p.lookAt(0, 0, 0); env.add(p);
  };
  softbox(0xfff1d8, 5.5, 7, 9, -9, 4, 7);
  softbox(0xffffff, 3.0, 2, 12, 10, 2, 3);
  softbox(0xbcd2ff, 2.0, 12, 3, 0, 10, 1);
  softbox(0xffd9a0, 1.6, 14, 2, 0, -6, 8);
  softbox(0xffffff, 4.0, 1.2, 8, 4, 1, -10);
  const pm = new PMREMGenerator(renderer);
  scene.environment = pm.fromScene(env, 0.03).texture;
  const key = new DirectionalLight(0xffe8c0, 1.4); key.position.set(-3, 5, 4); scene.add(key);

  const brass = new MeshStandardMaterial({ color: opts.metal || 0xd6ad5e, metalness: 1, roughness: 0.23 });
  const brassSoft = new MeshStandardMaterial({ color: 0xb48c45, metalness: 1, roughness: 0.42, side: DoubleSide });
  const marble = new MeshStandardMaterial({ color: 0x0a1226, metalness: 0.35, roughness: 0.16 });
  const leather = new MeshStandardMaterial({ color: 0x6a1b22, metalness: 0.05, roughness: 0.5 });
  const leather2 = new MeshStandardMaterial({ color: 0x143055, metalness: 0.05, roughness: 0.5 });
  const paper = new MeshStandardMaterial({ color: 0xeadfc4, roughness: 0.85 });

  const root = new Group(); scene.add(root);
  const lathe = (pts, mat, seg = 64) => new Mesh(new LatheGeometry(pts.map(p => new Vector2(p[0], p[1])), seg), mat);

  root.add(lathe([[0, 0], [1.02, 0], [1.05, .03], [1.05, .13], [.99, .17], [0, .17]], marble));
  root.add(lathe([[.82, .17], [.84, .19], [.82, .215], [.78, .23], [0, .23]], brass));
  root.add(lathe([[0, .23], [.66, .23], [.66, .3], [.6, .33], [0, .33]], marble));
  root.add(lathe([[0, .33], [.36, .33], [.34, .37], [.2, .42], [.13, .52], [.17, .58], [.12, .64], [.085, .74],
    [.1, .9], [.072, 1.3], [.062, 1.95], [.1, 2.0], [.07, 2.05], [.058, 2.4], [.095, 2.45], [.095, 2.52],
    [.045, 2.58], [.04, 2.72], [0, 2.72]], brass));
  root.add(lathe([[0, 2.72], [.08, 2.76], [.11, 2.85], [.075, 2.93], [.025, 2.98], [.018, 3.1], [0, 3.2]], brass));

  /* beam */
  const PIVOT = 2.485, ARM = 1.28;
  const beam = new Group(); beam.position.y = PIVOT; root.add(beam);
  const curve = new CatmullRomCurve3([
    new Vector3(-ARM, 0, 0), new Vector3(-ARM * .62, .075, 0), new Vector3(-.2, .02, 0),
    new Vector3(0, 0, 0), new Vector3(.2, .02, 0), new Vector3(ARM * .62, .075, 0), new Vector3(ARM, 0, 0)]);
  beam.add(new Mesh(new TubeGeometry(curve, 90, .036, 16), brass));
  const hub = new Mesh(new CylinderGeometry(.13, .13, .17, 48), brass); hub.rotation.x = Math.PI / 2; beam.add(hub);
  const hubRing = new Mesh(new TorusGeometry(.13, .018, 12, 48), brass); hubRing.position.z = .088; beam.add(hubRing);
  const boss = new Mesh(new SphereGeometry(.052, 24, 16), brass); boss.position.z = .1; beam.add(boss);
  [-1, 1].forEach(s => {
    const k = new Mesh(new SphereGeometry(.07, 24, 16), brass); k.position.set(s * ARM, 0, 0); beam.add(k);
    const scroll = new Mesh(new TorusGeometry(.12, .017, 10, 40, Math.PI * 1.5), brass);
    scroll.position.set(s * .42, -.075, 0); scroll.rotation.z = s > 0 ? Math.PI * .6 : -Math.PI * .1; beam.add(scroll);
  });

  /* pans on linked chains */
  const DROP = 1.22, PR = .46;
  const linkGeo = new TorusGeometry(.026, .0065, 8, 20);
  function makePan() {
    const g = new Group();
    const ring = new Mesh(new TorusGeometry(.045, .012, 10, 28), brass); ring.position.y = -.07; g.add(ring);
    const pan = lathe([[0, -.03], [.2, -.022], [.34, .008], [.43, .052], [PR, .085], [PR + .018, .1], [PR - .004, .108],
      [.4, .072], [.3, .035], [.16, .012], [0, .008]], brassSoft);
    pan.position.y = -DROP; g.add(pan);
    const lip = new Mesh(new TorusGeometry(PR + .006, .014, 10, 80), brass); lip.rotation.x = Math.PI / 2; lip.position.y = -DROP + .1; g.add(lip);
    const N = 24, chains = new InstancedMesh(linkGeo, brass, N * 3);
    const m = new Matrix4(), q = new Quaternion(), q2 = new Quaternion(), up = new Vector3(0, 1, 0), one = new Vector3(1, 1.45, 1);
    let i = 0;
    for (let c = 0; c < 3; c++) {
      const a = c * Math.PI * 2 / 3 + Math.PI / 2;
      const from = new Vector3(0, -.11, 0), to = new Vector3(Math.cos(a) * PR * .97, -DROP + .11, Math.sin(a) * PR * .97);
      const dir = to.clone().sub(from).normalize();
      q.setFromUnitVectors(up, dir);
      for (let k = 0; k < N; k++) {
        const p = from.clone().lerp(to, (k + .5) / N);
        q2.setFromAxisAngle(dir, (k % 2) * Math.PI / 2 + a).multiply(q);
        m.compose(p, q2, one); chains.setMatrixAt(i++, m);
      }
    }
    g.add(chains);
    return g;
  }
  const left = makePan(), right = makePan(); root.add(left, right);

  /* left pan: stacked coins. right pan: bound volumes with a rolled deed */
  const coinG = new CylinderGeometry(.105, .105, .03, 36);
  [[-.15, -.04, 6], [.1, -.12, 4], [.07, .14, 8], [-.12, .16, 3]].forEach(([x, z, n]) => {
    for (let k = 0; k < n; k++) {
      const c = new Mesh(coinG, brass); c.position.set(x + Math.sin(k * 7) * .007, -DROP + .04 + k * .033, z + Math.cos(k * 5) * .007); left.add(c);
    }
  });
  const book = (w, h, d, y, rot, mat) => {
    const g = new Group();
    g.add(new Mesh(new BoxGeometry(w, h, d), mat));
    const pages = new Mesh(new BoxGeometry(w * .96, h * .68, d * .97), paper); pages.position.set(.025, 0, .012); g.add(pages);
    [-.32, .32].forEach(f => { const b = new Mesh(new BoxGeometry(.02, h * 1.04, d * 1.01), brass); b.position.x = f * w; g.add(b); });
    g.position.y = y; g.rotation.y = rot; right.add(g);
  };
  book(.54, .095, .38, -DROP + .075, .25, leather);
  book(.47, .085, .34, -DROP + .167, -.18, leather2);
  const deed = new Mesh(new CylinderGeometry(.055, .055, .5, 28), paper); deed.rotation.z = Math.PI / 2; deed.rotation.y = .5; deed.position.y = -DROP + .265; right.add(deed);
  const tie = new Mesh(new TorusGeometry(.058, .012, 8, 28), leather); tie.position.copy(deed.position); tie.rotation.y = .5 + Math.PI / 2; right.add(tie);

  /* soft contact shadow */
  const cv = document.createElement('canvas'); cv.width = cv.height = 256;
  const cx = cv.getContext('2d'), gr = cx.createRadialGradient(128, 128, 10, 128, 128, 128);
  gr.addColorStop(0, 'rgba(0,0,0,.65)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); cx.fillStyle = gr; cx.fillRect(0, 0, 256, 256);
  const shadow = new Mesh(new CircleGeometry(1.75, 48), new MeshBasicMaterial({ map: new CanvasTexture(cv), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = -.005; root.add(shadow);

  /* drifting gold dust */
  const dot = document.createElement('canvas'); dot.width = dot.height = 64;
  const dx = dot.getContext('2d'), dg = dx.createRadialGradient(32, 32, 0, 32, 32, 32);
  dg.addColorStop(0, 'rgba(255,226,168,1)'); dg.addColorStop(1, 'rgba(255,226,168,0)'); dx.fillStyle = dg; dx.fillRect(0, 0, 64, 64);
  const n = 90, pos = [];
  for (let i = 0; i < n; i++) pos.push((Math.random() - .5) * 5.4, Math.random() * 3.6, (Math.random() - .5) * 3);
  const dustG = new BufferGeometry(); dustG.setAttribute('position', new Float32BufferAttribute(pos, 3));
  const dust = new Points(dustG, new PointsMaterial({ size: .055, map: new CanvasTexture(dot), transparent: true, opacity: .65, depthWrite: false, blending: AdditiveBlending }));
  scene.add(dust);

  /* motion: damped spring on the beam, drag to turn */
  let angle = .17, vel = 0, pointer = null, yaw = -.35, yawTarget = -.35, dragging = false, lastX = 0, idleT = 0;
  const onMove = e => {
    const r = host.getBoundingClientRect();
    pointer = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width - .5) * 2));
    if (dragging) { yawTarget += (e.clientX - lastX) * .009; lastX = e.clientX; idleT = 0; }
    if (reduce) { yaw = yawTarget; frame(0, true); }
  };
  const down = e => { dragging = true; lastX = e.clientX; host.setPointerCapture && host.setPointerCapture(e.pointerId); };
  const up = () => { dragging = false; };
  host.addEventListener('pointermove', onMove);
  host.addEventListener('pointerdown', down);
  host.addEventListener('pointerup', up);
  host.addEventListener('pointercancel', up);
  host.addEventListener('pointerleave', () => { pointer = null; });

  function size() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const half = Math.tan(15 * Math.PI / 180);
    const dist = Math.max(1.95 / half, 2.0 / (half * camera.aspect));
    camera.position.set(0, 2.15, dist);
    camera.lookAt(0, 1.6, 0);
    camera.updateProjectionMatrix();
    if (!running) frame(0, true);
  }

  let last = 0, t = 0, running = false, raf = 0;
  function frame(now, once) {
    const dt = once ? 0 : Math.min(.033, (now - last) / 1000 || .016); last = now; t += dt; idleT += dt;
    const target = reduce ? 0 : (pointer !== null && !dragging ? -pointer * .2 : Math.sin(t * .75) * .075);
    vel += (target - angle) * 14 * dt; vel *= Math.pow(.2, dt); angle += vel * dt;
    if (reduce) angle = 0;
    beam.rotation.z = angle;
    const ex = Math.cos(angle) * ARM, ey = Math.sin(angle) * ARM;
    left.position.set(-ex, PIVOT - ey, 0); right.position.set(ex, PIVOT + ey, 0);
    left.rotation.z = reduce ? 0 : -vel * .12; right.rotation.z = reduce ? 0 : -vel * .12;
    left.rotation.x = reduce ? 0 : Math.sin(t * 1.1) * .012; right.rotation.x = reduce ? 0 : Math.cos(t * .9) * .012;
    const auto = (!reduce && !dragging && idleT > 2.5) ? Math.sin(t * .22) * .5 : null;
    if (auto !== null) yawTarget += (auto - yawTarget) * Math.min(1, dt * .9);
    yaw += (yawTarget - yaw) * (once ? 1 : Math.min(1, dt * 6));
    root.rotation.y = yaw;
    dust.rotation.y = t * .035; dust.position.y = Math.sin(t * .3) * .08;
    renderer.render(scene, camera);
    if (running && !once) raf = requestAnimationFrame(frame);
  }
  function start() { if (running || reduce) return; running = true; last = performance.now(); raf = requestAnimationFrame(frame); }
  function stop() { running = false; cancelAnimationFrame(raf); }

  new ResizeObserver(size).observe(host);
  size();
  let visible = false;
  new IntersectionObserver(es => { visible = es[0].isIntersecting; visible && !document.hidden ? start() : stop(); }).observe(host);
  document.addEventListener('visibilitychange', () => (visible && !document.hidden ? start() : stop()));
  renderer.domElement.addEventListener('webglcontextlost', () => { stop(); host.classList.remove('live'); });
  frame(0, true);
  host.classList.add('live');
  return { kick(k) { vel += k; idleT = 0; }, theme(hex) { brass.color.set(hex); if (!running) frame(0, true); } };
}
