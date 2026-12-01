(() => {
'use strict';
const S = window.SITE;
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => Array.from(el.querySelectorAll(q));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const finePointer = matchMedia('(hover: hover) and (pointer: fine)').matches;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } },
  del(k) { try { localStorage.removeItem(k); } catch (e) { /* private mode */ } }
};
const icon = n => `<svg class="icon" aria-hidden="true"><use href="#i-${n}"/></svg>`;
let toastTimer;
function toast(msg) {
  const t = $('#toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 4200);
}

/* ------------------------------------------------ ticker */
const ticker = $('.ticker'), tbtn = $('.ticker button');
tbtn.addEventListener('click', () => {
  const p = ticker.classList.toggle('paused');
  tbtn.setAttribute('aria-pressed', p);
  tbtn.setAttribute('aria-label', p ? 'Play the moving notice' : 'Pause the moving notice');
  tbtn.innerHTML = icon(p ? 'play' : 'pause');
});

/* ------------------------------------------------ header, dropdown, drawer */
const nav = $('.nav');
const dropBtn = $('#areasBtn'), drop = $('#areasMenu'), dropLi = dropBtn.parentElement;
let dropTimer;
function setDrop(open) { drop.hidden = !open; dropBtn.setAttribute('aria-expanded', open); }
dropBtn.addEventListener('click', e => { setDrop(finePointer && e.detail ? true : drop.hidden); });
if (finePointer) {
  dropLi.addEventListener('mouseenter', () => { clearTimeout(dropTimer); setDrop(true); });
  dropLi.addEventListener('mouseleave', () => { dropTimer = setTimeout(() => setDrop(false), 180); });
}
dropLi.addEventListener('focusout', e => { if (!dropLi.contains(e.relatedTarget)) setDrop(false); });
document.addEventListener('click', e => { if (!dropLi.contains(e.target)) setDrop(false); });

const drawer = $('#drawer'), menuBtn = $('#menuBtn');
function setDrawer(open) {
  drawer.hidden = !open; menuBtn.setAttribute('aria-expanded', open);
  document.body.style.overflow = open ? 'hidden' : '';
  $$('main, footer, .top').forEach(el => { el.inert = open; });
  if (open) $('#drawerClose').focus();
}
menuBtn.addEventListener('click', () => setDrawer(true));
$('#drawerClose').addEventListener('click', () => { setDrawer(false); menuBtn.focus(); });
matchMedia('(min-width: 1021px)').addEventListener('change', e => { if (e.matches && !drawer.hidden) setDrawer(false); });

/* ------------------------------------------------ router (plain #names only) */
const pages = new Map($$('.page').map(p => [p.dataset.page, p]));
let current = 'home';
function show(name, focus) {
  if (!pages.has(name)) name = 'home';
  const changed = name !== current;
  current = name;
  pages.forEach((p, k) => p.classList.toggle('active', k === name));
  $$('[data-nav]').forEach(a => {
    const on = a.dataset.nav === name || (a.dataset.nav === 'insights' && name.startsWith('insight-'));
    on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  });
  dropBtn.classList.toggle('on', S.areas.includes(name));
  setTitle(); setDrop(false);
  if (!drawer.hidden) setDrawer(false);
  if (changed) {
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (focus) $('#main').focus({ preventScroll: true });
  }
  requestAnimationFrame(() => { door.fit(); });
}
function setTitle() {
  const p = pages.get(current), firm = brand.firm || 'Your Firm Name';
  document.title = current === 'home' ? `${firm} | UK Solicitors (Demo)` : `${p.dataset.title} | ${firm}`;
}
function scrollToId(id, focusName) {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
  if (focusName) setTimeout(() => { const f = el.querySelector(`[name="${focusName}"]`); f && f.focus({ preventScroll: true }); }, reduce ? 0 : 750);
}
addEventListener('hashchange', () => show(location.hash.slice(1) || 'home', true));
document.addEventListener('click', e => {
  const go = e.target.closest('[data-goto]');
  if (go) {
    e.preventDefault();
    const [page, id] = go.dataset.goto.split(':');
    if (!drawer.hidden) setDrawer(false);
    door.leave();
    if (current !== page) { history.pushState(null, '', '#' + page); show(page); }
    requestAnimationFrame(() => scrollToId(id, go.dataset.focus));
    return;
  }
  if (e.target.closest('[data-skip]')) { e.preventDefault(); $('#main').focus(); return; }
  const a = e.target.closest('a[href^="#"]');
  if (a) {
    if (!drawer.hidden) setDrawer(false);
    if (a.getAttribute('href').slice(1) === (location.hash.slice(1) || 'home')) window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
  }
});
addEventListener('popstate', () => show(location.hash.slice(1) || 'home'));

/* ------------------------------------------------ hero: 3D front door */
const door = (() => {
  const art = $('.hero-art'), zoom = $('.zoom', art), stage = $('.stage', art), tilt = $('.tilt', art);
  const opening = $('.opening', art), leaf = $('.leaf', art), face = $('.leaf-face', art), hall = $('.hall', art);
  const spill = $('.spill', art), plate = $('.plate', art), shine = $('.shine', art), facade = $('.facade', art);
  const btn = $('.door-btn', art), welcome = $('.welcome', art), canvas = $('.motes', art);
  const m = S.render, W = 1200, H = 1500;
  const r = { x: m.door.x * W, y: m.door.y * H, w: m.door.w * W, h: m.door.h * H };
  const pr = { x: m.plate.x * W, y: m.plate.y * H, w: m.plate.w * W, h: m.plate.h * H };
  const px = (el, b) => Object.assign(el.style, { left: b.x + 'px', top: b.y + 'px', width: b.w + 'px', height: b.h + 'px' });
  px(opening, r); px(plate, pr); px(shine, pr);
  px(spill, { x: r.x - r.w * .3, y: r.y + r.h * .955, w: r.w * 1.6, h: r.h * .13 });
  const persp = m.door_dist_m * (r.w / m.door_w_m);
  opening.style.perspective = persp + 'px';
  opening.style.perspectiveOrigin = `${m.axis.x * W - r.x}px ${m.axis.y * H - r.y}px`;
  const pad = .004, hx = pad / m.door.w * 100, hy = pad / m.door.h * 100;
  Object.assign(hall.style, { left: -hx + '%', top: -hy + '%', width: 100 + 2 * hx + '%', height: 100 + 2 * hy + '%' });
  face.style.backgroundImage = `url("${facade.src}")`;
  face.style.backgroundSize = `${W}px ${H}px`;
  face.style.backgroundPosition = `${-r.x}px ${-r.y}px`;
  plate.setAttribute('viewBox', `0 0 ${pr.w} ${pr.h}`);

  let scale = 1, ox = 0, oy = 0, cw = 0, ch = 0;
  function fit() {
    cw = art.clientWidth; ch = art.clientHeight;
    if (!cw || !ch) return;
    scale = Math.max(cw / W, ch / H);
    ox = clamp(cw / 2 - .53 * W * scale, cw - W * scale, 0);
    oy = clamp(ch / 2 - .52 * H * scale, ch - H * scale, 0);
    stage.style.transform = `translate(${ox}px,${oy}px) scale(${scale})`;
    canvas.width = cw; canvas.height = ch;
    if (inside) walk();
  }
  new ResizeObserver(fit).observe(art);

  function engrave(name, type) {
    const words = (name || 'Your Firm Name').trim().split(/\s+/);
    const n = words.join(' ').length > 24 && words.length > 3 ? 3 : (words.join(' ').length > 10 && words.length > 1 ? 2 : 1);
    const lines = [];
    let rest = words.slice();
    for (let i = n; i > 0; i--) {
      const target = rest.join(' ').length / i;
      let line = rest.shift();
      while (rest.length >= i && (line + ' ' + rest[0]).length <= target + 3) line += ' ' + rest.shift();
      if (i === 1 && rest.length) line += ' ' + rest.splice(0).join(' ');
      if (line) lines.push(line);
    }
    const ns = 'http://www.w3.org/2000/svg';
    plate.textContent = '';
    const put = (txt, y, size, extra) => ['#FFF0C4', '#2E1F07'].map((fill, i) => {
      const t = document.createElementNS(ns, 'text');
      t.textContent = txt; t.setAttribute('x', pr.w / 2); t.setAttribute('y', y + (i ? 0 : 1.6));
      t.setAttribute('fill', fill); t.style.fontSize = size + 'px';
      if (!i) t.setAttribute('opacity', '.65');
      if (extra) t.style.letterSpacing = extra;
      plate.appendChild(t); return t;
    });
    let size = lines.length === 1 ? 40 : lines.length === 2 ? 37 : 30;
    const lh = () => size * 1.08;
    const block = lines.length * lh() + 44;
    let y = (pr.h - block) / 2 + size * .85;
    const nodes = [];
    lines.forEach(l => { nodes.push(...put(l, y, size)); y += lh(); });
    const widest = Math.max(...nodes.map(t => t.getComputedTextLength() || 0));
    const max = pr.w - 56;
    if (widest > max) nodes.forEach(t => { t.style.fontSize = (size * max / widest) + 'px'; });
    const rule = document.createElementNS(ns, 'path');
    rule.setAttribute('d', `M${pr.w / 2 - 34} ${y - size * .55}h68`);
    rule.setAttribute('stroke', '#4A3510'); rule.setAttribute('stroke-width', '1.4');
    plate.appendChild(rule);
    put((type || 'Solicitors'), y - size * .55 + 29, 21, '.04em');
  }

  let angle = 0, peek = 0, hover = 0, scrolled = 0, openByUser = false, inside = false, raf = 0, visible = true;
  const target = () => inside ? 97 : openByUser ? 76 : Math.max(peek, hover, scrolled);
  function paint() {
    // when closed, show the untouched render so no light leaks round the 3D leaf
    opening.classList.toggle('shut', angle < .3);
    leaf.style.transform = `rotateY(${angle.toFixed(2)}deg)`;
    leaf.style.setProperty('--shade', clamp(angle / 105, 0, .85).toFixed(3));
    spill.style.opacity = (clamp(angle / 45) * .7).toFixed(3);
    hall.style.setProperty('--hs', (1.09 - clamp(angle / 97) * .09).toFixed(4));
  }
  function loop() {
    raf = 0;
    const t = target();
    angle += (t - angle) * (reduce ? 1 : .075);
    if (Math.abs(t - angle) < .04) angle = t;
    paint();
    motes();
    if ((angle !== t || (angle > 4 && visible && !reduce)) && current === 'home') raf = requestAnimationFrame(loop);
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(loop); };

  const dust = Array.from({ length: 34 }, () => ({ x: Math.random(), y: Math.random(), z: .3 + Math.random() * .7, p: Math.random() * 6.3 }));
  const ctx = canvas.getContext('2d');
  function motes() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const a = clamp((angle - 6) / 40);
    if (!a || reduce) return;
    const t = performance.now() / 1000;
    const bx = ox + (r.x - r.w * .25) * scale, by = oy + (r.y + r.h * .15) * scale, bw = r.w * 1.5 * scale, bh = r.h * .9 * scale;
    dust.forEach(d => {
      const x = bx + ((d.x + Math.sin(t * .23 + d.p) * .06) * bw), y = by + (((d.y - t * .018 * d.z) % 1 + 1) % 1) * bh;
      const R = 5.5 * d.z * Math.max(.6, scale * 1.6);
      const g = ctx.createRadialGradient(x, y, 0, x, y, R);
      g.addColorStop(0, `rgba(255,222,160,${a * d.z * (.45 + .3 * Math.sin(t + d.p))})`); g.addColorStop(1, 'rgba(255,222,160,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, R, 0, 7); ctx.fill();
    });
  }

  function onScroll() {
    if (reduce || current !== 'home') return;
    if (matchMedia('(max-width: 1020px)').matches) {
      const top = art.getBoundingClientRect().top;
      scrolled = clamp((innerHeight * .55 - top) / (innerHeight * .42)) * 68;
    } else scrolled = clamp((scrollY - 16) / 380) * 68;
    kick();
  }
  addEventListener('scroll', onScroll, { passive: true });

  function walk() {
    const k = clamp(Math.min(cw * .96 / (r.w * scale), ch * 1.02 / (r.h * scale)), 1.35, 2.6);
    const cx = ox + (r.x + r.w / 2) * scale, cy = oy + (r.y + r.h * .47) * scale;
    zoom.style.transformOrigin = `${cx}px ${cy}px`;
    zoom.style.transform = `translate(${cw / 2 - cx}px,${ch * .46 - cy}px) scale(${k})`;
  }
  function enter() {
    inside = true; tilt.style.setProperty('--tx', '0deg'); tilt.style.setProperty('--ty', '0deg'); tilt.style.setProperty('--ts', '1');
    btn.hidden = true; welcome.hidden = false; walk(); kick();
    // keep the whole doorway and the welcome card on screen (small screens)
    const b = art.getBoundingClientRect(), bar = $('.mobilebar'), head = $('.top');
    const barH = bar && getComputedStyle(bar).display !== 'none' ? bar.offsetHeight : 0;
    const headH = head && getComputedStyle(head).position === 'sticky' ? head.offsetHeight : 0;
    const over = Math.min(b.bottom - (innerHeight - barH), b.top - headH);
    if (over > 4) window.scrollBy({ top: over, behavior: reduce ? 'auto' : 'smooth' });
    setTimeout(() => { const b = $('button', welcome); inside && b && b.focus({ preventScroll: true }); }, reduce ? 0 : 1500);
  }
  function leave() {
    if (!inside) return;
    inside = false; openByUser = false; zoom.style.transform = ''; welcome.hidden = true; btn.hidden = false; kick();
  }
  btn.addEventListener('click', enter);
  $('[data-stepback]', welcome).addEventListener('click', () => { leave(); btn.focus({ preventScroll: true }); });
  opening.addEventListener('click', () => { if (inside) return; openByUser = !openByUser; if (!openByUser) { hover = 0; peek = 0; } kick(); });
  if (finePointer && !reduce) {
    opening.addEventListener('mouseenter', () => { hover = 27; kick(); });
    opening.addEventListener('mouseleave', () => { hover = 0; kick(); });
    art.addEventListener('pointermove', e => {
      if (inside) return;
      const b = art.getBoundingClientRect(), x = (e.clientX - b.left) / b.width - .5, y = (e.clientY - b.top) / b.height - .5;
      tilt.style.setProperty('--tx', (-y * 3.4).toFixed(2) + 'deg');
      tilt.style.setProperty('--ty', (x * 4.6).toFixed(2) + 'deg');
      tilt.style.setProperty('--ts', '1.055');
    });
    art.addEventListener('pointerleave', () => { ['--tx', '--ty'].forEach(p => tilt.style.setProperty(p, '0deg')); tilt.style.setProperty('--ts', '1'); });
  }
  new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) kick(); }).observe(art);
  if (!reduce) setTimeout(() => { peek = 12; kick(); }, 2300);
  return { fit, engrave, leave, kick, photo(url) {
    let img = $('.userphoto', art);
    if (!url) { img && img.remove(); tilt.hidden = false; btn.hidden = false; canvas.hidden = false; fit(); return; }
    leave();
    if (!img) { img = new Image(); img.className = 'userphoto'; img.alt = 'Your uploaded office or team photograph';
      img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;max-width:none'; art.appendChild(img); }
    img.src = url; tilt.hidden = true; btn.hidden = true; canvas.hidden = true;
  } };
})();

