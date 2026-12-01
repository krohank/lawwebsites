"""Build the website.  Run: npm run build

public/            the deployable site: index.html plus cached assets (Vercel serves this folder)
dist/preview.html  the same site as one file, for offline previews (not committed)
"""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "src"))
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
from content import *  # noqa: E402,F401,F403

SRC, PKG, RENDER = ROOT / "src", ROOT / "node_modules", ROOT / "render"
PUBLIC, DIST = ROOT / "public", ROOT / "dist"


# ------------------------------------------------------------------ assets
def hero_image():
    im = Image.open(RENDER / "hero.png").convert("RGB")
    W, H = im.size
    # blend in the touch-up patches (cleaner door reveal and arch lining) if rendered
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


def webp_bytes(im, q):
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=q, method=6)
    return buf.getvalue()


hall = Image.open(RENDER / "open.png").convert("RGB")
meta = json.loads((RENDER / "open.png.json").read_text())
IMAGES = {"door": webp_bytes(hero_image(), 84), "hall": webp_bytes(hall, 82)}
HALL_W, HALL_H = hall.size

FONTS = [
    ("Caslon Display", "400", "caslon-display", PKG / "@fontsource/libre-caslon-display/files/libre-caslon-display-latin-400-normal.woff2"),
    ("Caslon Text", "400", "caslon-text", PKG / "@fontsource/libre-caslon-text/files/libre-caslon-text-latin-400-normal.woff2"),
    ("Franklin", "100 900", "franklin", PKG / "@fontsource-variable/libre-franklin/files/libre-franklin-latin-wght-normal.woff2"),
]


def font_css(urls):
    return "".join(
        f"@font-face{{font-family:'{n}';font-weight:{w};font-style:normal;font-display:swap;"
        f"src:url({urls[key]}) format('woff2')}}\n" for n, w, key, _ in FONTS)


ICONS = """users plane house briefcase-business scroll-text gavel receipt user-check clock lock phone mail
map-pin calendar-days calendar-plus chevron-down chevron-left chevron-right menu x star shield-check landmark check
pause play palette info badge-check pound-sterling globe user door-open""".split()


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
                   check=True, env={**os.environ, "NODE_PATH": str(PKG)}, cwd=SRC)
    js = out.read_text()
    shutil.rmtree(out.parent)
    return js.replace("var Scales3D=", "window.Scales3D=", 1)


# ------------------------------------------------------------------ components
def tel(inner, cls="", label=""):
    extra = (f' class="{cls}"' if cls else "") + (f' aria-label="{label}"' if label else "")
    return f'<a{extra} data-tel href="tel:02079460123">{inner}</a>'


def mail(inner):
    return f'<a data-mail href="mailto:enquiries@yourfirm.example">{inner}</a>'


def book_btn(cls="btn-gold", label="Book Free Consultation", icon=""):
    return f'<button class="btn {cls}" type="button" data-book>{ico(icon) if icon else ""}{label}</button>'


def brand_block():
    return (f'<a class="brand" href="#home"><span class="brand-mark">{FANLIGHT}</span>'
            '<span><span class="brand-name" data-b="logo">[Your Firm Logo]</span>'
            '<span class="brand-type" data-b="type">Solicitors</span></span></a>')


NAV = [("home", "Home"), ("about", "About Us"), (None, "Practice Areas"), ("fees", "Fee Transparency"),
       ("reviews", "Reviews"), ("insights", "Insights / Blog"), ("contact", "Contact")]


def header():
    items, mob = [], []
    for key, label in NAV:
        if key:
            items.append(f'<li><a class="nl" href="#{key}" data-nav="{key}">{label}</a></li>')
            mob.append(f'<a href="#{key}" data-nav="{key}">{label}</a>')
        else:
            drop = "".join(f'<a href="#{a["slug"]}" data-nav="{a["slug"]}">{ico(a["icon"])}{escape(a["title"])}</a>' for a in AREAS)
            items.append(f'<li><button class="nl" id="areasBtn" type="button" aria-expanded="false" aria-controls="areasMenu">{label}{ico("chevron-down")}</button>'
                         f'<div class="drop" id="areasMenu" hidden>{drop}</div></li>')
            mob.append(f'<details><summary>{label}{ico("chevron-down")}</summary>' +
                       "".join(f'<a href="#{a["slug"]}" data-nav="{a["slug"]}">{escape(a["title"])}</a>' for a in AREAS) + "</details>")
    ticks = f"<span>{escape(TICKER)}</span>" * 2
    return f'''
<a class="skip" href="#main" data-skip>Skip to content</a>
<div class="demo-strip" role="region" aria-label="Demo notice">
  <p class="sr-only">{escape(TICKER)}</p>
  <div class="ticker-view" aria-hidden="true"><div class="ticker-track">{ticks}</div></div>
  <button class="ticker-pause" type="button" aria-label="Pause the moving notice" aria-pressed="false">{ico("pause")}</button>
  <button class="brand-open" id="brandBtn" type="button" aria-expanded="false" aria-controls="panel">{ico("palette")}<span>Add your name</span></button>
</div>
<header class="top"><div class="wrap top-in">
  {brand_block()}
  {tel(f'{ico("phone")}<span><small>{HOURS}</small><b>{PHONE}</b></span>', "top-phone")}
  {book_btn()}
  {tel(ico("phone"), "iconbtn", "Call us")}
  <button class="iconbtn" id="menuBtn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="drawer">{ico("menu")}</button>
</div></header>
<nav class="nav" aria-label="Main"><div class="wrap nav-in"><ul>{"".join(items)}</ul>
  <div class="nav-cta">{tel(PHONE, "nav-tel")}{book_btn()}</div>
</div></nav>
<div class="drawer" id="drawer" role="dialog" aria-modal="true" aria-label="Menu" hidden>
  <div class="drawer-head"><span data-b="firm">[Your Firm Name]</span><button class="iconbtn" id="drawerClose" type="button" aria-label="Close menu">{ico("x")}</button></div>
  {"".join(mob)}
  <div class="actions">{book_btn()}
  {tel(ico("phone") + PHONE, "btn btn-ghost")}</div>
</div>'''


