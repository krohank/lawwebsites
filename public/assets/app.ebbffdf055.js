window.SITE={"render": {"plate": {"x": 0.6975404024124146, "y": 0.41964560747146606, "w": 0.2441125512123108, "h": 0.14072373509407043}, "door": {"x": 0.2381051629781723, "y": 0.2931644320487976, "w": 0.34585942327976227, "h": 0.5906750187277794}, "axis": {"x": 0.8285714387893677, "y": 0.48857152462005615}, "frame_w_m": 2.8, "door_dist_m": 7.185, "door_w_m": 0.994}, "areas": ["family-law", "immigration", "conveyancing", "employment-law", "wills-probate", "disputes"], "fees": [{"id": "purchase", "short": "Property purchase (freehold)", "title": "Residential property purchase (freehold)", "fee": 1200, "costs": 550, "costs_text": "Searches, Land Registry fee and bank charges. Add Stamp Duty on top.", "time": "12 to 20 weeks in many cases, from instruction to completion.", "stages": "ID checks, title review, searches, enquiries, mortgage report, exchange, completion, tax return and registration.", "property": true}, {"id": "sale", "short": "Property sale (freehold)", "title": "Residential property sale (freehold)", "fee": 1000, "costs": 60, "costs_text": "Official copies of the title and bank charges.", "time": "10 to 16 weeks in many cases.", "stages": "ID checks, contract pack, replies to enquiries, exchange, completion and mortgage redemption.", "property": true}, {"id": "probate", "short": "Probate (grant only)", "title": "Uncontested probate (grant only)", "fee": 1500, "costs": 350, "costs_text": "Probate Registry application fee, copies of the grant and statutory searches.", "time": "Several months in many cases. The Probate Registry and the size of the estate set the pace.", "stages": "Information gathering, valuation summary, tax forms and the application for the grant."}, {"id": "visa", "short": "Immigration application", "title": "Immigration application (excluding asylum)", "fee": 1500, "costs": 0, "costs_text": "Home Office fees and the Immigration Health Surcharge depend on your route. We list them in your quote.", "time": "We prepare in 2 to 4 weeks after you send your documents. The Home Office sets decision times.", "stages": "Eligibility advice, document review, application forms, legal arguments and submission."}, {"id": "tribunal", "short": "Employment tribunal claim", "title": "Employment tribunal: unfair or wrongful dismissal", "fee": 4500, "costs": 0, "costs_text": "We quote barrister's fees for a hearing on top.", "time": "6 to 12 months in many cases. The tribunal sets hearing dates.", "stages": "Case review, early conciliation, claim forms, disclosure, witness statements and hearing preparation."}, {"id": "debt", "short": "Business debt recovery", "title": "Business debt recovery (up to £100,000)", "fee": 300, "costs": 0, "costs_text": "Court issue and enforcement fees depend on the value of the claim.", "time": "We aim to send the letter before claim within 5 working days.", "stages": "Invoice review, letter before claim and advice on the reply. We quote court stages on top."}], "img": {"door": "assets/door.fcd5c865c2.webp", "hall": "assets/hall.fa3a8df520.webp"}, "scales": "assets/scales.661c1ac7ca.js"};
/* Stamp Duty Land Tax: residential purchases by individuals in England and Northern Ireland.
   Rates checked against GOV.UK on 1 December 2026:
   https://www.gov.uk/stamp-duty-land-tax/residential-property-rates
   https://www.gov.uk/guidance/stamp-duty-land-tax-buying-an-additional-residential-property
   https://www.gov.uk/guidance/rates-of-stamp-duty-land-tax-for-non-uk-residents
   Outside this calculator: companies, leasehold rent charges, mixed use and special reliefs. */