/* ------------------------------------------------ depth: tilt cards + deal-in */
if (finePointer && !reduce) {
  $$('[data-tilt]').forEach(el => {
    el.addEventListener('pointermove', e => {
      const b = el.parentElement.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height;
      el.style.setProperty('--rx', ((.5 - y) * 9).toFixed(2) + 'deg');
      el.style.setProperty('--ry', ((x - .5) * 11).toFixed(2) + 'deg');
      el.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
      el.style.setProperty('--my', (y * 100).toFixed(1) + '%');
    });
    el.addEventListener('pointerleave', () => { el.style.setProperty('--rx', '0deg'); el.style.setProperty('--ry', '0deg'); });
  });
}
if (!reduce && 'IntersectionObserver' in window) {
  const io = new IntersectionObserver(es => es.forEach(en => {
    if (!en.isIntersecting) return;
    const el = en.target; el.classList.add('in'); io.unobserve(el);
    setTimeout(() => el.classList.remove('deal', 'in'), 1400);
  }), { threshold: .12 });
  $$('[data-deal]').forEach((el, i) => { el.style.setProperty('--i', i % 3); el.classList.add('deal'); io.observe(el); });
}

/* ------------------------------------------------ 3D scales (loaded on demand) */
let scales = null;
(() => {
  const host = $('.scales');
  if (!host) return;
  const io = new IntersectionObserver(es => {
    if (!es[0].isIntersecting) return;
    io.disconnect();
    setTimeout(() => {
      try {
        const s = document.createElement('script');
        s.textContent = $('#scales-src').textContent;
        document.body.appendChild(s);
        scales = window.Scales3D.mount(host, { reduce, metal: themeMetal() });
      } catch (err) {
        $('.scales-hint').hidden = true;
      }
    }, 30);
  }, { rootMargin: '500px 0px' });
  io.observe(host);
})();
function themeMetal() { return { bronze: '#c98f62', champagne: '#ddca98' }[brand.theme] || '#d6ad5e'; }