def field(pid, name, label, kind="text", auto="", selected="", required=True):
    fid = f"{pid}-{name}"
    req = " required" if required else ""
    if kind == "textarea":
        ctl = f'<textarea class="control" id="{fid}" name="{name}" maxlength="1500" aria-describedby="{fid}-e"{req}></textarea>'
    elif kind == "area":
        titles = [escape(a["title"]) for a in AREAS] + ["Something else"]
        opts = "".join(f'<option{" selected" if t == selected else ""}>{t}</option>' for t in titles)
        ctl = f'<select class="control" id="{fid}" name="{name}" aria-describedby="{fid}-e"{req}><option value="">Select a practice area</option>{opts}</select>'
    else:
        ctl = f'<input class="control" id="{fid}" name="{name}" type="{kind}" autocomplete="{auto}" maxlength="120" aria-describedby="{fid}-e"{req}>'
    return f'<div class="field"><label for="{fid}">{label}</label>{ctl}<span class="err" id="{fid}-e" aria-live="polite"></span></div>'


HONEYPOT = '<div class="hp" aria-hidden="true"><label>Leave this empty<input name="hp_field" tabindex="-1" autocomplete="off"></label></div>'


def lead_form(pid, area="", book=True):
    alt = f'<div class="alt">{book_btn("btn-line btn-block", "Schedule a 15-Min Call", "calendar-days")}</div>' if book else ""
    return f'''<div class="formcard">
<form class="lead" aria-labelledby="{pid}-h">
  <h3 id="{pid}-h">Request a free callback</h3>
  {field(pid, "name", "Full name", "text", "name")}
  <div class="row2">{field(pid, "email", "Email", "email", "email")}{field(pid, "phone", "Phone", "tel", "tel")}</div>
  {field(pid, "area", "Practice area", "area", selected=escape(area))}
  {field(pid, "message", "Brief message", "textarea")}
  <label class="check"><input type="checkbox" name="updates"><span>Email me occasional legal updates (optional)</span></label>
  {HONEYPOT}
  <div class="formerr" role="alert" hidden></div>
  <button class="btn btn-gold btn-block" type="submit">Request a Free Callback</button>
  <p class="privacy">{ico("lock")}<span>Your information is strictly confidential and protected under UK GDPR. <a href="#privacy-policy">Privacy Policy</a></span></p>
  {alt}
</form>
<div class="done" hidden tabindex="-1">
  <h3 data-o="title"></h3>
  <p data-o="msg"></p>
  <p class="demo-flag" data-o="flag" hidden>Demo mode: we sent and stored nothing. A connected site emails this enquiry to your team.</p>
  <button class="btn btn-line" type="button" data-again>Send another enquiry</button>
</div></div>'''


def estimator(pid):
    opts = "".join(f'<option value="{f["id"]}">{escape(f["short"])}</option>' for f in FEES)
    return f'''<form data-est aria-label="Legal fee estimator">
  <div class="field"><label for="{pid}-svc">Service</label><select class="control" id="{pid}-svc" name="service">{opts}</select></div>
  <div data-property><label class="check"><input type="checkbox" name="leasehold"><span>Leasehold property (+£350)</span></label>
  <label class="check"><input type="checkbox" name="mortgage"><span>Mortgage to arrange or repay (+£150)</span></label></div>
  <label class="check"><input type="checkbox" name="complex"><span>Complex matter (+25%)</span></label>
  <div class="quote" aria-live="polite"><dl>
    <div><dt>Our fee</dt><dd data-o="fee"></dd></div>
    <div><dt>VAT at 20%</dt><dd data-o="vat"></dd></div>
    <div><dt>Third-party costs</dt><dd data-o="costs"></dd></div>
    <div class="total"><dt data-o="label">Estimated total</dt><dd data-o="total"></dd></div>
  </dl></div>
  <p class="fine" data-o="note"></p>
  <p class="fine">Sample figures. Your real fees replace them before launch.</p>
</form>'''