(function (root) {
  'use strict';
  /* [upper limit of the band, percentage] */
  const STANDARD = [[125000, 0], [250000, 2], [925000, 5], [1500000, 10], [Infinity, 12]];
  const FIRST_TIME = [[300000, 0], [500000, 5]];
  const FIRST_TIME_CAP = 500000;
  const SURCHARGE_FLOOR = 40000;
  const ADDITIONAL = 5, NON_RESIDENT = 2;

  /* buyer: 'mover' | 'first' | 'additional' */
  function sdlt(price, buyer, nonResident) {
    price = Math.max(0, Math.floor(Number(price) || 0));
    const relief = buyer === 'first' && price <= FIRST_TIME_CAP;
    const reliefLost = buyer === 'first' && price > FIRST_TIME_CAP;
    const surcharge = price >= SURCHARGE_FLOOR
      ? (buyer === 'additional' ? ADDITIONAL : 0) + (nonResident ? NON_RESIDENT : 0) : 0;
    const rows = [];
    let lower = 0, pence = 0;
    for (const [upper, rate] of relief ? FIRST_TIME : STANDARD) {
      const to = Math.min(price, upper);
      if (to > lower) {
        const pct = rate + surcharge, taxPence = (to - lower) * pct; /* pounds x percent = pence */
        rows.push({ from: lower, to, pct, tax: taxPence / 100 });
        pence += taxPence;
      }
      lower = upper;
    }
    const total = Math.floor(pence / 100); /* HMRC rounds down to whole pounds */
    return { price, total, rows, relief, reliefLost, surcharge, effective: price ? total / price * 100 : 0 };
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = sdlt;
  else root.sdlt = sdlt;
})(this);
(() => {
'use strict';
const S = window.SITE;
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => Array.from(el.querySelectorAll(q));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const finePointer = matchMedia('(hover: hover) and (pointer: fine)').matches;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = reduce ? 'auto' : 'smooth';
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

/* brand details typed into the demo panel (see the branding section below) */
const KEYS = ['firm', 'type', 'phone', 'email', 'address', 'sra', 'theme'];
const DEF = { phone: '020 7946 0123', email: 'enquiries@yourfirm.example', address: '123 Fleet Street, London, EC4A 2AB', sra: '000000', type: 'Solicitors', theme: 'gold' };
let brand = {}, logoUrl = '';
const val = k => (brand[k] || '').trim() || DEF[k] || '';
const telHref = () => 'tel:' + val('phone').replace(/[^+\d]/g, '');
const mailHref = () => 'mailto:' + encodeURIComponent(val('email')).replace('%40', '@');

/* ------------------------------------------------ demo notice */
const strip = $('.demo-strip'), pauseBtn = $('.ticker-pause');
pauseBtn.addEventListener('click', () => {
  const p = strip.classList.toggle('paused');
  pauseBtn.setAttribute('aria-pressed', p);
  pauseBtn.setAttribute('aria-label', p ? 'Play the moving notice' : 'Pause the moving notice');
  pauseBtn.innerHTML = icon(p ? 'play' : 'pause');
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
  $$('main, footer, .top, .demo-strip, .mobilebar').forEach(el => { el.inert = open; });
  if (open) $('#drawerClose').focus();
}
menuBtn.addEventListener('click', () => setDrawer(true));
$('#drawerClose').addEventListener('click', () => { setDrawer(false); menuBtn.focus(); });
matchMedia('(min-width: 1021px)').addEventListener('change', e => { if (e.matches && !drawer.hidden) setDrawer(false); });
addEventListener('scroll', () => nav.classList.toggle('stuck', nav.getBoundingClientRect().top <= 0), { passive: true });

/* ------------------------------------------------ router (plain #names only) */
const pages = new Map($$('.page').map(p => [p.dataset.page, p]));
const fromHash = () => location.hash.slice(1) || 'home';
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
  const p = pages.get(current), firm = val('firm') || 'Your Firm Name';
  document.title = current === 'home' ? `${firm} | UK Solicitors (Demo)` : `${p.dataset.title} | ${firm}`;
}
function scrollToId(id, focusName) {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView({ behavior: smooth, block: 'start' });
  const f = focusName ? el.querySelector(`[name="${focusName}"]`) : el.matches('input') ? el : null;
  if (f) setTimeout(() => f.focus({ preventScroll: true }), reduce ? 0 : 750);
}
addEventListener('hashchange', () => show(fromHash(), true));
addEventListener('popstate', () => show(fromHash()));
document.addEventListener('click', e => {
  const go = e.target.closest('[data-goto]');
  if (go) {
    e.preventDefault();
    const [page, id] = go.dataset.goto.split(':');
    if (!drawer.hidden) setDrawer(false);
    door.leave();
    if (current !== page) { history.pushState(null, '', '#' + page); show(page); }
    if (go.dataset.opentab) openTab(document.getElementById(id), go.dataset.opentab);
    requestAnimationFrame(() => scrollToId(id, go.dataset.focus));
    return;
  }
  if (e.target.closest('[data-skip]')) { e.preventDefault(); $('#main').focus(); return; }
  const a = e.target.closest('a[href^="#"]');
  if (a) {
    if (!drawer.hidden) setDrawer(false);
    if (a.getAttribute('href').slice(1) === fromHash()) window.scrollTo({ top: 0, behavior: smooth });
  }
});

/* ------------------------------------------------ hero: 3D front door */
const door = (() => {
  const art = $('.hero-art'), zoom = $('.zoom', art), stage = $('.stage', art);
  const opening = $('.opening', art), leaf = $('.leaf', art), face = $('.leaf-face', art), hall = $('.hall', art);
  const spill = $('.spill', art), plate = $('.plate', art), facade = $('.facade', art);
  const btn = $('.door-btn', art), welcome = $('.welcome', art);
  const m = S.render, W = 1200, H = 1500;
  const r = { x: m.door.x * W, y: m.door.y * H, w: m.door.w * W, h: m.door.h * H };
  const pr = { x: m.plate.x * W, y: m.plate.y * H, w: m.plate.w * W, h: m.plate.h * H };
  const px = (el, b) => Object.assign(el.style, { left: b.x + 'px', top: b.y + 'px', width: b.w + 'px', height: b.h + 'px' });
  px(opening, r); px(plate, pr);
  px(spill, { x: r.x - r.w * .3, y: r.y + r.h * .955, w: r.w * 1.6, h: r.h * .13 });
  opening.style.perspective = m.door_dist_m * (r.w / m.door_w_m) + 'px';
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
    if (inside) walk();
  }
  new ResizeObserver(fit).observe(art);

  /* engrave the firm name onto the brass plate, wrapping long names */
  function engrave(name, type) {
    const words = (name || 'Your Firm Name').trim().split(/\s+/);
    const n = words.join(' ').length > 24 && words.length > 3 ? 3 : (words.join(' ').length > 10 && words.length > 1 ? 2 : 1);
    const lines = [];
    const rest = words.slice();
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
    const size = lines.length === 1 ? 40 : lines.length === 2 ? 37 : 30;
    const lh = size * 1.08;
    let y = (pr.h - (lines.length * lh + (type ? 44 : 0))) / 2 + size * .85;
    const nodes = [];
    lines.forEach(l => { nodes.push(...put(l, y, size)); y += lh; });
    const widest = Math.max(...nodes.map(t => t.getComputedTextLength() || 0));
    const max = pr.w - 56;
    if (widest > max) nodes.forEach(t => { t.style.fontSize = (size * max / widest) + 'px'; });
    if (!type) return;
    const rule = document.createElementNS(ns, 'path');
    rule.setAttribute('d', `M${pr.w / 2 - 34} ${y - size * .55}h68`);
    rule.setAttribute('stroke', '#4A3510'); rule.setAttribute('stroke-width', '1.4');
    plate.appendChild(rule);
    put(type, y - size * .55 + 29, 21, '.04em');
  }

  /* the door opens a little on scroll or hover, further on click, and fully on "Step inside" */
  let angle = 0, peek = 0, hover = 0, scrolled = 0, openByUser = false, inside = false, raf = 0;
  const target = () => inside ? 97 : openByUser ? 76 : Math.max(peek, hover, scrolled);
  function paint() {
    /* when closed, show the untouched render so no light leaks round the 3D leaf */
    opening.classList.toggle('shut', angle < .3);
    leaf.style.transform = `rotateY(${angle.toFixed(2)}deg)`;
    leaf.style.setProperty('--shade', clamp(angle / 105, 0, .85).toFixed(3));
    spill.style.opacity = (clamp(angle / 45) * .65).toFixed(3);
    hall.style.setProperty('--hs', (1.09 - clamp(angle / 97) * .09).toFixed(4));
  }
  function loop() {
    raf = 0;
    const t = target();
    angle += (t - angle) * (reduce ? 1 : .075);
    if (Math.abs(t - angle) < .04) angle = t;
    paint();
    if (angle !== t) raf = requestAnimationFrame(loop);
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(loop); };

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
    zoom.style.transform = `translate(${cw / 2 - cx}px,${ch * .4 - cy}px) scale(${k})`;
  }
  function enter() {
    inside = true; btn.hidden = true; welcome.hidden = false; walk(); kick();
    /* keep the doorway and the welcome card on screen on small screens */
    const b = art.getBoundingClientRect(), bar = $('.mobilebar'), head = $('.top');
    const barH = bar && getComputedStyle(bar).display !== 'none' ? bar.offsetHeight : 0;
    const headH = head && getComputedStyle(head).position === 'sticky' ? head.offsetHeight : 0;
    const over = Math.min(b.bottom - (innerHeight - barH), b.top - headH);
    if (over > 4) window.scrollBy({ top: over, behavior: smooth });
    setTimeout(() => { const first = $('a', welcome); inside && first && first.focus({ preventScroll: true }); }, reduce ? 0 : 1300);
  }
  function leave() {
    if (!inside) return;
    inside = false; openByUser = false; zoom.style.transform = ''; welcome.hidden = true; btn.hidden = false; kick();
  }
  btn.addEventListener('click', enter);
  $('[data-stepback]', welcome).addEventListener('click', () => { leave(); btn.focus({ preventScroll: true }); });
  welcome.addEventListener('click', e => { if (e.target.closest('a')) leave(); });
  opening.addEventListener('click', () => { if (inside) return; openByUser = !openByUser; if (!openByUser) { hover = 0; peek = 0; } kick(); });
  if (finePointer && !reduce) {
    opening.addEventListener('mouseenter', () => { hover = 27; kick(); });
    opening.addEventListener('mouseleave', () => { hover = 0; kick(); });
  }
  /* one small opening move after load, so visitors notice the door */
  if (!reduce) setTimeout(() => { peek = 12; kick(); }, 1800);
  return { fit, engrave, leave, photo(url) {
    let img = $('.userphoto', art);
    if (!url) { img && img.remove(); zoom.hidden = false; btn.hidden = false; fit(); return; }
    leave();
    if (!img) { img = new Image(); img.className = 'userphoto'; img.alt = 'Your uploaded office or team photograph';
      img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;max-width:none'; art.appendChild(img); }
    img.src = url; zoom.hidden = true; btn.hidden = true;
  } };
})();

/* ------------------------------------------------ 3D scales (loaded on demand) */
let scales = null;
const themeMetal = () => ({ bronze: '#c98f62', champagne: '#ddca98' }[brand.theme] || '#d6ad5e');
(() => {
  const host = $('.scales');
  if (!host || !('IntersectionObserver' in window)) return;
  const fail = () => { $('.scales-hint').hidden = true; };
  const mount = () => { try { scales = window.Scales3D.mount(host, { reduce, metal: themeMetal() }); } catch (e) { fail(); } };
  const io = new IntersectionObserver(es => {
    if (!es[0].isIntersecting) return;
    io.disconnect();
    const s = document.createElement('script');
    if (S.scales) { s.src = S.scales; s.onload = mount; s.onerror = fail; document.body.appendChild(s); }
    else { s.textContent = $('#scales-src').textContent; document.body.appendChild(s); mount(); }
  }, { rootMargin: '500px 0px' });
  io.observe(host);
})();

/* ------------------------------------------------ calculators */
const gbp = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP', maximumFractionDigits: 0 });
const gbpPence = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP', maximumFractionDigits: 2 });
const nudge = () => { scales && scales.kick((Math.random() > .5 ? 1 : -1) * 1.15); };

function openTab(root, name) {
  if (!root) return;
  $$('[role="tab"]', root).forEach(t => { const on = t.dataset.tab === name; t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; });
  $$('[data-panel]', root).forEach(p => { p.hidden = p.dataset.panel !== name; });
}
$$('[data-calc]').forEach(calc => {
  const tabs = $$('[role="tab"]', calc);
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => openTab(calc, t.dataset.tab));
    t.addEventListener('keydown', e => {
      const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!move) return;
      e.preventDefault();
      const next = tabs[(i + move + tabs.length) % tabs.length];
      openTab(calc, next.dataset.tab); next.focus();
    });
  });
});

