"""Assemble the website into one self-contained index.html.  Run: npm run build"""
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "src"))
from PIL import Image  # noqa: E402
from content import *  # noqa: E402,F401,F403

SRC, PKG, RENDER, ASSETS = ROOT / "src", ROOT / "node_modules", ROOT / "render", ROOT / "assets"
ASSETS.mkdir(exist_ok=True)


def b64(data):
    return base64.b64encode(data).decode()


# ------------------------------------------------------------------ assets
def fonts():
    faces = [
        ("Caslon Display", "400", "normal", PKG / "@fontsource/libre-caslon-display/files/libre-caslon-display-latin-400-normal.woff2"),
        ("Caslon Text", "400", "normal", PKG / "@fontsource/libre-caslon-text/files/libre-caslon-text-latin-400-normal.woff2"),
        ("Franklin", "100 900", "normal", PKG / "@fontsource-variable/libre-franklin/files/libre-franklin-latin-wght-normal.woff2"),
    ]
    return "".join(
        f"@font-face{{font-family:'{n}';font-weight:{w};font-style:{s};font-display:swap;"
        f"src:url(data:font/woff2;base64,{b64(p.read_bytes())}) format('woff2')}}" for n, w, s, p in faces)


def hero_image():
    im = Image.open(RENDER / "hero.png").convert("RGB")
    W, H = im.size
    # blend in the touch-up patches (cleaner door reveal and arch lining) if rendered
    from PIL import ImageDraw, ImageFilter
    for name, box in (("p1.png", (0.18, 0.26, 0.28, 0.90)), ("p2.png", (0.17, 0.04, 0.64, 0.26))):
        p = RENDER / name
        if not p.exists():
            continue
        patch = Image.open(p).convert("RGB")
        x, y = round(box[0] * W), round(box[1] * H)
        mask = Image.new("L", patch.size, 0)
        ImageDraw.Draw(mask).rectangle((6, 6, patch.width - 7, patch.height - 7), fill=255)
        im.paste(patch, (x, y), mask.filter(ImageFilter.GaussianBlur(3)))
    return im


def webp(im, q):
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=q, method=6)
    return "data:image/webp;base64," + b64(buf.getvalue())


hero = hero_image()
hall = Image.open(RENDER / "open.png").convert("RGB")
meta = json.loads((RENDER / "open.png.json").read_text())
IMG = {"door": webp(hero, 84), "hall": webp(hall, 82)}
HALL_W, HALL_H = hall.size
hero.save(ASSETS / "hero-door.jpg", quality=92, optimize=True)

ICONS = """users plane house briefcase-business scroll-text gavel receipt user-check clock lock phone mail
map-pin calendar-days chevron-down chevron-left chevron-right menu x star shield-check landmark check pause play
palette info badge-check pound-sterling globe user file-text door-open""".split()