def stamp_duty(pid):
    buyers = (("mover", "Moving home, or buying your only property"), ("first", "First-time buyer"),
              ("additional", "Buying an additional property"))
    radios = "".join(f'<label class="check"><input type="radio" name="buyer" value="{v}"{" checked" if v == "mover" else ""}><span>{t}</span></label>' for v, t in buyers)
    return f'''<form data-sdlt aria-label="Stamp Duty calculator" novalidate>
  <div class="field"><label for="{pid}-price">Property price</label>
    <div class="money"><span aria-hidden="true">£</span><input class="control" id="{pid}-price" name="price" inputmode="numeric" autocomplete="off" maxlength="12" value="295,000"></div></div>
  <fieldset><legend>Your situation</legend>{radios}
    <p class="hint">Still own your old home on completion day? Choose additional property.</p></fieldset>
  <label class="check"><input type="checkbox" name="nonres"><span>A buyer spent under 183 days in the UK in the last 12 months (+2%)</span></label>
  <div class="quote" aria-live="polite">
    <dl><div class="total"><dt>Stamp Duty</dt><dd data-o="total"></dd></div></dl>
    <table class="bands"><caption class="sr-only">Stamp Duty by price band</caption><thead><tr><th scope="col">Part of the price</th><th scope="col">Rate</th><th scope="col">Tax</th></tr></thead><tbody data-o="rows"></tbody></table>
    <p class="fine" data-o="msg"></p>
  </div>
  <p class="fine">Residential purchases by individuals in England and Northern Ireland. Wales and Scotland charge different taxes. We checked these rates on <a href="https://www.gov.uk/stamp-duty-land-tax/residential-property-rates" target="_blank" rel="noopener">GOV.UK</a> on 1 December 2026. Ask a solicitor to confirm your figure.</p>
</form>'''


def calculator(pid):
    return f'''<div class="calc" data-calc>
  <div class="tabs" role="tablist" aria-label="Choose a calculator">
    <button type="button" role="tab" id="{pid}-tab-fee" data-tab="fee" aria-controls="{pid}-fee" aria-selected="true">Legal fees</button>
    <button type="button" role="tab" id="{pid}-tab-sdlt" data-tab="sdlt" aria-controls="{pid}-sdlt" aria-selected="false" tabindex="-1">Stamp Duty</button>
  </div>
  <div role="tabpanel" id="{pid}-fee" aria-labelledby="{pid}-tab-fee" data-panel="fee">{estimator(pid)}</div>
  <div role="tabpanel" id="{pid}-sdlt" aria-labelledby="{pid}-tab-sdlt" data-panel="sdlt" hidden>{stamp_duty(pid + "-sd")}</div>
</div>'''


def areas_grid():
    cells = "".join(f'''<li><a href="#{a["slug"]}">{ico(a["icon"])}<h3>{escape(a["title"])}</h3><p>{a["card"]}</p>
<span class="textlink">Learn More<span class="sr-only"> about {escape(a["title"])}</span></span></a></li>''' for a in AREAS)
    return f'<ul class="areas">{cells}</ul>'


STARS = ico("star") * 5


def reviews_block():
    cards = "".join(f'''<figure class="review"><span class="stars" role="img" aria-label="5 out of 5 stars, sample">{STARS}</span>
  <h3>{t}</h3><blockquote><p>{quote}</p></blockquote>
  <figcaption><b>[Client name]</b><span>{where}</span><span>{src}</span></figcaption></figure>''' for t, quote, where, src in REVIEWS)
    return (f'<div class="reviews">{cards}</div><p class="note">Sample layout. Your genuine Google or Trustpilot '
            'reviews go here before launch.</p>')


def score():
    return f'<div class="score"><b>4.9</b><span><span class="stars" aria-hidden="true">{STARS}</span>Sample rating</span></div>'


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
<h3>{a["title"]}</h3><p>{a["summary"]}</p><small>{a["area"]}, {a["read"]}, sample article</small></a>''' for a in ARTICLES) + "</div>"


def cta_band(title="Talk to a solicitor about your matter"):
    return (f'<div class="cta-band"><div class="wrap"><h2>{title}</h2><div class="actions">{book_btn()}'
            '<button class="btn btn-line" type="button" data-goto="home:sec-book" data-focus="name">Request a Free Callback</button></div></div></div>')


def pagehead(title, lead, crumbs="", actions=""):
    c = f'<nav class="crumbs" aria-label="Breadcrumb"><a href="#home">Home</a> / {crumbs}</nav>' if crumbs else ""
    return f'<div class="pagehead"><div class="wrap">{c}<h1>{title}</h1><p>{lead}</p>{actions}</div></div>'


def flag(text):
    return f'<p class="template-flag">{ico("info")}<span>{text}</span></p>'


def page(name, title, body):
    active = " active" if name == "home" else ""
    return f'<div class="page{active}" data-page="{name}" data-title="{escape(title)}">{body}</div>'


# ------------------------------------------------------------------ pages
def home():
    why = "".join(f'<li>{ico(i)}<h3>{t}</h3><p>{d}</p></li>' for i, t, d in WHY)
    badges = [("landmark", "The Law Society", "Membership badge"),
              ("badge-check", "Lexcel Accredited", "Practice management standard"),
              ("star", "Trustpilot 4.9/5 Rating", f'<span class="stars" aria-hidden="true">{STARS}</span>'),
              ("shield-check", "SRA Regulated", f"SRA No. {SRANO}")]
    bl = "".join(f'<li>{ico(i)}<div><b>{t}</b><span>{s}</span></div></li>' for i, t, s in badges)
    doors = "".join(f'<li><a href="#{a["slug"]}">{ico(a["icon"])}<span>{escape(a["nav"])}</span></a></li>' for a in AREAS)
    ticks = "".join(f"<li>{ico('check')}{t}</li>" for t in (
        "Our fee, with VAT on its own line and in the total", "Court, search and government costs",
        "Included work, key stages and timescales", "Your solicitor's name and experience"))
    return page("home", "Home", f'''