$$('[data-est]').forEach(form => {
  const sel = $('select', form), extras = $('[data-property]', form);
  const out = k => $(`[data-o="${k}"]`, form);
  const calc = () => {
    const f = S.fees.find(x => x.id === sel.value);
    extras.hidden = !f.property;
    let fee = f.fee;
    if (f.property && form.leasehold.checked) fee += 350;
    if (f.property && form.mortgage.checked) fee += 150;
    if (form.complex.checked) fee = Math.round(fee * 1.25 / 10) * 10;
    const vat = fee * .2;
    out('fee').textContent = gbp.format(fee);
    out('vat').textContent = gbp.format(vat);
    out('costs').textContent = f.costs ? 'about ' + gbp.format(f.costs) : 'quoted separately';
    out('total').textContent = gbp.format(fee + vat + f.costs);
    out('label').textContent = f.costs ? 'Estimated total' : 'Our fee with VAT';
    out('note').textContent = f.costs_text;
  };
  form.addEventListener('change', () => { calc(); nudge(); });
  form.addEventListener('submit', e => e.preventDefault());
  calc();
});

$$('[data-sdlt]').forEach(form => {
  const price = form.elements.price;
  const out = k => $(`[data-o="${k}"]`, form);
  const calc = () => {
    const n = Number(price.value.replace(/[^\d]/g, ''));
    const rows = out('rows'), table = rows.closest('table');
    rows.textContent = '';
    if (!n) {
      out('total').textContent = '£0'; table.hidden = true;
      out('msg').textContent = 'Enter the property price in pounds.';
      return;
    }
    const r = window.sdlt(n, form.elements.buyer.value, form.elements.nonres.checked);
    out('total').textContent = gbp.format(r.total);
    table.hidden = false;
    r.rows.forEach(b => {
      const tr = rows.insertRow();
      [`${gbp.format(b.from)} to ${gbp.format(b.to)}`, `${b.pct}%`, gbpPence.format(b.tax)].forEach(t => { tr.insertCell().textContent = t; });
    });
    const notes = [`Effective rate: ${r.effective.toFixed(2)}%.`];
    if (r.relief) notes.push('This includes first-time buyer relief.');
    if (r.reliefLost) notes.push('First-time buyer relief stops above £500,000, so standard rates apply.');
    if (n < 40000 && (form.elements.buyer.value === 'additional' || form.elements.nonres.checked)) notes.push('The surcharges start at £40,000.');
    out('msg').textContent = notes.join(' ');
  };
  price.addEventListener('input', () => {
    /* group thousands while typing and keep the caret after the same digit */
    const before = price.value.slice(0, price.selectionStart).replace(/\D/g, '').length;
    const digits = price.value.replace(/\D/g, '').replace(/^0+(?=\d)/, '').slice(0, 9);
    price.value = digits ? Number(digits).toLocaleString('en-GB') : '';
    let pos = 0;
    for (let seen = 0; pos < price.value.length && seen < before; pos++) if (/\d/.test(price.value[pos])) seen++;
    price.setSelectionRange(pos, pos);
    calc();
  });
  form.addEventListener('change', () => { calc(); nudge(); });
  form.addEventListener('submit', e => e.preventDefault());
  calc();
});