/* ------------------------------------------------ fee estimator */
const gbp = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP', maximumFractionDigits: 0 });
$$('[data-est]').forEach(form => {
  const sel = $('select', form), extras = $('[data-property]', form);
  const calc = () => {
    const f = S.fees.find(x => x.id === sel.value);
    extras.hidden = !f.property;
    let fee = f.fee;
    if (f.property && form.leasehold.checked) fee += 350;
    if (f.property && form.mortgage.checked) fee += 150;
    if (form.complex.checked) fee = Math.round(fee * 1.25 / 10) * 10;
    const vat = fee * .2;
    $('[data-o="fee"]', form).textContent = gbp.format(fee);
    $('[data-o="vat"]', form).textContent = gbp.format(vat);
    $('[data-o="costs"]', form).textContent = f.costs ? 'about ' + gbp.format(f.costs) : 'quoted separately';
    $('[data-o="total"]', form).textContent = gbp.format(fee + vat + f.costs);
    $('[data-o="label"]', form).textContent = f.costs ? 'Estimated total' : 'Our fee with VAT';
    $('[data-o="note"]', form).textContent = f.costs_text;
  };
  form.addEventListener('change', () => { calc(); scales && scales.kick((Math.random() > .5 ? 1 : -1) * 1.15); });
  form.addEventListener('submit', e => e.preventDefault());
  calc();
});