<section class="hero" aria-labelledby="hero-h">
  <div class="hero-copy">
    <h1 id="hero-h">Trusted Legal Expertise Tailored to Protect Your Rights &amp; Future</h1>
    <p class="hero-sub">Specialist UK Solicitors offering clear, practical legal advice for individuals and businesses.</p>
    <div class="actions"><button class="btn btn-gold" type="button" data-goto="home:sec-book" data-focus="name">Request a Free Callback</button>
    <button class="btn btn-line" type="button" data-goto="home:sec-areas">Explore Practice Areas</button></div>
    <form class="tryname" id="tryForm">
      <label for="tryName">See this website with your firm's name</label>
      <div><input class="control" id="tryName" type="text" maxlength="60" placeholder="Type your firm name" autocomplete="organization" enterkeyhint="done">
      <button class="btn btn-navy" type="submit">Preview</button></div>
      <p>It goes on the logo, door plate and footer. It stays in your browser. <button type="button" id="tryMore">Add logo and colours</button></p>
    </form>
    <p class="hero-call">Or call {tel(PHONE)}, {HOURS}.</p>
  </div>
  <div class="hero-art">
    <div class="zoom"><div class="stage">
      <img class="facade" data-img="door" width="1200" height="1500" fetchpriority="high" alt="Navy blue Georgian front door of a solicitors' office, with a brass nameplate beside it">
      <div class="opening shut"><img class="hall" data-img="hall" alt="">
        <div class="leaf"><div class="leaf-face"></div><div class="leaf-edge"></div></div></div>
      <div class="spill"></div>
      <svg class="plate" role="img" aria-label="Brass nameplate showing the firm name"></svg>
    </div></div>
    <button class="btn door-btn btn-sm" type="button">{ico("door-open")}Step inside</button>
    <div class="welcome" role="group" aria-labelledby="welcome-h" hidden><h2 id="welcome-h">Come in. Pick your matter.</h2>
      <ul>{doors}</ul><button class="linkbtn" type="button" data-stepback>Step back outside</button></div>
  </div>
</section>
<section class="trust" aria-label="Accreditations and ratings"><div class="wrap"><ul class="badges">{bl}</ul>
<p class="trust-note">Sample badges. We add official logos for the accreditations your firm holds.</p></div></section>
<section class="sec" id="sec-areas"><div class="wrap">
  <div class="sec-head split"><h2>Practice areas</h2><p>Open an area to see the services, the stages and a sample fee.</p></div>
  {areas_grid()}
</div></section>
<section class="sec on-navy" id="sec-why"><div class="wrap why-grid">
  <div><div class="sec-head"><h2>Why choose us</h2><p>You get a named solicitor and a written price before work starts.</p></div>
    <ul class="why-points">{why}</ul></div>
  <div><div class="scales" role="img" aria-label="Three-dimensional brass scales of justice. Drag to turn."><div class="fallback">{ico("gavel")}</div></div>
    <p class="scales-hint">Drag the scales to turn them</p></div>
</div></section>
<section class="sec on-paper" id="sec-fees"><div class="wrap"><div class="pricebox">
  <div><h2>Full Price Transparency&nbsp;– No Hidden Legal Fees</h2>
    <p>Before we start, you receive a written quote that shows:</p>
    <ul class="ticks">{ticks}</ul>
    <a class="btn btn-navy" href="#fees">See Our Fees</a></div>
  <div id="home-calc">{calculator("home")}</div>
</div></div></section>
<section class="sec" id="sec-reviews"><div class="wrap">
  <div class="sec-head split"><h2>Client reviews</h2>{score()}</div>
  {reviews_block()}
</div></section>
<section class="sec on-navy" id="sec-book"><div class="wrap book-grid">
  <div><div class="sec-head"><h2>Tell us about your matter</h2><p>Your first conversation is free. Send a few lines, or choose a time for a 15-minute call.</p></div>
    <ol class="steps"><li><b>We call you back</b><span>Within 24 hours on working days.</span></li>
    <li><b>You get a written quote</b><span>Fee, VAT and likely third-party costs.</span></li>
    <li><b>Your solicitor starts work</b><span>After identity checks and your signature on our terms.</span></li></ol>
    {book_btn("btn-ghost", "Schedule a 15-Min Call", "calendar-days")}</div>
  {lead_form("home-lead", book=False)}
</div></section>''')


def about():
    team = "".join(f'''<div class="person"><div class="portrait">{ico("user")}</div><h3>[Solicitor name]</h3>
<p>{r}<br>[Years qualified], SRA ID [000000]</p></div>''' for r in ROLES)
    return page("about", "About Us", pagehead(f"About {FIRM}", "A UK law firm for individuals and businesses.", "About Us") + f'''
<section class="sec"><div class="wrap two">
  <div class="photo">{thumb("hall", hv(20, 90, 597, 746))}</div>
  <div><h2>Our firm</h2>
  <p class="intro">{FIRM} opened in [year] and works from [town or city]. We advise individuals, families and businesses.</p>
  <p>A named solicitor takes your matter. You get their contact details and a written plan.</p>
  <p>[Add your firm's story, sectors, languages and community links here.]</p>
  {book_btn()}</div>
</div></section>
<section class="sec on-paper"><div class="wrap"><div class="sec-head"><h2>Our commitments</h2></div><div class="values">
  <div><h3>Plain English</h3><p>We explain your options without jargon and confirm key points in writing.</p></div>
  <div><h3>Costs in writing</h3><p>You see the fee, VAT and third-party costs before you decide. We tell you if they change.</p></div>
  <div><h3>A route to complain</h3><p>We publish our complaints procedure, including your right to contact the Legal Ombudsman.</p></div>
</div></div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><h2>Our solicitors</h2><p>Add your solicitors' photos and profiles here.</p></div><div class="team">{team}</div></div></section>''' + cta_band())