/* ------------------------------------------------ sending enquiries */
/* previews opened from a file or inside Claude have no server, so they run in demo mode */
const previewOnly = !/^https?:$/.test(location.protocol) || /claude|anthropic/i.test(location.hostname);
/* resolves to 'sent', 'demo' (no delivery service connected) or 'error' */
async function send(payload) {
  if (previewOnly) return 'demo';
  const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 12000);
  try {
    const r = await fetch('/api/enquiry', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: ctl.signal });
    const body = await r.json().catch(() => null);
    if (r.ok) return body && body.ok ? 'sent' : 'error';
    if (r.status === 404 || r.status === 405 || r.status === 501) return 'demo';
    return r.status === 503 && body && body.error === 'not_configured' ? 'demo' : 'error';
  } catch (e) {
    return 'error';
  } finally {
    clearTimeout(timer);
  }
}

const rules = {
  name: v => v.trim().length >= 2 ? '' : 'Enter your full name.',
  email: v => /^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]{2,}$/.test(v.trim()) ? '' : 'Enter an email address like name@example.co.uk.',
  phone: v => { const d = v.replace(/\D/g, '').length; return d >= 10 && d <= 15 && /^[+\d\s()-]+$/.test(v.trim()) ? '' : 'Enter a phone number with 10 to 15 digits.'; },
  area: (v, el) => v || !el.required ? '' : 'Choose a practice area.',
  message: v => v.trim().length >= 10 ? '' : 'Write at least 10 characters.'
};
function check(input) {
  const rule = rules[input.name]; if (!rule) return true;
  const msg = rule(input.value, input), err = input.closest('.field').querySelector('.err');
  input.setAttribute('aria-invalid', !!msg); if (err) err.textContent = msg;
  return !msg;
}
/* validates, sends once, and reports a failure with another way to reach the firm */
function wireForm(form, payload, onDone) {
  form.noValidate = true;
  const submit = $('[type="submit"]', form), errBox = $('.formerr', form), label = submit.textContent;
  let busy = false;
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (busy) return;
    const bad = $$('.control', form).filter(i => !check(i));
    if (bad.length) { bad[0].focus(); return; }
    busy = true; errBox.hidden = true; submit.disabled = true; submit.textContent = 'Sending';
    const f = form.elements;
    const data = Object.assign({ name: f.name.value.trim(), email: f.email.value.trim(), phone: f.phone.value.trim(), area: f.area.value, page: current, hp_field: f.hp_field.value }, payload());
    const result = await send(data);
    busy = false; submit.disabled = false; submit.textContent = label;
    if (result === 'error') {
      errBox.textContent = 'We could not send your request. Please call ';
      const call = Object.assign(document.createElement('a'), { href: telHref(), textContent: val('phone') });
      const write = Object.assign(document.createElement('a'), { href: mailHref(), textContent: val('email') });
      errBox.append(call, ' or email ', write, '.');
      errBox.hidden = false;
      return;
    }
    onDone(result, data);
  });
  form.addEventListener('input', e => { if (e.target.getAttribute('aria-invalid') === 'true') check(e.target); });
  form.addEventListener('focusout', e => { if (e.target.matches('.control') && e.target.value) check(e.target); });
}