/* ------------------------------------------------ forms */
const rules = {
  name: v => v.trim().length >= 2 ? '' : 'Enter your full name.',
  email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()) ? '' : 'Enter an email address like name@example.co.uk.',
  phone: v => v.replace(/\D/g, '').length >= 10 && /^[+\d\s()-]+$/.test(v.trim()) ? '' : 'Enter a phone number with at least 10 digits.',
  area: v => v ? '' : 'Choose the practice area closest to your matter.',
  message: v => v.trim().length >= 10 ? '' : 'Tell us a little more (at least 10 characters).'
};
function check(input) {
  const rule = rules[input.name]; if (!rule) return true;
  const msg = rule(input.value), err = input.parentElement.querySelector('.err');
  input.setAttribute('aria-invalid', !!msg); if (err) err.textContent = msg;
  return !msg;
}
function wireForm(form, onOk) {
  form.noValidate = true;
  form.addEventListener('submit', e => {
    e.preventDefault();
    const bad = $$('.control', form).filter(i => !check(i));
    if (bad.length) { bad[0].focus(); return; }
    onOk(form);
  });
  form.addEventListener('input', e => { if (e.target.getAttribute('aria-invalid') === 'true') check(e.target); });
  form.addEventListener('focusout', e => { if (e.target.matches('.control') && e.target.value) check(e.target); });
}
$$('form.lead').forEach(form => {
  const card = form.parentElement, done = $('.done', card);
  wireForm(form, () => {
    $('[data-o="who"]', done).textContent = form.elements.name.value.trim().split(/\s+/)[0];
    form.hidden = true; done.hidden = false; done.setAttribute('tabindex', '-1'); done.focus({ preventScroll: true });
    done.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' });
    form.reset();
  });
  $('[data-again]', done).addEventListener('click', () => { done.hidden = true; form.hidden = false; $('.control', form).focus(); });
});