def area_page(a):
    slug, title = a["slug"], escape(a["title"])
    help_ = "".join(f"<li><b>{t}</b><span>{d}</span></li>" for t, d in a["help"])
    steps = "".join(f"<li><b>{t}</b><span>{d}</span></li>" for t, d in a["steps"])
    faqs = "".join(f"<details><summary>{q}</summary><p>{ans}</p></details>" for q, ans in a["faqs"])
    name, fee, note = a["fee"]
    n = int(fee.replace("£", "").replace(",", ""))
    others = "".join(f'<li><a class="textlink" href="#{o["slug"]}">{escape(o["title"])}</a></li>' for o in AREAS if o is not a)
    actions = (f'<div class="actions">{book_btn()}'
               f'<button class="btn btn-ghost" type="button" data-goto="{slug}:{slug}-ask" data-focus="name">Request a Free Callback</button></div>')
    extra = ""
    if slug == "conveyancing":
        extra = f'<h2>Stamp Duty calculator</h2><div class="calc standalone">{stamp_duty("conv-sd")}</div>'
    return page(slug, a["title"], pagehead(title, a["lead"], "Practice Areas", actions) + f'''
<section class="sec"><div class="wrap cols"><div class="stack">
  <h2>Services</h2><ul class="helplist">{help_}</ul>
  <h2>{a["steps_title"]}</h2><ol class="steps">{steps}</ol>
  {extra}
  <h2>Common questions</h2><div class="faq">{faqs}</div>
  <p class="fine">General information about the law in England and Wales. Ask us before you act on it.</p>
</div><aside class="side">
  <div class="card"><h3>{name}</h3><div class="price">£{n * 1.2:,.0f} <small>including VAT</small></div>
    <p class="fine">From £{n:,} plus £{n * .2:,.0f} VAT. {note}. Sample figure.</p><a class="btn btn-line btn-block" href="#fees">See Our Fees</a></div>
  <div class="card dark"><h3>Speak to our team</h3><p>Your first conversation is free and confidential.</p>{tel(ico("phone") + PHONE, "btn btn-gold btn-block")}</div>
  <div class="card"><h3>Other practice areas</h3><ul class="plainlist">{others}</ul></div>
</aside></div></section>
<section class="sec on-navy" id="{slug}-ask"><div class="wrap book-grid">
  <div><div class="sec-head"><h2>Ask about your matter</h2><p>Send a few lines and we call you back within 24 hours on working days.</p></div>
    <p>You can also call {tel(PHONE)}, {HOURS}.</p></div>
  {lead_form(slug + "-lead", a["title"])}
</div></section>''')


def fees():
    items = []
    for i, f in enumerate(FEES):
        fee = f["fee"]
        costs = (f'About £{f["costs"]:,}. ' if f["costs"] else "") + f["costs_text"]
        items.append(f'''<details class="feeitem"{" open" if i == 0 else ""}><summary><h3>{f["title"]}</h3>
<strong>£{fee * 1.2:,.0f}<small>from, including VAT</small></strong>{ico("chevron-down")}</summary><dl>
<div><dt>Our fee</dt><dd>£{fee:,} plus £{fee * .2:,.0f} VAT, fixed for a standard matter</dd></div>
<div><dt>Third-party costs</dt><dd>{costs}</dd></div>
<div><dt>Included work</dt><dd>{f["stages"]}</dd></div>
<div><dt>Timescale</dt><dd>{f["time"]}</dd></div>
<div><dt>Your team</dt><dd>[Name, role, qualifications and experience], supervised by [name and role].</dd></div>
<div><dt>Extra charges</dt><dd>[List the events outside this fee and the hourly rate for them.]</dd></div></dl></details>''')
    return page("fees", "Fee Transparency", pagehead("Fee Transparency", "Sample fees, included work and timescales.", "Fee Transparency") + f'''
<section class="sec"><div class="wrap cols"><div>
  {flag("Sample figures. Add your real fees, third-party costs and staff details before launch.")}
  {"".join(items)}
  <p class="fine">We add VAT at 20%. These figures leave out Stamp Duty Land Tax and Land Transaction Tax. You can see sample fees for Wills, divorce and other services on their practice area pages.</p>
</div><aside class="side"><div class="card calc-card" id="fees-calc">{calculator("fees")}</div>
  <div class="card"><h3>Complaints</h3><p>Read how to raise a concern and how to reach the Legal Ombudsman.</p><a class="textlink" href="#complaints">Complaints Procedure</a></div></aside>
</div></section>''' + cta_band("Ask for a written quote"))


def reviews_page():
    return page("reviews", "Reviews", pagehead("Client Reviews", "Our clients' feedback, in their own words.", "Reviews") + f'''
<section class="sec"><div class="wrap"><div class="sec-head split"><h2>Recent feedback</h2>{score()}</div>{reviews_block()}</div></section>
<section class="sec on-paper"><div class="wrap"><div class="values">
  <div><h3>We ask each client</h3><p>We request feedback when a matter ends, whatever the result.</p></div>
  <div><h3>We publish it unedited</h3><p>We keep the client's wording and disclose any incentive.</p></div>
  <div><h3>If something goes wrong</h3><p>Our <a class="textlink" href="#complaints">complaints procedure</a> sets out the steps and deadlines.</p></div>
</div></div></section>''' + cta_band())


def insights():
    return page("insights", "Insights / Blog", pagehead("Insights / Blog", "Short guides on fees, property and Wills.", "Insights") +
                f'<section class="sec"><div class="wrap">{posts()}</div></section>' + cta_band())


