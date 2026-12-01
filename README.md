# UK Law Firm Website (Demo)

A demo website for a UK solicitors' firm, built to show to prospective clients.
Static pages, one serverless function for enquiries, and no third-party requests from the browser.

## Features

- Home, About, six practice area pages, Fee Transparency, Reviews, Insights, Contact and legal pages
- A 3D front door that opens into a law library, with the firm name engraved on the brass plate
- 3D brass scales you can drag (three.js, loaded when the visitor scrolls near them)
- Legal fee estimator and a Stamp Duty calculator for England and Northern Ireland
- Callback forms and a 15-minute call request with a calendar file
- Cookie consent bar with Accept, Reject and Manage options
- Name box on the homepage: a prospect types a firm name and sees it on the logo, door plate and footer
- "Add your name" panel: firm name, contact details, SRA number, colour theme, logo and photo

## Deploy on Vercel

Import the repository and deploy. `vercel.json` serves the `public/` folder and `api/enquiry.js`
runs as a function, so no build runs on Vercel. The file sets the framework, build and output
options, so you can leave those in the dashboard as they are.

`public/` is committed. After you edit anything in `src/`, run `npm run build` and commit the
new `public/` folder too.

## Receive enquiries

Without these settings the site runs in demo mode: forms check the input, then tell the visitor
that nothing was sent. Add **one** option under Vercel **Settings > Environment Variables**,
then redeploy.

| Option | Variables |
| --- | --- |
| Webhook (Zapier, Make, Apps Script, CRM) | `ENQUIRY_WEBHOOK_URL` |
| Email through [Resend](https://resend.com) | `RESEND_API_KEY`, `ENQUIRY_TO`, `ENQUIRY_FROM` |

- `ENQUIRY_TO` accepts several addresses separated by commas.
- `ENQUIRY_FROM` must use a domain you verified in Resend.
- The webhook receives JSON: `type` (`enquiry` or `booking`), `name`, `email`, `phone`, `area`,
  `page`, then `message` and `updates`, or `date` and `time`.
- A booking is a **request**. Nothing checks a diary, so the firm confirms each time by email.
- The function drops hidden-field spam and rejects other origins. It has no rate limit. Add a
  [Vercel Firewall](https://vercel.com/docs/vercel-firewall) rule for `/api/enquiry` before you
  publish a real firm's site.

## Personalised links

Add details to the address of the hosted site:

```
https://yourdomain.com/?firm=Smith%20%26%20Co&phone=0161%20496%200000&theme=bronze
```

- `firm`: firm name
- `type`: line under the name, e.g. Solicitors
- `phone`, `email`, `address`: contact details
- `sra`: SRA number
- `theme`: `gold`, `bronze` or `champagne`

Logo and photo uploads are previews and clear when the page reloads.

## Before a real firm goes live

- [ ] Replace the review templates with genuine client reviews you can verify
- [ ] Replace sample fees and staff details, and check them against the SRA Transparency Rules
- [ ] Show only the accreditations and ratings the firm holds
- [ ] Add the legal entity name, company number and VAT number to the footer
- [ ] Add the firm's official SRA clickable badge code
- [ ] Ask the firm's compliance lead to complete the legal page templates
- [ ] Connect enquiry delivery, add a rate limit and send a test from the live domain
- [ ] Confirm the Stamp Duty rates and add new bank holidays in `src/app.js` each year
- [ ] Remove the demo notice bar, name box, branding panel and demo wording, with the matching code
- [ ] Remove the `noindex` meta tag in `src/build.py`
- [ ] Give each page its own address if search ranking matters (pages now use `#` routes)

## Edit and rebuild

Requires Node.js 20 or later and Python 3.

```
npm ci
pip install -r src/requirements.txt
npm run build       # writes public/ and dist/preview.html
npm test            # Stamp Duty and enquiry function tests
npm run lint:copy   # checks the website wording
```

| Path | Contents |
| --- | --- |
| `src/content.py` | Practice areas, fees, articles and legal text |
| `src/build.py` | Page templates, review cards, badges and the build |
| `src/styles.css` | Design and responsive rules |
| `src/app.js` | Interactions |
| `src/sdlt.js` | Stamp Duty rates and calculation |
| `src/scales3d.js` | 3D scales |
| `api/enquiry.js` | Enquiry and booking function |
| `render/` | Blender (`bpy`) scene scripts and rendered images |
| `public/` | Built website. The next build overwrites it |
| `dist/preview.html` | The whole site as one file you can open offline (not committed) |

### Re-render the 3D images (optional)

The scenes render with Cycles on the CPU. Install `bpy==5.3.0`, then:

```
python3 render/door.py 1200 140 render/hero.png
python3 render/door.py 1800 140 render/open.png open
```

`p1.png` and `p2.png` are touch-up patches applied over the hero image. Delete them after a
full re-render of the hero.

## Third-party components

- Libre Caslon Display, Libre Caslon Text and Libre Franklin fonts (SIL Open Font License)
- Lucide icons (ISC License)
- three.js (MIT License)