/* ------------------------------------------------ 15-minute booking */
(() => {
  const dlg = $('#booking'), cal = $('.cal', dlg), slots = $('.slots', dlg), label = $('.slots-label', dlg);
  const step = n => $$('[data-step]', dlg).forEach(s => { s.hidden = s.dataset.step !== String(n); });
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).split('-').map(Number);
  const today = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]));
  const last = new Date(+today + 60 * 864e5);
  /* England and Wales bank holidays */
  const hol = new Set(['2026-12-25', '2026-12-28', '2027-01-01', '2027-03-26', '2027-03-29', '2027-05-03', '2027-05-31', '2027-08-30', '2027-12-27', '2027-12-28']);
  const iso = d => d.toISOString().slice(0, 10);
  const fmt = (d, o) => new Intl.DateTimeFormat('en-GB', Object.assign({ timeZone: 'UTC' }, o)).format(d);
  const open = d => d > today && d <= last && d.getUTCDay() % 6 !== 0 && !hol.has(iso(d));
  let month = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), 1)), day = null, time = '';
  if (![...Array(32).keys()].some(i => { const d = new Date(+today + i * 864e5); return d.getUTCMonth() === month.getUTCMonth() && open(d); }))
    month.setUTCMonth(month.getUTCMonth() + 1);
  function draw() {
    $('[data-o="month"]', dlg).textContent = fmt(month, { month: 'long', year: 'numeric' });
    cal.innerHTML = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'].map(d => `<span aria-hidden="true">${d}</span>`).join('');
    const lead = (month.getUTCDay() + 6) % 7;
    for (let i = 0; i < lead; i++) cal.appendChild(document.createElement('span'));
    const days = new Date(Date.UTC(month.getUTCFullYear(), month.getUTCMonth() + 1, 0)).getUTCDate();
    for (let n = 1; n <= days; n++) {
      const d = new Date(Date.UTC(month.getUTCFullYear(), month.getUTCMonth(), n));
      const b = document.createElement('button'); b.type = 'button'; b.textContent = n; b.disabled = !open(d);
      b.setAttribute('aria-label', fmt(d, { weekday: 'long', day: 'numeric', month: 'long' }) + (b.disabled ? ', unavailable' : ''));
      b.setAttribute('aria-pressed', !!day && iso(day) === iso(d));
      b.addEventListener('click', () => { day = d; draw(); times(); const f = $('button', slots); f && f.focus(); });
      cal.appendChild(b);
    }
    $('[data-prev]', dlg).disabled = month <= today;
    $('[data-next]', dlg).disabled = new Date(Date.UTC(month.getUTCFullYear(), month.getUTCMonth() + 1, 1)) > last;
  }
  function times() {
    slots.textContent = '';
    if (!day) { label.textContent = 'Choose a date'; slots.innerHTML = '<p>Weekday times appear here.</p>'; return; }
    label.textContent = fmt(day, { weekday: 'long', day: 'numeric', month: 'long' });
    ['09:30', '10:00', '10:45', '11:30', '12:15', '14:00', '14:45', '15:30', '16:15'].forEach(t => {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = t;
      b.addEventListener('click', () => {
        time = t; $('[data-o="when"]', dlg).textContent = `${label.textContent} at ${time} (UK time)`;
        step(2); $('[data-step="2"] .control', dlg).focus();
      });
      slots.appendChild(b);
    });
  }
  $('[data-prev]', dlg).addEventListener('click', () => { month.setUTCMonth(month.getUTCMonth() - 1); draw(); });
  $('[data-next]', dlg).addEventListener('click', () => { month.setUTCMonth(month.getUTCMonth() + 1); draw(); });
  $('[data-back]', dlg).addEventListener('click', () => step(1));
  wireForm($('form', dlg), f => { $('[data-o="confirm"]', dlg).textContent = $('[data-o="when"]', dlg).textContent; f.reset(); step(3); $('[data-step="3"] button', dlg).focus(); });
  document.addEventListener('click', e => {
    if (!e.target.closest('[data-book]')) return;
    e.preventDefault(); if (!drawer.hidden) setDrawer(false);
    day = null; draw(); times(); step(1); dlg.showModal();
  });
})();
$$('dialog').forEach(d => {
  d.addEventListener('click', e => { if (e.target.closest('[data-close]')) d.close(); else if (e.target === d) d.close(); });
});