def article(a):
    body = "".join(f"<h2>{t}</h2>" if k == "h" else f"<p>{t}</p>" for k, t in a["body"])
    extra = ('<p><button class="textlink linkbtn" type="button" data-goto="conveyancing:conv-sd-price">Work out the Stamp Duty on a purchase</button></p>'
             if a["slug"] == "insight-leasehold" else "")
    return page(a["slug"], a["title"], pagehead(a["title"], a["summary"], '<a href="#insights">Insights</a>') + f'''
<section class="sec"><div class="wrap cols"><article class="prose">{flag("Sample article with general information. Your solicitors should review it before launch.")}{body}{extra}</article>
<aside class="side"><div class="card dark"><h3>Questions on this topic?</h3><p>Book a free 15-minute call.</p>{book_btn("btn-gold btn-block")}</div>
<a class="btn btn-line" href="#insights">All insights</a></aside></div></section>''')


MAP = '''<div class="map"><svg viewBox="0 0 600 330" role="img" aria-label="Map placeholder showing the office location">
<rect width="600" height="330" fill="#E9ECF2"/><path d="M-20 270C130 245 260 330 620 255v95H-20z" fill="#C5D6EA"/>
<g stroke="#fff" fill="none" stroke-linecap="round"><path d="M-20 150 620 112" stroke-width="22"/><path d="M90-20 140 290M300-20 285 270M455-20 505 260" stroke-width="12"/><path d="M-20 60 620 38M-20 218 620 200" stroke-width="8"/><path d="M190-20 220 250M380-20 370 240M540-20 580 240" stroke-width="5"/></g>
<g transform="translate(292 126)"><path d="M0 0C-8-16-24-24-24-44a24 24 0 0 1 48 0C24-24 8-16 0 0z" fill="#0B1E3A"/><circle cy="-44" r="9" fill="#D8BE88"/></g>
<rect x="196" y="140" width="192" height="30" rx="2" fill="#0B1E3A"/><text x="292" y="160" text-anchor="middle" fill="#fff" font-size="13" font-family="Franklin, Arial">Your office (map placeholder)</text></svg></div>'''


def contact():
    return page("contact", "Contact", pagehead("Contact us", "Call, email or book a time. We reply within 24 hours on working days.", "Contact") + f'''
<section class="sec on-paper"><div class="wrap book-grid"><div>
  <ul class="contactlist">
    <li>{ico("map-pin")}<span><b>Office</b>{ADDRESS}</span></li>
    <li>{ico("phone")}<span><b>Phone</b>{tel(PHONE)}</span></li>
    <li>{ico("mail")}<span><b>Email</b>{mail(EMAIL)}</span></li>
    <li>{ico("clock")}<span><b>Opening hours</b>{HOURS}</span></li></ul>
  {MAP}</div>{lead_form("contact-lead")}</div></section>''')


def legal(key, title, blocks):
    body = "".join(f"<h2>{h}</h2><p>{t}</p>" for h, t in blocks)
    return page(key, title, pagehead(title, "Template wording for your firm to review.", title) + f'''
<section class="sec"><div class="wrap"><div class="prose">{flag("Template. Your compliance officer or data protection lead must complete it before launch.")}{body}
<p class="fine">Last updated: [date]</p></div></div></section>''')


def footer():
    areas = "".join(f'<li><a href="#{a["slug"]}">{escape(a["nav"])}</a></li>' for a in AREAS)
    quick = "".join(f'<li><a href="#{k}">{t}</a></li>' for k, t in (("privacy-policy", "Privacy Policy"), ("cookie-policy", "Cookie Policy"),
                    ("complaints", "Complaints Procedure"), ("terms", "Terms of Business"), ("accessibility", "Accessibility")))
    return f'''<footer><div class="wrap">
<div class="foot">
  <div>{brand_block()}<address><b>Office address</b><br>{ADDRESS}<br>{tel(PHONE)}<br>{mail(EMAIL)}<br>{HOURS}</address></div>
  <div><h2>Practice areas</h2><ul>{areas}</ul></div>
  <div><h2>Firm</h2><ul><li><a href="#about">About Us</a></li><li><a href="#fees">Fee Transparency</a></li><li><button class="linkbtn" type="button" data-goto="fees:fees-calc" data-opentab="sdlt">Stamp Duty calculator</button></li><li><a href="#reviews">Reviews</a></li><li><a href="#insights">Insights / Blog</a></li><li><a href="#contact">Contact</a></li></ul></div>
  <div><h2>Quick links</h2><ul>{quick}<li><button class="linkbtn" type="button" data-cookie="manage">Cookie Settings</button></li></ul></div>
</div>
<div class="sra"><div>
  <p class="lead-line">{FIRMS} is authorised and regulated by the Solicitors Regulation Authority (SRA No: {SRANO}).</p>
  <p class="small">{FIRMS} is a trading name of [legal entity name], registered in England and Wales, company number [00000000]. Registered office: {ADDRESS}. VAT number [GB 000 0000 00]. You can inspect the list of directors or members at the registered office.</p></div>
  <a class="sra-badge" href="https://www.sra.org.uk/consumers/register/" target="_blank" rel="noopener">{ico("shield-check")}<b>SRA Clickable Digital Badge</b><span>Placeholder for your official badge code</span></a>
</div>
<div class="foot-end"><span>© <span data-year>2026</span> {FIRMS}. All rights reserved.</span><span>General information, not legal advice. Demo site: names, fees, reviews and badges are placeholders.</span></div>
</div></footer>'''


