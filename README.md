# UK Law Firm Website (Demo)

A demo website for a UK solicitors' firm, delivered as one self-contained `index.html`.
No framework, no external requests for fonts, images or scripts.

## Features

- Home, About, six practice area pages, Fee Transparency, Reviews, Insights, Contact and legal pages
- 3D front door hero that opens into a law library, with a live engraved nameplate
- Real-time 3D brass scales (three.js) and a fee estimator
- Callback form and 15-minute call booking popup (demo only)
- Cookie consent bar with Accept, Reject and Manage options
- "Add your branding" panel: firm name, contact details, SRA number, colour theme, logo and photo
- Responsive layout and reduced-motion support

## Preview

Open `index.html` in a browser.

## Publish

Upload `index.html` to any static host. With GitHub Pages: repository **Settings > Pages**,
choose **Deploy from a branch**, then `main` and `/ (root)`.
On a private repository this needs a paid GitHub plan.

## Personalised links

Add details to the address once the site is hosted:

```
https://yourdomain.com/?firm=Smith%20%26%20Co&phone=0161%20496%200000&theme=bronze
```

- `firm`: firm name
- `type`: line under the name, e.g. Solicitors
- `phone`, `email`, `address`: contact details
- `sra`: SRA number
- `theme`: `gold`, `bronze` or `champagne`

Logo and photo uploads are previews only and are cleared when the page reloads.

## Before a real firm goes live

- [ ] Replace the review templates with genuine, verifiable client reviews
- [ ] Replace sample fees and staff details, and check them against the SRA Transparency Rules
- [ ] Show only accreditations and ratings the firm actually holds
- [ ] Fill in the legal entity name, company number and VAT number in the footer
- [ ] Add the firm's official SRA clickable badge code
- [ ] Have the legal page templates reviewed by the firm's compliance lead
- [ ] Connect the forms and booking popup to a backend, CRM or calendar
- [ ] Remove the demo notice bar, branding panel and demo wording, with the matching code in `src/app.js`
- [ ] Remove the `noindex` meta tag

## Edit and rebuild

Requires Node.js and Python 3.

```
npm ci
pip install -r requirements.txt
npm run build
```

- `src/content.py`: practice areas, fees, articles and legal text
- `src/build.py`: page templates, review cards, badges and the build
- `src/styles.css`: design and responsive rules
- `src/app.js`: interactions
- `src/scales3d.js`: 3D scales
- `render/`: Blender (`bpy`) scene scripts and rendered images
- `assets/hero-door.jpg`: hero image exported by the build

Do not edit `index.html` by hand: the next build overwrites it.

### Re-render the 3D images (optional)

The scenes render with Cycles on the CPU. Install `bpy==5.3.0`, then:

```
python3 render/door.py 1200 140 render/hero.png
python3 render/door.py 1800 140 render/open.png open
```

The files `p1.png` and `p2.png` are touch-up patches applied over the hero image.
Delete them after a full re-render of the hero.

## Third-party components

- Libre Caslon Display, Libre Caslon Text and Libre Franklin fonts (SIL Open Font License)
- Lucide icons (ISC License)
- three.js (MIT License)