$$('form.lead').forEach(form => {
  const card = form.parentElement, done = $('.done', card);
  const out = k => $(`[data-o="${k}"]`, done);
  const area = form.elements.area.value; /* preselected on practice area pages */
  const restore = () => { form.reset(); form.elements.area.value = area; $$('[aria-invalid]', form).forEach(i => i.removeAttribute('aria-invalid')); };
  wireForm(form, () => ({ type: 'enquiry', message: form.elements.message.value.trim(), updates: form.elements.updates.checked }), (result, data) => {
    const demo = result === 'demo';
    out('title').textContent = `Thank you, ${data.name.split(/\s+/)[0]}`;
    out('msg').textContent = demo ? 'Your form passed every check.' : 'We have your enquiry. We will call you back within 24 hours on working days.';
    out('flag').hidden = !demo;
    form.hidden = true; done.hidden = false; done.focus({ preventScroll: true });
    done.scrollIntoView({ block: 'center', behavior: smooth });
    restore();
  });
  $('[data-again]', done).addEventListener('click', () => { done.hidden = true; form.hidden = false; $('.control', form).focus(); });
});

/* ------------------------------------------------ 15-minute booking */
(() => {
  const dlg = $('#booking'), cal = $('.cal', dlg), slots = $('.slots', dlg), label = $('.slots-label', dlg), form = $('form', dlg);
  const out = k => $(`[data-o="${k}"]`, dlg);
  const step = n => $$('[data-step]', dlg).forEach(s => { s.hidden = s.dataset.step !== String(n); });
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).split('-').map(Number);
  const today = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]));
  const last = new Date(+today + 60 * 864e5);
  /* England and Wales bank holidays (gov.uk/bank-holidays). Extend this list each year. */
  const hol = new Set(['2026-12-25', '2026-12-28',
    '2027-01-01', '2027-03-26', '2027-03-29', '2027-05-03', '2027-05-31', '2027-08-30', '2027-12-27', '2027-12-28',
    '2028-01-03', '2028-04-14', '2028-04-17', '2028-05-01', '2028-05-29', '2028-08-28', '2028-12-25', '2028-12-26']);
  const iso = d => d.toISOString().slice(0, 10);
  const fmt = (d, o) => new Intl.DateTimeFormat('en-GB', Object.assign({ timeZone: 'UTC' }, o)).format(d);
  const open = d => d > today && d <= last && d.getUTCDay() % 6 !== 0 && !hol.has(iso(d));
  let month = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), 1)), day = null, time = '';
  if (![...Array(32).keys()].some(i => { const d = new Date(+today + i * 864e5); return d.getUTCMonth() === month.getUTCMonth() && open(d); }))
    month.setUTCMonth(month.getUTCMonth() + 1);
  function draw() {
    out('month').textContent = fmt(month, { month: 'long', year: 'numeric' });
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
    if (!day) { label.textContent = 'Choose a date'; slots.innerHTML = '<p>Times appear here.</p>'; return; }
    label.textContent = fmt(day, { weekday: 'long', day: 'numeric', month: 'long' });
    ['09:30', '10:00', '10:45', '11:30', '12:15', '14:00', '14:45', '15:30', '16:15'].forEach(t => {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = t;
      b.addEventListener('click', () => {
        time = t; out('when').textContent = `${label.textContent} at ${time} (UK time)`;
        $('.formerr', dlg).hidden = true;
        step(2); $('[data-step="2"] .control', dlg).focus();
      });
      slots.appendChild(b);
    });
  }
  $('[data-prev]', dlg).addEventListener('click', () => { month.setUTCMonth(month.getUTCMonth() - 1); draw(); });
  $('[data-next]', dlg).addEventListener('click', () => { month.setUTCMonth(month.getUTCMonth() + 1); draw(); });
  $('[data-back]', dlg).addEventListener('click', () => step(1));

  /* calendar file: convert the London wall-clock time to UTC */
  function londonToUtc(date, hm) {
    const [y, mo, d] = date.split('-').map(Number), [h, mi] = hm.split(':').map(Number);
    const guess = Date.UTC(y, mo - 1, d, h, mi);
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date(guess)).map(x => [x.type, x.value]));
    return new Date(guess - (Date.UTC(+p.year, p.month - 1, +p.day, +p.hour, +p.minute) - guess));
  }
  let booked = null;
  $('[data-ics]', dlg).addEventListener('click', () => {
    if (!booked) return;
    const stamp = d => d.toISOString().replace(/[-:]|\.\d{3}/g, '');
    const text = s => String(s).replace(/\\/g, '\\\\').replace(/[,;]/g, '\\$&').replace(/\r?\n/g, '\\n');
    const start = londonToUtc(booked.date, booked.time), firm = val('firm') || 'Your Firm Name';
    const ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Law firm website//Call request//EN', 'BEGIN:VEVENT',
      `UID:${Date.now()}@law-firm-website`, `DTSTAMP:${stamp(new Date())}`, `DTSTART:${stamp(start)}`, `DTEND:${stamp(new Date(+start + 15 * 6e4))}`,
      `SUMMARY:${text(`15-minute call with ${firm} (requested)`)}`,
      `DESCRIPTION:${text(`Requested time. The firm confirms the call. Phone: ${val('phone')}`)}`,
      'END:VEVENT', 'END:VCALENDAR', ''].join('\r\n');
    const url = URL.createObjectURL(new Blob([ics], { type: 'text/calendar' }));
    const a = Object.assign(document.createElement('a'), { href: url, download: '15-minute-call.ics' });
    dlg.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
  });

  wireForm(form, () => ({ type: 'booking', date: iso(day), time }), (result, data) => {
    const demo = result === 'demo';
    booked = data;
    out('title').textContent = demo ? 'Time selected' : 'Request sent';
    out('confirm').textContent = out('when').textContent;
    out('msg').textContent = demo ? '' : 'We will email you to confirm this time.';
    out('flag').hidden = !demo;
    form.reset(); step(3); $('[data-step="3"] [data-ics]', dlg).focus();
  });

  document.addEventListener('click', e => {
    if (!e.target.closest('[data-book]')) return;
    e.preventDefault(); if (!drawer.hidden) setDrawer(false);
    day = null; booked = null; form.reset(); $$('[aria-invalid]', form).forEach(i => i.removeAttribute('aria-invalid'));
    $$('.err', form).forEach(x => { x.textContent = ''; }); $('.formerr', dlg).hidden = true;
    /* preselect the practice area the visitor is reading about */
    if (S.areas.includes(current)) form.elements.area.value = pages.get(current).dataset.title;
    draw(); times(); step(1); dlg.showModal();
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
    if (k === 'accept') save(true, true, 'You accepted all cookies.');
    if (k === 'reject') save(false, false, 'You rejected non-essential cookies.');
    if (k === 'save') save(an.checked, mk.checked, 'We saved your cookie choices.');
    if (k === 'manage') { const c = store.get('lf-consent') || {}; an.checked = !!c.analytics; mk.checked = !!c.marketing; dlg.showModal(); }
  });
  if (!store.get('lf-consent')) { showBar(true); addEventListener('resize', () => { if (!bar.hidden) showBar(true); }); }
})();