def overlays():
    prefs = [("Strictly necessary", "Run the site and remember your choice.", "c-necessary", "checked disabled"),
             ("Analytics", "Show us which pages people read.", "c-analytics", ""),
             ("Marketing", "Measure our advertising.", "c-marketing", "")]
    pr = "".join(f'<div class="pref"><label for="{i}"><b>{t}</b><span>{d}</span></label><span class="switch"><input type="checkbox" id="{i}" {x}><i></i></span></div>' for t, d, i, x in prefs)
    swatch = "".join(f'<button type="button" data-theme="{k}" aria-pressed="false"><i style="background:{c}"></i>{n}</button>'
                     for k, c, n in (("gold", "#B39156", "Navy &amp; Gold"), ("bronze", "#B07D56", "Navy &amp; Bronze"), ("champagne", "#CDB98C", "Navy &amp; Champagne")))

    def pf(name, label, ph, mode="text"):
        return f'<div class="field"><label for="p-{name}">{label}</label><input class="control" id="p-{name}" name="{name}" type="{mode}" maxlength="90" placeholder="{ph}"></div>'
    return f'''
<div class="cookies" id="cookies" role="region" aria-label="Cookie consent" hidden><div class="wrap">
  <p><b>Your privacy choices</b>We use necessary cookies to run this site. We add analytics and marketing cookies if you agree. <a href="#cookie-policy">Cookie Policy</a></p>
  <div class="actions"><button class="btn btn-navy" type="button" data-cookie="accept">Accept All</button><button class="btn btn-navy" type="button" data-cookie="reject">Reject Non-Essential</button><button class="btn btn-line" type="button" data-cookie="manage">Manage Cookies</button></div>
</div></div>
<dialog id="prefs" aria-labelledby="prefs-h"><div class="dlg-head"><h2 id="prefs-h">Manage cookies</h2><button class="x" type="button" data-close aria-label="Close">{ico("x")}</button></div>
  <div class="dlg-body">{pr}<div class="actions"><button class="btn btn-gold btn-sm" type="button" data-cookie="save">Save Choices</button><button class="btn btn-navy btn-sm" type="button" data-cookie="accept">Accept All</button><button class="btn btn-navy btn-sm" type="button" data-cookie="reject">Reject Non-Essential</button></div></div></dialog>
<dialog id="booking" class="booking" aria-labelledby="bk-h"><div class="bk">
  <div class="bk-side"><div data-b="firm">[Your Firm Name]</div><h2 id="bk-h">15-minute call</h2><ul>
    <li>{ico("clock")}15 minutes</li><li>{ico("phone")}We ring you</li><li>{ico("pound-sterling")}No charge</li><li>{ico("globe")}UK time</li></ul></div>
  <div class="bk-main"><button class="x" type="button" data-close aria-label="Close booking">{ico("x")}</button>
    <div data-step="1"><h3>Choose a date and time</h3><div class="bk-pick"><div>
      <div class="cal-nav"><button type="button" data-prev aria-label="Previous month">{ico("chevron-left")}</button><span data-o="month" aria-live="polite"></span><button type="button" data-next aria-label="Next month">{ico("chevron-right")}</button></div>
      <div class="cal"></div></div><div><p class="slots-label" aria-live="polite"></p><div class="slots"></div></div></div></div>
    <div data-step="2" hidden><h3>Your details</h3><p class="chosen" data-o="when"></p>
      <form>{field("bk", "name", "Full name", "text", "name")}<div class="row2">{field("bk", "email", "Email", "email", "email")}{field("bk", "phone", "Phone", "tel", "tel")}</div>
      {field("bk", "area", "Practice area (optional)", "area", required=False)}{HONEYPOT}
      <div class="formerr" role="alert" hidden></div>
      <div class="actions"><button class="btn btn-gold" type="submit">Request This Time</button><button class="btn btn-line" type="button" data-back>Change time</button></div>
      <p class="privacy">{ico("lock")}<span>Your information is strictly confidential and protected under UK GDPR.</span></p></form></div>
    <div data-step="3" class="done" hidden><h3 data-o="title"></h3><p data-o="confirm"></p><p data-o="msg"></p>
      <p class="demo-flag" data-o="flag" hidden>Demo mode: we booked nothing and sent nothing. A connected site emails this request to your team.</p>
      <div class="actions"><button class="btn btn-line" type="button" data-ics>{ico("calendar-plus")}Add to Calendar</button><button class="btn btn-navy" type="button" data-close>Done</button></div></div>
  </div></div></dialog>
<div class="mobilebar">{tel(ico("phone") + "Call", "btn btn-line")}{book_btn()}</div>
<aside class="panel" id="panel" aria-label="Personalise this demo" hidden><div class="dlg-head"><h2>Preview with your branding</h2><button class="x" id="panelClose" type="button" aria-label="Close">{ico("x")}</button></div>
  <div class="dlg-body"><p class="fine">Type your details and the site updates, including the brass nameplate. These details stay in your browser.</p>
  <form id="brandForm">{pf("firm", "Firm name", "e.g. Your Name &amp; Co")}{pf("type", "Under the name", "Solicitors")}{pf("phone", "Phone", "020 7946 0123", "tel")}{pf("email", "Email", "enquiries@yourfirm.example")}{pf("address", "Office address", "123 Fleet Street, London, EC4A 2AB")}{pf("sra", "SRA number", "000000")}
  <div class="field"><span class="legend">Colour theme</span><div class="swatches">{swatch}</div></div>
  <div class="field"><label for="logoFile">Logo (optional)</label><input class="control" id="logoFile" type="file" accept="image/*"></div>
  <div class="field"><label for="photoFile">Hero photo (replaces the 3D door)</label><input class="control" id="photoFile" type="file" accept="image/*"></div>
  <div class="actions"><button class="btn btn-gold btn-sm" type="submit">View Website</button><button class="btn btn-line btn-sm" type="button" id="shareBtn">Copy Share Link</button><button class="btn btn-line btn-sm" type="button" id="resetBtn">Reset</button></div></form></div></aside>
<div class="toast" id="toast" role="status" hidden></div>'''