/* ------------------------------------------------ cookies (UK PECR style: opt in) */
(() => {
  const bar = $('#cookies'), dlg = $('#prefs'), an = $('#c-analytics'), mk = $('#c-marketing');
  const showBar = on => {
    bar.hidden = !on; document.body.classList.toggle('has-banner', on);
    document.body.style.paddingBottom = on ? bar.offsetHeight + 'px' : '';
  };
  const save = (a, m, msg) => {
    store.set('lf-consent', { necessary: true, analytics: a, marketing: m, at: new Date().toISOString() });
    showBar(false); if (dlg.open) dlg.close(); toast(msg);
  };
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-cookie]'); if (!b) return;
    const k = b.dataset.cookie;
    if (k === 'accept') save(true, true, 'All cookies accepted.');
    if (k === 'reject') save(false, false, 'Non-essential cookies rejected.');
    if (k === 'save') save(an.checked, mk.checked, 'Cookie choices saved.');
    if (k === 'manage') { const c = store.get('lf-consent') || {}; an.checked = !!c.analytics; mk.checked = !!c.marketing; dlg.showModal(); }
  });
  if (!store.get('lf-consent')) { showBar(true); addEventListener('resize', () => { if (!bar.hidden) showBar(true); }); }
})();

/* ------------------------------------------------ demo branding panel */
var brand = {};
const KEYS = ['firm', 'type', 'phone', 'email', 'address', 'sra', 'theme'];
const DEF = { phone: '020 7946 0123', email: 'enquiries@yourfirm.example', address: '123 Fleet Street, London, EC4A 2AB', sra: '000000', type: 'Solicitors', theme: 'gold' };
const defaultMark = $('.brand-mark').innerHTML;
let logoUrl = '';
function initials(n) {
  const w = n.split(/\s+/).filter(x => x && !/^(&|and|the|of|solicitors?|legal|law|llp|ltd|limited|co\.?)$/i.test(x));
  return ((w[0] || n)[0] + (w.length > 1 ? w[w.length - 1][0] : '')).toUpperCase();
}
function applyBrand() {
  const v = k => (brand[k] || '').trim() || DEF[k] || '';
  const set = (k, t) => $$(`[data-b="${k}"]`).forEach(el => { el.textContent = t; });
  const firm = (brand.firm || '').trim();
  set('firm', firm || '[Your Firm Name]'); set('firmshort', firm || '[Firm Name]'); set('logo', firm || '[Your Firm Logo]');
  ['type', 'phone', 'email', 'address', 'sra'].forEach(k => set(k, v(k)));
  $$('a[data-tel]').forEach(a => { a.href = 'tel:' + v('phone').replace(/[^+\d]/g, ''); });
  $$('a[data-mail]').forEach(a => { a.href = 'mailto:' + encodeURIComponent(v('email')).replace('%40', '@'); });
  const theme = ['gold', 'bronze', 'champagne'].includes(v('theme')) ? v('theme') : 'gold';
  document.documentElement.dataset.theme = theme;
  $$('.swatches button').forEach(b => b.setAttribute('aria-pressed', b.dataset.theme === theme));
  scales && scales.theme(themeMetal());
  $$('.brand-mark').forEach(m => {
    if (logoUrl) { m.innerHTML = ''; const i = new Image(); i.src = logoUrl; i.alt = ''; m.appendChild(i); }
    else if (firm) { m.innerHTML = ''; const s = document.createElement('span'); s.textContent = initials(firm); s.style.cssText = 'font:22px var(--serif);'; m.appendChild(s); }
    else m.innerHTML = defaultMark;
  });
  door.engrave(firm, v('type'));
  setTitle();
}
(() => {
  const saved = store.get('lf-brand') || {}, q = new URLSearchParams(location.search);
  KEYS.forEach(k => { const val = q.get(k) !== null ? q.get(k) : saved[k]; if (val) brand[k] = String(val).slice(0, 90); });
  const panel = $('#panel'), openBtn = $('#brandBtn'), form = $('#brandForm');
  let opener = openBtn;
  const toggle = on => {
    if (on && document.activeElement && document.activeElement !== document.body) opener = document.activeElement;
    panel.hidden = !on; openBtn.setAttribute('aria-expanded', on);
    // on phones, do not pop the keyboard over the preview
    if (on) (finePointer ? $('.control', panel) : $('#panelClose')).focus(); else (opener.offsetParent || opener === openBtn ? opener : openBtn).focus({ preventScroll: true });
  };
  openBtn.addEventListener('click', () => toggle(panel.hidden));
  $$('[data-brand-open]').forEach(b => b.addEventListener('click', () => toggle(true)));
  // full label on the opening screen only; a small round button everywhere else so it never hides content
  const compact = () => openBtn.classList.toggle('compact', scrollY > 240 || !['', '#home'].includes(location.hash));
  ['scroll', 'popstate', 'hashchange'].forEach(ev => addEventListener(ev, compact, { passive: true })); compact();
  document.addEventListener('click', () => setTimeout(compact, 0));
  $('#panelClose').addEventListener('click', () => toggle(false));
  KEYS.filter(k => k !== 'theme').forEach(k => { if (brand[k]) form.elements[k].value = brand[k]; });
  form.addEventListener('submit', e => { e.preventDefault(); toggle(false); });
  form.addEventListener('input', e => {
    const el = e.target; if (!KEYS.includes(el.name)) return;
    brand[el.name] = el.value.slice(0, 90); store.set('lf-brand', brand); applyBrand();
  });
  $$('.swatches button').forEach(b => b.addEventListener('click', () => { brand.theme = b.dataset.theme; store.set('lf-brand', brand); applyBrand(); }));
  const read = (input, cb) => input.addEventListener('change', () => {
    const f = input.files[0]; if (!f) return;
    if (!/^image\//.test(f.type) || f.size > 8e6) { toast('Choose an image file under 8 MB.'); return; }
    const fr = new FileReader(); fr.onload = () => cb(fr.result); fr.readAsDataURL(f);
  });
  read($('#logoFile'), url => { logoUrl = url; applyBrand(); });
  read($('#photoFile'), url => door.photo(url));
  $('#shareBtn').addEventListener('click', () => {
    if (!/^https?:$/.test(location.protocol) || /claude|anthropic/i.test(location.hostname)) {
      toast('Share links work once the site is on your own domain.'); return;
    }
    const p = new URLSearchParams(); KEYS.forEach(k => { if (brand[k]) p.set(k, brand[k]); });
    const url = location.origin + location.pathname + '?' + p.toString();
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => toast('Personalised link copied.'), () => toast(url));
  });
  $('#resetBtn').addEventListener('click', () => {
    brand = {}; logoUrl = ''; store.del('lf-brand'); form.reset(); door.photo(''); applyBrand(); toast('Demo reset.');
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (!drop.hidden) { setDrop(false); dropBtn.focus(); }
    else if (!drawer.hidden) { setDrawer(false); menuBtn.focus(); }
    else if (!panel.hidden) toggle(false);
    else door.leave();
  });
})();

/* ------------------------------------------------ boot */
addEventListener('scroll', () => nav.classList.toggle('stuck', nav.getBoundingClientRect().top <= 0), { passive: true });
applyBrand();
show(location.hash.slice(1) || 'home');
(document.fonts ? document.fonts.ready : Promise.resolve()).then(() => { applyBrand(); door.fit(); });
})();