/* ------------------------------------------------ demo branding panel */
const defaultMark = $('.brand-mark').innerHTML;
function initials(n) {
  const w = n.split(/\s+/).filter(x => x && !/^(&|and|the|of|solicitors?|legal|law|llp|ltd|limited|co\.?)$/i.test(x));
  return ((w[0] || n)[0] + (w.length > 1 ? w[w.length - 1][0] : '')).toUpperCase();
}
function applyBrand() {
  const set = (k, t) => $$(`[data-b="${k}"]`).forEach(el => { el.textContent = t; });
  const firm = (brand.firm || '').trim();
  set('firm', firm || '[Your Firm Name]'); set('firmshort', firm || '[Firm Name]'); set('logo', firm || '[Your Firm Logo]');
  ['type', 'phone', 'email', 'address', 'sra'].forEach(k => set(k, val(k)));
  $$('.brand-name').forEach(el => el.classList.toggle('long', firm.length > 24));
  /* "Smith & Co Solicitors" needs no second "Solicitors" under it */
  const repeats = !!firm && firm.toLowerCase().includes(val('type').toLowerCase());
  $$('[data-b="type"]').forEach(el => { el.hidden = repeats; });
  /* the homepage name box and the panel share one value */
  [$('#tryName'), $('#p-firm')].forEach(el => { if (el !== document.activeElement) el.value = brand.firm || ''; });
  $$('a[data-tel]').forEach(a => { a.href = telHref(); });
  $$('a[data-mail]').forEach(a => { a.href = mailHref(); });
  const theme = ['gold', 'bronze', 'champagne'].includes(val('theme')) ? val('theme') : 'gold';
  document.documentElement.dataset.theme = theme;
  $$('.swatches button').forEach(b => b.setAttribute('aria-pressed', b.dataset.theme === theme));
  scales && scales.theme(themeMetal());
  $$('.brand-mark').forEach(m => {
    if (logoUrl) { m.innerHTML = ''; const i = new Image(); i.src = logoUrl; i.alt = ''; m.appendChild(i); }
    else if (firm) { m.innerHTML = ''; const s = document.createElement('span'); s.textContent = initials(firm); s.style.cssText = 'font:21px var(--serif);'; m.appendChild(s); }
    else m.innerHTML = defaultMark;
  });
  door.engrave(firm, repeats ? '' : val('type'));
  setTitle();
}
(() => {
  const saved = store.get('lf-brand') || {}, q = new URLSearchParams(location.search);
  KEYS.forEach(k => { const v = q.get(k) !== null ? q.get(k) : saved[k]; if (v) brand[k] = String(v).slice(0, 90); });
  const panel = $('#panel'), openBtn = $('#brandBtn'), form = $('#brandForm');
  const toggle = on => {
    panel.hidden = !on; openBtn.setAttribute('aria-expanded', on);
    /* on touch screens, avoid opening the keyboard over the preview */
    if (on) (finePointer ? $('.control', panel) : $('#panelClose')).focus(); else openBtn.focus({ preventScroll: true });
  };
  openBtn.addEventListener('click', () => toggle(panel.hidden));
  const tryForm = $('#tryForm'), tryName = $('#tryName');
  $('#tryMore').addEventListener('click', e => { e.stopPropagation(); toggle(true); });
  tryName.addEventListener('input', () => { brand.firm = tryName.value; store.set('lf-brand', brand); applyBrand(); });
  tryForm.addEventListener('submit', e => {
    e.preventDefault();
    if (!tryName.value.trim()) { tryName.focus(); return; }
    tryName.blur(); door.leave();
    /* show the nameplate: below the box on narrow screens, beside it on wide ones */
    if (matchMedia('(max-width: 1020px)').matches) $('.hero-art').scrollIntoView({ behavior: smooth, block: 'center' });
    else window.scrollTo({ top: 0, behavior: smooth });
  });
  $('.plate').addEventListener('click', () => {
    tryForm.scrollIntoView({ behavior: smooth, block: 'center' });
    tryName.focus({ preventScroll: true });
  });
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
    if (previewOnly) { toast('Publish the site on your own domain to share links.'); return; }
    const p = new URLSearchParams(); KEYS.forEach(k => { if (brand[k]) p.set(k, brand[k]); });
    const url = location.origin + location.pathname + '?' + p.toString();
    (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => toast('Link copied.'), () => toast(url));
  });
  $('#resetBtn').addEventListener('click', () => {
    brand = {}; logoUrl = ''; store.del('lf-brand'); form.reset(); door.photo(''); applyBrand(); toast('We reset the demo.');
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape' || $('dialog[open]')) return;
    if (!drop.hidden) { setDrop(false); dropBtn.focus(); }
    else if (!drawer.hidden) { setDrawer(false); menuBtn.focus(); }
    else if (!panel.hidden) toggle(false);
    else door.leave();
  });
})();

/* ------------------------------------------------ start */
$$('[data-year]').forEach(el => { el.textContent = new Date().getFullYear(); });
applyBrand();
show(fromHash());
(document.fonts ? document.fonts.ready : Promise.resolve()).then(() => { applyBrand(); door.fit(); });
})();