# ------------------------------------------------------------------ output
FAVICON = ("data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='2' fill='%230B1E3A'/%3E"
           "%3Cpath d='M5 23a11 11 0 0 1 22 0M12 23a4 4 0 0 1 8 0M5 23h22M16 19v-7M13 20l-5-5M19 20l5-5' fill='none' stroke='%23D8BE88' stroke-width='1.8'/%3E%3C/svg%3E")
DESCRIPTION = "Demo website for a UK law firm with practice areas, sample fees, a Stamp Duty calculator and callback requests."


def body_html():
    pages = [home(), about(), *[area_page(a) for a in AREAS], fees(), reviews_page(), insights(),
             *[article(a) for a in ARTICLES], contact(), *[legal(k, t, b) for k, (t, b) in LEGAL.items()]]
    return f'''<script>document.documentElement.classList.add('js')</script>
{sprite()}
{header()}
<main id="main" tabindex="-1">
{"".join(pages)}
</main>
{footer()}
{overlays()}
<noscript><style>.door-btn,.scales-hint,.brand-open,.tryname,.calc,.mobilebar [data-book]{{display:none}}</style></noscript>'''


def document(head, body, scripts):
    return f'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>[Your Firm Name] | UK Solicitors (Demo)</title>
<meta name="description" content="{DESCRIPTION}">
<meta property="og:title" content="UK Solicitors Website Demo">
<meta property="og:description" content="{DESCRIPTION}">
<meta property="og:type" content="website">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#0B1E3A">
<link rel="icon" href="{FAVICON}">
{head}
</head>
<body>
{body}
{scripts}
</body>
</html>
'''


def site_js(images, scales_url):
    data = {"render": meta, "areas": [a["slug"] for a in AREAS], "fees": FEES, "img": images, "scales": scales_url}
    return ("window.SITE=" + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";\n"
            + (SRC / "sdlt.js").read_text() + (SRC / "app.js").read_text())


def build():
    css, scales, body = (SRC / "styles.css").read_text(), scales_bundle(), body_html()

    # 1. deployable site with hashed, cacheable assets
    assets = PUBLIC / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    assets.mkdir(parents=True)

    def put(name, ext, data):
        data = data.encode() if isinstance(data, str) else data
        fname = f"{name}.{hashlib.sha1(data).hexdigest()[:10]}.{ext}"
        (assets / fname).write_bytes(data)
        return fname

    fonts = {key: put(key, "woff2", path.read_bytes()) for _, _, key, path in FONTS}
    images = {k: "assets/" + put(k, "webp", v) for k, v in IMAGES.items()}
    css_name = put("site", "css", font_css(fonts) + css)
    scales_name = put("scales", "js", scales)
    js_name = put("app", "js", site_js(images, "assets/" + scales_name))
    linked = re.sub(r'<img([^>]*?) data-img="(\w+)"', lambda m: f'<img{m[1]} src="{images[m[2]]}"', body)
    linked = re.sub(r'<image data-img="(\w+)"', lambda m: f'<image href="{images[m[1]]}"', linked)
    head = (f'<link rel="preload" href="assets/{fonts["franklin"]}" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="preload" href="assets/{fonts["caslon-display"]}" as="font" type="font/woff2" crossorigin>\n'
            f'<link rel="stylesheet" href="assets/{css_name}">')
    (PUBLIC / "index.html").write_text(document(head, linked, f'<script src="assets/{js_name}"></script>'), encoding="utf-8")

    # 2. one-file preview
    def uri(mime, data):
        return f"data:{mime};base64,{base64.b64encode(data).decode()}"

    inline_fonts = {key: uri("font/woff2", path.read_bytes()) for _, _, key, path in FONTS}
    inline_images = {k: uri("image/webp", v) for k, v in IMAGES.items()}
    loader = ("for(const e of document.querySelectorAll('[data-img]'))"
              "e.setAttribute(e.tagName==='IMG'?'src':'href',SITE.img[e.dataset.img]);\n"
              # hosted preview viewers cannot save calendar files, so the one-file version hides that button there
              "if(window.claude)document.querySelector('[data-ics]').hidden=true;\n")
    js = site_js(inline_images, None).replace(";\n", ";\n" + loader, 1)
    safe = lambda s: s.replace("</script", "<\\/script")
    DIST.mkdir(exist_ok=True)
    (DIST / "preview.html").write_text(document(
        f"<style>{font_css(inline_fonts)}{css}</style>", body,
        f'<script type="text/plain" id="scales-src">{safe(scales)}</script>\n<script>{safe(js)}</script>'), encoding="utf-8")

    for f in sorted([PUBLIC / "index.html", *assets.iterdir(), DIST / "preview.html"]):
        print(f"{f.stat().st_size / 1024:7.0f} KB  {f.relative_to(ROOT)}")


build()