def sprite():
    out = []
    for n in ICONS:
        svg = (PKG / f"lucide-static/icons/{n}.svg").read_text()
        inner = svg[svg.index(">", svg.index("<svg")) + 1: svg.rindex("</svg>")]
        if re.search(r"<script|on\w+=|href", inner):
            raise SystemExit(f"unexpected content in icon {n}")
        out.append(f'<symbol id="i-{n}" viewBox="0 0 24 24">{" ".join(inner.split())}</symbol>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" style="display:none">{"".join(out)}</svg>'


def ico(n):
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{n}"/></svg>'


FANLIGHT = ('<svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true">'
            '<path d="M3 26a15 15 0 0 1 30 0"/><path d="M13 26a5 5 0 0 1 10 0"/><path d="M2 26h32M18 21V11M14.5 22.500 7.400 15.400M21.500 22.500l7.1-7.100M13 25.200 3.800 22.800M23 25.200l9.2-2.4"/><path d="M6 31h24"/></svg>')


def scales_bundle():
    out = Path(tempfile.mkdtemp()) / "scales.js"
    subprocess.run([str(PKG / ".bin/esbuild"), str(SRC / "scales3d.js"), "--bundle", "--minify", "--format=iife",
                    "--global-name=Scales3D", "--legal-comments=inline", f"--outfile={out}", "--log-level=warning"],
                   check=True, env={**os.environ, "NODE_PATH": str(PKG)}, cwd=ROOT / "src")
    js = out.read_text()
    out.unlink()
    return "var Scales3D;" + js.replace("var Scales3D=", "window.Scales3D=", 1).replace("</script", "<\\/script")


# ------------------------------------------------------------------ components
def brand_block(extra=""):
    return (f'<a class="brand" href="#home" {extra}><span class="brand-mark">{FANLIGHT}</span>'
            '<span><span class="brand-name" data-b="logo">[Your Firm Logo]</span>'
            '<span class="brand-type" data-b="type">Solicitors</span></span></a>')


NAV = [("home", "Home"), ("about", "About Us"), (None, "Practice Areas"), ("fees", "Fee Transparency"),
       ("reviews", "Reviews"), ("insights", "Insights / Blog"), ("contact", "Contact")]


def header():
    items = []
    for key, label in NAV:
        if key:
            items.append(f'<li><a class="nl" href="#{key}" data-nav="{key}">{label}</a></li>')
        else:
            drop = "".join(f'<a href="#{a["slug"]}" data-nav="{a["slug"]}"><i>{ico(a["icon"])}</i>{escape(a["title"])}</a>' for a in AREAS)
            items.append(f'<li><button class="nl" id="areasBtn" type="button" aria-expanded="false" aria-controls="areasMenu">{label}{ico("chevron-down")}</button>'
                         f'<div class="drop" id="areasMenu" hidden>{drop}</div></li>')
    mob = []
    for key, label in NAV:
        if key:
            mob.append(f'<a href="#{key}" data-nav="{key}">{label}</a>')
        else:
            mob.append(f'<details><summary>{label}{ico("chevron-down")}</summary>' +
                       "".join(f'<a href="#{a["slug"]}">{escape(a["title"])}</a>' for a in AREAS) + "</details>")
    ticks = f"<span>{escape(TICKER)}</span>" * 2
    return f'''
<a class="skip" href="#main" data-skip>Skip to content</a>
<div class="ticker" role="region" aria-label="Demo notice">
  <p class="sr-only">{escape(TICKER)}</p>
  <div class="ticker-view" aria-hidden="true"><div class="ticker-track">{ticks.replace("</span><span>", "</span><span>")}</div></div>
  <button type="button" aria-label="Pause the moving notice" aria-pressed="false">{ico("pause")}</button>
</div>
<header class="top"><div class="wrap top-in">
  {brand_block()}
  <a class="top-phone" data-tel href="tel:02079460123">{ico("phone")}<span><small>Speak to our team</small><b>{PHONE}</b></span></a>
  <button class="btn btn-gold" type="button" data-book>Book Free Consultation</button>
  <a class="iconbtn" data-tel href="tel:02079460123" aria-label="Call us">{ico("phone")}</a>
  <button class="iconbtn" id="menuBtn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="drawer">{ico("menu")}</button>
</div></header>
<nav class="nav" aria-label="Main"><div class="wrap nav-in"><ul>{"".join(items)}</ul>
  <div class="nav-cta"><a class="tel" data-tel href="tel:02079460123">{PHONE}</a><button class="btn btn-gold" type="button" data-book>Book Free Consultation</button></div>
</div></nav>
<div class="drawer" id="drawer" role="dialog" aria-modal="true" aria-label="Menu" hidden>
  <div class="drawer-head"><span data-b="firm">[Your Firm Name]</span><button class="iconbtn" id="drawerClose" type="button" aria-label="Close menu">{ico("x")}</button></div>
  {"".join(mob)}
  <div class="actions"><button class="btn btn-gold" type="button" data-book>Book Free Consultation</button>
  <a class="btn btn-ghost" data-tel href="tel:02079460123">{ico("phone")}{PHONE}</a></div>
</div>'''


def field(pid, name, label, kind="text", auto="", extra=""):
    if kind == "textarea":
        ctl = f'<textarea class="control" id="{pid}-{name}" name="{name}" maxlength="1500" required {extra}></textarea>'
    elif kind == "area":
        opts = "".join(f'<option>{escape(a["title"])}</option>' for a in AREAS)
        ctl = f'<select class="control" id="{pid}-{name}" name="{name}" required><option value="">Select a practice area</option>{opts}<option>Something else</option></select>'
    else:
        ctl = f'<input class="control" id="{pid}-{name}" name="{name}" type="{kind}" autocomplete="{auto}" maxlength="120" required aria-describedby="{pid}-{name}-e">'
    return f'<div class="field"><label for="{pid}-{name}">{label}</label>{ctl}<span class="err" id="{pid}-{name}-e" aria-live="polite"></span></div>'


def lead_form(pid):
    return f'''<div class="formcard">
<form class="lead" aria-labelledby="{pid}-h">
  <h3 id="{pid}-h">Request a free callback</h3>
  {field(pid, "name", "Full name", "text", "name")}
  <div class="row2">{field(pid, "email", "Email", "email", "email")}{field(pid, "phone", "Phone", "tel", "tel")}</div>
  {field(pid, "area", "Practice area", "area")}
  {field(pid, "message", "Brief message", "textarea")}
  <label class="check"><input type="checkbox" name="updates"><span>Send me occasional legal updates by email (optional).</span></label>
  <button class="btn btn-gold btn-block" type="submit">Request a Free Callback</button>
  <p class="privacy">{ico("lock")}<span>Your information is strictly confidential and protected under UK GDPR. <a href="#privacy-policy">Privacy Policy</a></span></p>
  <div class="or">or choose your own time</div>
  <button class="btn btn-line btn-block" type="button" data-book>{ico("calendar-days")}Schedule a 15-Min Call</button>
</form>
<div class="done" hidden>
  <div class="ring">{ico("check")}</div>
  <h3>Thank you, <span data-o="who"></span></h3>
  <p>On your live website, this enquiry goes to your intake team and the client hears back within one working day.</p>
  <p class="demo-flag">Demo mode: nothing was sent or stored.</p>
  <button class="btn btn-line" type="button" data-again>Send another enquiry</button>
</div></div>'''


def estimator(pid):
    opts = "".join(f'<option value="{f["id"]}">{escape(f["short"])}</option>' for f in FEES)
    return f'''<form data-est aria-label="Fee estimator">
  <div class="field"><label for="{pid}-svc">Estimate a fee</label><select class="control" id="{pid}-svc" name="service">{opts}</select></div>
  <div data-property><label class="check"><input type="checkbox" name="leasehold"><span>Leasehold property (+£350)</span></label>
  <label class="check"><input type="checkbox" name="mortgage"><span>Buying or redeeming with a mortgage (+£150)</span></label></div>
  <label class="check"><input type="checkbox" name="complex"><span>More complex matter (+25%)</span></label>
  <div class="quote" aria-live="polite"><dl>
    <div><dt>Our fee</dt><dd data-o="fee"></dd></div>
    <div><dt>VAT at 20%</dt><dd data-o="vat"></dd></div>
    <div><dt>Third-party costs</dt><dd data-o="costs"></dd></div>
    <div class="total"><dt data-o="label">Estimated total</dt><dd data-o="total"></dd></div>
  </dl></div>
  <p class="fine" data-o="note"></p>
  <p class="fine">Sample figures for this demo. Your firm's real fees replace them before launch.</p>
</form>'''


def areas_grid():
    cards = "".join(f'''<div class="area-wrap" data-deal><a class="area" data-tilt href="#{a["slug"]}">
  <span class="arch">{ico(a["icon"])}</span><h3>{escape(a["title"])}</h3><p>{a["card"]}</p>
  <span class="textlink">Learn More<span class="sr-only"> about {escape(a["title"])}</span></span></a></div>''' for a in AREAS)
    return f'<div class="areas">{cards}</div>'


STARS = "<i>" + ico("star") + "</i>"
REVIEWS = [
    ("Residential conveyancing", "Strong property reviews mention how clearly the fees were explained, how often the client was updated and whether the move happened on the agreed date.", "House purchase, Manchester", "Google review"),
    ("Family and divorce", "Family law reviews often describe feeling listened to, getting plain explanations at a hard time and knowing what each step would cost.", "Divorce and finances, Birmingham", "Trustpilot review"),
    ("Employment", "Employment reviews usually say how quickly the solicitor replied, how risks were explained and what outcome was reached.", "Settlement agreement, Leeds", "Google review"),
]


def reviews_block():
    cards = "".join(f'''<div class="review-wrap" data-deal><figure class="review" data-tilt>
  <div class="review-top"><span class="stars" role="img" aria-label="5 out of 5 stars, sample">{STARS * 5}</span><span class="tag">Sample</span></div>
  <h3>{t}</h3><blockquote>[Your client's own words go here. {body}]</blockquote>
  <figcaption><span class="avatar">{ico("user")}</span><span><b>[Client name]</b><span>{where}<br>{src}</span></span></figcaption>
</figure></div>''' for t, body, where, src in REVIEWS)
    return (f'<div class="reviews">{cards}</div><p class="note">{ico("info")}<span>These cards show the layout only. '
            'Before launch they are replaced with genuine, verifiable reviews from your Google Business Profile or Trustpilot account.</span></p>')


def score():
    return (f'<div class="score"><b>4.9</b><span><span class="stars" aria-hidden="true">{ico("star") * 5}</span>'
            '<span class="tag">Sample rating</span></span></div>')


def thumb(img, view):
    w, h = (1200, 1500) if img == "door" else (HALL_W, HALL_H)
    return (f'<svg viewBox="{view}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            f'<image data-img="{img}" width="{w}" height="{h}"/></svg>')


def hv(x, y, w, h):
    k = HALL_W / 637
    return f"{x * k:.0f} {y * k:.0f} {w * k:.0f} {h * k:.0f}"


THUMBS = {"insight-fixed-fees": ("hall", hv(30, 500, 580, 362)),
          "insight-leasehold": ("door", "130 40 700 438"),
          "insight-wills": ("hall", hv(0, 30, 637, 398))}


def posts():
    return '<div class="posts">' + "".join(
        f'''<a class="post" href="#{a["slug"]}"><div class="thumb">{thumb(*THUMBS[a["slug"]])}</div>
<h3>{a["title"]}</h3><p>{a["summary"]}</p><small>{a["area"]}, {a["read"]}. Sample article</small></a>''' for a in ARTICLES) + "</div>"


def cta_band(title="Talk to a solicitor about your matter"):
    return (f'<div class="cta-band"><div class="wrap"><h2>{title}</h2><div class="actions">'
            '<button class="btn btn-gold" type="button" data-book>Book Free Consultation</button>'
            '<button class="btn btn-line" type="button" data-goto="home:sec-book" data-focus="name">Request a Free Callback</button></div></div></div>')


def pagehead(title, lead, crumbs="", actions=""):
    c = f'<div class="crumbs"><a href="#home">Home</a> / {crumbs}</div>' if crumbs else ""
    return f'<div class="pagehead"><div class="wrap">{c}<h1>{title}</h1><p>{lead}</p>{actions}</div></div>'


def page(name, title, body):
    active = " active" if name == "home" else ""
    return f'<div class="page{active}" data-page="{name}" data-title="{escape(title)}">{body}</div>'


# ------------------------------------------------------------------ pages
def home():
    why = "".join(f'<li>{ico(i)}<h3>{t}</h3><p>{d}</p></li>' for i, t, d in WHY)
    badges = [("landmark", "The Law Society", "Membership badge space"),
              ("badge-check", "Lexcel Accredited", "Practice management standard"),
              ("star", "Trustpilot 4.9/5 Rating", f'<span class="stars" aria-hidden="true">{ico("star") * 5}</span>'),
              ("shield-check", "SRA Regulated", f"SRA No. {SRANO}")]
    bl = "".join(f'<li class="badge">{ico(i)}<div><b>{t}</b><span>{s}</span></div><span class="tag">Sample</span></li>' for i, t, s in badges)
    return page("home", "Home", f'''
<section class="hero" aria-labelledby="hero-h">
  <div class="hero-copy">
    <h1 id="hero-h">Trusted Legal Expertise Tailored to Protect Your Rights &amp; Future</h1>
    <p class="hero-sub">Specialist UK Solicitors offering clear, practical legal advice for individuals and businesses.</p>
    <div class="actions"><button class="btn btn-gold" type="button" data-goto="home:sec-book" data-focus="name">Request a Free Callback</button>
    <button class="btn btn-line" type="button" data-goto="home:sec-areas">Explore Practice Areas</button></div>
    <ul class="hero-points"><li>{ico("check")}Fixed-fee options</li><li>{ico("check")}Replies within 24 hours</li><li>{ico("check")}Strictly confidential</li></ul>
  </div>
  <div class="hero-art">
    <div class="tilt"><div class="zoom"><div class="stage">
      <img class="facade" data-img="door" width="1200" height="1500" alt="Navy blue Georgian front door of a solicitors' office, with a brass nameplate beside it">
      <div class="opening shut"><img class="hall" data-img="hall" alt="">
        <div class="leaf"><div class="leaf-face"></div><div class="leaf-edge"></div></div></div>
      <div class="spill"></div>
      <svg class="plate" role="img" aria-label="Brass nameplate showing the firm name"></svg>
      <div class="shine" aria-hidden="true"></div>
    </div></div></div>
    <canvas class="motes" aria-hidden="true"></canvas>
    <button class="btn door-btn btn-sm" type="button">{ico("door-open")}Step inside</button>
    <div class="welcome" role="group" aria-label="Welcome" hidden><h3>Come in. How can we help?</h3><p>Choose the area closest to your matter, and we will connect you with the right solicitor.</p>
      <div class="actions"><button class="btn btn-navy btn-sm" type="button" data-goto="home:sec-areas">View practice areas</button><button class="btn btn-line btn-sm" type="button" data-stepback>Step back</button></div></div>
  </div>
</section>
<section class="trust" aria-label="Accreditations and ratings"><div class="wrap"><ul class="badges">{bl}</ul>
<p class="trust-note">Placeholder badges for layout. Official logos are added only for accreditations and ratings your firm actually holds.</p></div></section>
<section class="sec" id="sec-areas"><div class="wrap">
  <div class="sec-head split"><h2>Practice areas</h2><p>Advice for the moments that matter, from a first home to a boardroom dispute. Choose an area to see how we help and what it may cost.</p></div>
  {areas_grid()}
</div></section>
<section class="sec on-navy why" id="sec-why"><div class="wrap">
  <div class="why-grid"><div>
    <div class="sec-head"><h2>Why clients choose us</h2><p>Legal work is easier to face when you know who is handling it, when you will hear back and what you will pay.</p></div>
    <ul class="why-points">{why}</ul></div>
    <div><div class="scales" role="img" aria-label="Three-dimensional brass scales of justice. Drag to turn."><div class="fallback">{ico("gavel")}</div></div>
    <p class="scales-hint">Drag to turn the scales</p></div>
  </div>
  <div class="pricebox">
    <div><h3>Full Price Transparency&nbsp;– No Hidden Legal Fees</h3>
      <p>Before we start, you receive a written quote that shows:</p>
      <ul class="ticks"><li>{ico("check")}Our fee, with VAT shown separately and in the total</li><li>{ico("check")}Court, search and government costs we expect</li><li>{ico("check")}What is included, the key stages and likely timescales</li><li>{ico("check")}Who will do the work and their experience</li></ul>
      <a class="btn btn-navy" href="#fees">See Our Fees</a></div>
    <div class="estimator">{estimator("home")}</div>
  </div>
</div></section>
<section class="sec on-stone" id="sec-reviews"><div class="wrap">
  <div class="sec-head split"><h2>What our clients say</h2>{score()}</div>
  {reviews_block()}
</div></section>
<section class="sec on-navy" id="sec-book"><div class="wrap book-grid">
  <div><div class="sec-head" style="margin-bottom:0"><h2>Tell us what has happened</h2><p>Your first conversation is free. Send a few lines, or pick a time for a 15-minute call.</p></div>
    <ol class="steps"><li><b>We call you back</b><span>Within one working day, at a time that suits you.</span></li>
    <li><b>You receive a clear quote</b><span>Fee, VAT and likely third-party costs in writing.</span></li>
    <li><b>Your solicitor starts work</b><span>After identity checks and your agreement to our terms.</span></li></ol>
    <button class="btn btn-ghost" type="button" data-book>{ico("calendar-days")}Schedule a 15-Min Call</button></div>
  {lead_form("home-lead")}
</div></section>''')


def about():
    team = "".join(f'''<div class="person"><div class="portrait">{ico("user")}</div><h3>[Solicitor name]</h3>
<p>{r}<br>[Years qualified], SRA ID [000000]</p></div>''' for r in ("Managing Partner", "Head of Family Law", "Head of Property", "Senior Solicitor, Disputes"))
    return page("about", "About Us", pagehead(f"About {FIRM}", "A UK law firm built around clear advice, visible fees and a solicitor who knows your matter.", "About Us") + f'''
<section class="sec"><div class="wrap two">
  <div class="photo">{thumb("hall", hv(20, 90, 597, 746))}</div>
  <div><h2>Advice you can act on</h2>
  <p style="margin-top:20px">{FIRM} advises individuals, families and businesses from our office in [town or city]. Established in [year], we work in plain English and tell you early about risks, costs and options.</p>
  <p>Every matter has a named solicitor. You will know who is responsible, how to reach them and what happens next.</p>
  <p>[Add your firm's story, sectors served, languages spoken and community links here.]</p>
  <button class="btn btn-gold" type="button" data-book>Book Free Consultation</button></div>
</div></section>
<section class="sec on-stone"><div class="wrap"><div class="sec-head"><h2>What you can expect</h2></div><div class="values">
  <div><h3>Plain English</h3><p>We explain the law and your choices without unnecessary jargon, and confirm key points in writing.</p></div>
  <div><h3>Costs in the open</h3><p>You see our fee, VAT and likely third-party costs before you decide. We tell you promptly if anything changes.</p></div>
  <div><h3>Care with your trust</h3><p>Your information is handled confidentially, and our complaints procedure is published for everyone to read.</p></div>
</div></div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><h2>Our solicitors</h2><p>Add real photographs and profiles. Clients and the SRA both expect to see who does the work.</p></div><div class="team">{team}</div></div></section>''' + cta_band())


def area_page(a):
    help_ = "".join(f"<li><b>{t}</b><span>{d}</span></li>" for t, d in a["help"])
    steps = "".join(f"<li><b>{t}</b><span>{d}</span></li>" for t, d in a["steps"])
    faqs = "".join(f"<details><summary>{q}</summary><p>{ans}</p></details>" for q, ans in a["faqs"])
    name, fee, note = a["fee"]
    n = int(fee.replace("£", "").replace(",", ""))
    others = "".join(f'<li><a class="textlink" href="#{o["slug"]}">{escape(o["title"])}</a></li>' for o in AREAS if o is not a)
    actions = ('<div class="actions"><button class="btn btn-gold" type="button" data-book>Book Free Consultation</button>'
               '<button class="btn btn-ghost" type="button" data-goto="home:sec-book" data-focus="name">Request a Free Callback</button></div>')
    return page(a["slug"], a["title"], pagehead(escape(a["title"]), a["lead"], "Practice Areas", actions) + f'''
<section class="sec"><div class="wrap cols"><div>
  <h2>How we can help</h2><ul class="helplist">{help_}</ul>
  <h2>{a["steps_title"]}</h2><ol class="steps">{steps}</ol>
  <h2 style="margin-top:56px">Common questions</h2><div class="faq">{faqs}</div>
  <p class="fine" style="margin-top:20px">General information about the law in England and Wales, not advice on your circumstances.</p>
</div><aside class="side">
  <div class="card"><h3>{name}</h3><div class="price">£{n * 1.2:,.0f} <small>including VAT</small></div>
    <p class="fine" style="margin-bottom:16px">From £{n:,} plus £{n * .2:,.0f} VAT. {note}. Sample figure.</p><a class="btn btn-line btn-block" href="#fees">See Our Fees</a></div>
  <div class="card dark"><h3>Speak to our team</h3><p>Free first conversation, in confidence.</p><a class="btn btn-gold btn-block" data-tel href="tel:02079460123">{ico("phone")}{PHONE}</a></div>
  <div class="card"><h3 style="margin-bottom:12px">Other practice areas</h3><ul class="ticks" style="margin:0">{others}</ul></div>
</aside></div></section>''' + cta_band())


def fees():
    items = []
    for i, f in enumerate(FEES):
        fee = f["fee"]
        costs = (f'About £{f["costs"]:,}. ' if f["costs"] else "") + f["costs_text"]
        items.append(f'''<details class="feeitem"{" open" if i == 0 else ""}><summary><h3>{f["title"]}</h3>
<strong>£{fee * 1.2:,.0f}<small>from, including VAT</small></strong>{ico("chevron-down")}</summary><dl>
<div><dt>Our fee</dt><dd>£{fee:,} plus VAT of £{fee * .2:,.0f} (fixed fee for a standard matter)</dd></div>
<div><dt>Third-party costs</dt><dd>{costs}</dd></div>
<div><dt>What is included</dt><dd>{f["stages"]}</dd></div>
<div><dt>Likely timescale</dt><dd>{f["time"]}</dd></div>
<div><dt>Who does the work</dt><dd>[Name, role, qualifications and experience], supervised by [name and role].</dd></div>
<div><dt>What costs extra</dt><dd>[List the events that fall outside this fee and the hourly rate that applies.]</dd></div></dl></details>''')
    return page("fees", "Fee Transparency", pagehead("Fee Transparency", "What our work is likely to cost, what is included and who will do it.", "Fee Transparency") + f'''
<section class="sec"><div class="wrap cols"><div>
  <div class="template-flag">{ico("info")}<span>Sample figures for demonstration. Replace them with your firm's real fees, disbursements and staff details before publishing.</span></div>
  {"".join(items)}
  <p class="fine">VAT is shown at 20%. Stamp Duty Land Tax or Land Transaction Tax is not included. Wills, divorce and other services are quoted on their practice area pages.</p>
</div><aside class="side"><div class="card" style="background:var(--stone)">{estimator("fees")}</div>
  <div class="card"><h3 style="margin-bottom:8px">Not satisfied?</h3><p>Our complaints procedure explains how to raise a concern, including with the Legal Ombudsman.</p><a class="textlink" href="#complaints">Read the Complaints Procedure</a></div></aside>
</div></section>''' + cta_band("Ask for a written quote"))


def reviews_page():
    return page("reviews", "Reviews", pagehead("Client Reviews", "Feedback from the people we have acted for, shown as they wrote it.", "Reviews") + f'''
<section class="sec on-stone"><div class="wrap"><div class="sec-head split"><h2>Recent feedback</h2>{score()}</div>{reviews_block()}</div></section>
<section class="sec"><div class="wrap"><div class="values">
  <div><h3>Everyone is invited</h3><p>We ask clients for feedback when their matter ends, whatever the outcome.</p></div>
  <div><h3>Shown unedited</h3><p>Reviews are published in the client's words. Any incentive would be clearly disclosed.</p></div>
  <div><h3>Problems are handled</h3><p>If something went wrong, our <a class="textlink" href="#complaints">complaints procedure</a> sets out how we put it right.</p></div>
</div></div></section>''' + cta_band())


def insights():
    return page("insights", "Insights / Blog", pagehead("Insights / Blog", "Short, practical guides to common legal questions.", "Insights") +
                f'<section class="sec"><div class="wrap">{posts()}</div></section>' + cta_band())


def article(a):
    body = "".join(f"<h2>{t}</h2>" if k == "h" else f"<p>{t}</p>" for k, t in a["body"])
    return page(a["slug"], a["title"], pagehead(a["title"], a["summary"], '<a href="#insights">Insights</a>') + f'''
<section class="sec"><div class="wrap cols"><article class="prose"><div class="template-flag">{ico("info")}<span>Sample article. General information only, to be reviewed by your solicitors before publishing.</span></div>{body}</article>
<aside class="side"><div class="card dark"><h3>Have a question about this?</h3><p>Book a free 15-minute call.</p><button class="btn btn-gold btn-block" type="button" data-book>Book Free Consultation</button></div>
<a class="btn btn-line" href="#insights">All insights</a></aside></div></section>''')


MAP = '''<div class="map"><svg viewBox="0 0 600 330" role="img" aria-label="Map placeholder showing the office location">
<rect width="600" height="330" fill="#E9ECF2"/><path d="M-20 270C130 245 260 330 620 255v95H-20z" fill="#C5D6EA"/>
<g stroke="#fff" fill="none" stroke-linecap="round"><path d="M-20 150 620 112" stroke-width="22"/><path d="M90-20 140 290M300-20 285 270M455-20 505 260" stroke-width="12"/><path d="M-20 60 620 38M-20 218 620 200" stroke-width="8"/><path d="M190-20 220 250M380-20 370 240M540-20 580 240" stroke-width="5"/></g>
<g transform="translate(292 126)"><path d="M0 0C-8-16-24-24-24-44a24 24 0 0 1 48 0C24-24 8-16 0 0z" fill="#0B1E3A"/><circle cy="-44" r="9" fill="#D9BD82"/></g>
<rect x="196" y="140" width="192" height="30" rx="3" fill="#0B1E3A"/><text x="292" y="160" text-anchor="middle" fill="#fff" font-size="13" font-family="Franklin, Arial">Your office (map placeholder)</text></svg></div>'''


def contact():
    return page("contact", "Contact", pagehead("Contact us", "Call, write or book a time. We reply to new enquiries within one working day.", "Contact") + f'''
<section class="sec on-stone"><div class="wrap book-grid"><div>
  <ul class="contactlist">
    <li>{ico("map-pin")}<span><b>Office</b>{ADDRESS}</span></li>
    <li>{ico("phone")}<span><b>Phone</b><a data-tel href="tel:02079460123">{PHONE}</a></span></li>
    <li>{ico("mail")}<span><b>Email</b><a data-mail href="mailto:enquiries@yourfirm.example">{EMAIL}</a></span></li>
    <li>{ico("clock")}<span><b>Opening hours</b>Monday to Friday, 9am to 5.30pm</span></li></ul>
  {MAP}</div>{lead_form("contact-lead")}</div></section>''')


def legal(key, title, blocks):
    body = "".join(f"<h2>{h}</h2><p>{t}</p>" for h, t in blocks)
    return page(key, title, pagehead(title, f"How {FIRMS} handles this.", title) + f'''
<section class="sec"><div class="wrap"><div class="prose"><div class="template-flag">{ico("info")}<span>Template wording. Your compliance officer or data protection lead must review and complete it before launch.</span></div>{body}
<p class="fine">Last updated: [date]</p></div></div></section>''')


def footer():
    areas = "".join(f'<li><a href="#{a["slug"]}">{escape(a["nav"])}</a></li>' for a in AREAS)
    quick = "".join(f'<li><a href="#{k}">{t}</a></li>' for k, t in (("privacy-policy", "Privacy Policy"), ("cookie-policy", "Cookie Policy"),
                    ("complaints", "Complaints Procedure"), ("terms", "Terms of Business"), ("accessibility", "Accessibility")))
    return f'''<footer><div class="wrap">
<div class="foot">
  <div>{brand_block()}<address><b style="color:#fff">Office address</b><br>{ADDRESS}<br><a data-tel href="tel:02079460123">{PHONE}</a><br><a data-mail href="mailto:enquiries@yourfirm.example">{EMAIL}</a><br>Monday to Friday, 9am to 5.30pm</address></div>
  <div><h4>Practice areas</h4><ul>{areas}</ul></div>
  <div><h4>Firm</h4><ul><li><a href="#about">About Us</a></li><li><a href="#fees">Fee Transparency</a></li><li><a href="#reviews">Reviews</a></li><li><a href="#insights">Insights / Blog</a></li><li><a href="#contact">Contact</a></li></ul></div>
  <div><h4>Quick links</h4><ul>{quick}<li><button class="linkbtn" type="button" data-cookie="manage">Cookie Settings</button></li></ul></div>
</div>
<div class="sra"><div>
  <p class="lead">{FIRMS} is authorised and regulated by the Solicitors Regulation Authority (SRA No: {SRANO}).</p>
  <p class="small">{FIRMS} is a trading name of [legal entity name], registered in England and Wales, company number [00000000]. Registered office: {ADDRESS}. VAT number [GB 000 0000 00]. A list of directors or members is open to inspection at the registered office.</p></div>
  <a class="sra-badge" href="https://www.sra.org.uk/consumers/register/" target="_blank" rel="noopener">{ico("shield-check")}<b>SRA Clickable Digital Badge</b><span>Placeholder: your official badge code goes here</span></a>
</div>
<div class="foot-end"><span>© 2026 {FIRMS}. All rights reserved.</span><span>Information on this website is general guidance and is not legal advice. Demo website: names, fees, reviews and badges are placeholders.</span></div>
</div></footer>'''


def overlays():
    prefs = [("Strictly necessary", "Needed for the site to work and to remember your choice.", "c-necessary", "checked disabled"),
             ("Analytics", "Helps us see which pages are useful.", "c-analytics", ""),
             ("Marketing", "Measures how our advertising performs.", "c-marketing", "")]
    pr = "".join(f'<div class="pref"><label for="{i}"><b>{t}</b><span>{d}</span></label><span class="switch"><input type="checkbox" id="{i}" {x}><i></i></span></div>' for t, d, i, x in prefs)
    swatch = "".join(f'<button type="button" data-theme="{k}" aria-pressed="false"><i style="background:linear-gradient(135deg,#0B1E3A 50%,{c} 50%)"></i>{n}</button>'
                     for k, c, n in (("gold", "#B8934F", "Navy &amp; Gold"), ("bronze", "#B07D56", "Navy &amp; Bronze"), ("champagne", "#D6C08C", "Navy &amp; Champagne")))

    def pf(name, label, ph, mode="text"):
        return f'<div class="field"><label for="p-{name}">{label}</label><input class="control" id="p-{name}" name="{name}" type="{mode}" maxlength="90" placeholder="{ph}"></div>'
    return f'''
<div class="cookies" id="cookies" role="region" aria-label="Cookie consent" hidden><div class="wrap">
  <p><b>Your privacy choices</b>We use necessary cookies to run this site. With your permission we would also use analytics and marketing cookies. <a href="#cookie-policy">Cookie Policy</a></p>
  <div class="actions"><button class="btn btn-navy" type="button" data-cookie="accept">Accept All</button><button class="btn btn-navy" type="button" data-cookie="reject">Reject Non-Essential</button><button class="btn btn-line" type="button" data-cookie="manage">Manage Cookies</button></div>
</div></div>
<dialog id="prefs" aria-labelledby="prefs-h"><div class="dlg-head"><h3 id="prefs-h">Manage cookies</h3><button class="x" type="button" data-close aria-label="Close">{ico("x")}</button></div>
  <div class="dlg-body">{pr}<div class="actions" style="margin-top:18px"><button class="btn btn-gold btn-sm" type="button" data-cookie="save">Save Choices</button><button class="btn btn-navy btn-sm" type="button" data-cookie="accept">Accept All</button><button class="btn btn-navy btn-sm" type="button" data-cookie="reject">Reject Non-Essential</button></div></div></dialog>
<dialog id="booking" class="booking" aria-labelledby="bk-h"><div class="bk">
  <div class="bk-side"><div data-b="firm">[Your Firm Name]</div><h2 id="bk-h">15-minute call</h2><ul>
    <li>{ico("clock")}15 minutes</li><li>{ico("phone")}We ring you</li><li>{ico("pound-sterling")}No charge</li><li>{ico("globe")}Times shown in UK time</li></ul></div>
  <div class="bk-main"><button class="x" type="button" data-close aria-label="Close booking">{ico("x")}</button>
    <div data-step="1"><h3>Pick a date and time</h3><div class="bk-pick"><div>
      <div class="cal-nav"><button type="button" data-prev aria-label="Previous month">{ico("chevron-left")}</button><span data-o="month" aria-live="polite"></span><button type="button" data-next aria-label="Next month">{ico("chevron-right")}</button></div>
      <div class="cal"></div></div><div><p class="slots-label" aria-live="polite"></p><div class="slots"></div></div></div></div>
    <div data-step="2" hidden><h3>Your details</h3><p class="demo-flag" style="margin-top:0" data-o="when"></p>
      <form>{field("bk", "name", "Full name", "text", "name")}{field("bk", "email", "Email", "email", "email")}{field("bk", "phone", "Phone", "tel", "tel")}
      <div class="actions"><button class="btn btn-gold" type="submit">Confirm Call</button><button class="btn btn-line" type="button" data-back>Change time</button></div>
      <p class="privacy">{ico("lock")}<span>Your information is strictly confidential and protected under UK GDPR.</span></p></form></div>
    <div data-step="3" class="done" hidden><div class="ring">{ico("check")}</div><h3 style="margin-right:0">Time selected</h3><p data-o="confirm"></p>
      <p class="demo-flag">Demo mode: no call was booked and no details were sent. A live site connects this to your calendar.</p><button class="btn btn-navy" type="button" data-close>Done</button></div>
  </div></div></dialog>
<div class="mobilebar"><button class="btn mb-brand" type="button" data-brand-open aria-label="Add your branding">{ico("palette")}</button><a class="btn btn-line" data-tel href="tel:02079460123">{ico("phone")}Call</a><button class="btn btn-gold" type="button" data-book>Book Free Consultation</button></div>
<button class="btn btn-sm brandbtn" id="brandBtn" type="button" aria-expanded="false" aria-controls="panel">{ico("palette")}<span>Add your branding</span></button>
<aside class="panel" id="panel" aria-label="Personalise this demo" hidden><div class="dlg-head"><h3>Preview with your branding</h3><button class="x" id="panelClose" type="button" aria-label="Close">{ico("x")}</button></div>
  <div class="dlg-body"><p class="fine" style="margin:0 0 16px">Type to see the website, including the brass nameplate, update instantly. Nothing leaves your browser.</p>
  <form id="brandForm">{pf("firm", "Firm name", "e.g. Your Name &amp; Co")}{pf("type", "Under the name", "Solicitors")}{pf("phone", "Phone", "020 7946 0123", "tel")}{pf("email", "Email", "enquiries@yourfirm.example")}{pf("address", "Office address", "123 Fleet Street, London, EC4A 2AB")}{pf("sra", "SRA number", "000000")}
  <div class="field"><span class="legend">Colour theme</span><div class="swatches">{swatch}</div></div>
  <div class="field"><label for="logoFile">Logo (optional)</label><input class="control" id="logoFile" type="file" accept="image/*"></div>
  <div class="field"><label for="photoFile">Your own hero photo (replaces the 3D door)</label><input class="control" id="photoFile" type="file" accept="image/*"></div>
  <div class="actions"><button class="btn btn-gold btn-sm" type="submit">View Website</button><button class="btn btn-line btn-sm" type="button" id="shareBtn">Copy Share Link</button><button class="btn btn-line btn-sm" type="button" id="resetBtn">Reset</button></div></form></div></aside>
<div class="toast" id="toast" role="status" hidden></div>'''


def build():
    css = fonts() + (SRC / "styles.css").read_text()
    js = (SRC / "app.js").read_text()
    pages = [home(), about(), *[area_page(a) for a in AREAS], fees(), reviews_page(), insights(),
             *[article(a) for a in ARTICLES], contact(), *[legal(k, t, b) for k, (t, b) in LEGAL.items()]]
    site = {"render": meta, "areas": [a["slug"] for a in AREAS], "fees": FEES}
    favicon = ("data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='4' fill='%230B1E3A'/%3E"
               "%3Cpath d='M5 23a11 11 0 0 1 22 0M12 23a4 4 0 0 1 8 0M5 23h22M16 19v-7M13 20l-5-5M19 20l5-5' fill='none' stroke='%23D9BD82' stroke-width='1.8'/%3E%3C/svg%3E")
    loader = ("for(const e of document.querySelectorAll('[data-img]'))"
              "e.setAttribute(e.tagName==='IMG'?'src':'href',SITE.img[e.dataset.img]);")
    html = f'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>[Your Firm Name] | UK Solicitors (Demo)</title>
<meta name="description" content="Demo website for a UK law firm: practice areas, transparent fees, reviews and online booking.">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#0B1E3A">
<link rel="icon" href="{favicon}">
<style>{css}</style>
</head>
<body>
<script>document.documentElement.classList.add('js')</script>
{sprite()}
{header()}
<main id="main" tabindex="-1">
{"".join(pages)}
</main>
{footer()}
{overlays()}
<noscript><style>.hero-art,.scales-hint,.brandbtn{{display:none}}</style></noscript>
<script>window.SITE={json.dumps({**site, "img": IMG}, ensure_ascii=False).replace("</", "<\\/")};{loader}</script>
<script type="text/plain" id="scales-src">{scales_bundle()}</script>
<script>{js}</script>
</body>
</html>'''
    out = ROOT / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"built {out}  {out.stat().st_size / 1024:.0f} KB")


build()
