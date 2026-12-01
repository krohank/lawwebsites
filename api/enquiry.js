/* Vercel serverless function: receives callback requests and booking requests.

   Set ONE delivery method in the Vercel project (Settings > Environment Variables):
     A) ENQUIRY_WEBHOOK_URL            any endpoint that accepts a JSON POST (Zapier, Make, Apps Script, CRM)
     B) RESEND_API_KEY, ENQUIRY_TO, ENQUIRY_FROM     email through resend.com (verify the sender domain first)
   With neither set, the website tells the visitor that it is in demo mode and sends nothing.

   This file never logs the visitor's details. */
'use strict';

const MAX_BODY = 8000;
const EMAIL_RE = /^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]{2,}$/;

const line = (v, max) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, ' ').trim().slice(0, max + 1) : '');
const block = (v, max) => (typeof v === 'string' ? v.replace(/[\u0000-\u0008\u000b-\u001f\u007f]+/g, ' ').trim().slice(0, max + 1) : '');

function validate(b) {
  const type = b.type === 'booking' ? 'booking' : b.type === 'enquiry' ? 'enquiry' : '';
  const d = {
    type, name: line(b.name, 120), email: line(b.email, 200), phone: line(b.phone, 30),
    area: line(b.area, 80), page: line(b.page, 60)
  };
  const bad = [];
  if (!type) bad.push('type');
  if (d.name.length < 2 || d.name.length > 120) bad.push('name');
  if (!EMAIL_RE.test(d.email) || d.email.length > 200) bad.push('email');
  const digits = d.phone.replace(/\D/g, '').length;
  if (digits < 10 || digits > 15 || d.phone.length > 30 || !/^[+\d\s()-]+$/.test(d.phone)) bad.push('phone');
  if (d.area.length > 80) bad.push('area');
  if (type === 'enquiry') {
    d.message = block(b.message, 1500);
    d.updates = b.updates === true;
    if (!d.area) bad.push('area');
    if (d.message.length < 10 || d.message.length > 1500) bad.push('message');
  }
  if (type === 'booking') {
    d.date = line(b.date, 10); d.time = line(b.time, 5);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d.date) || Number.isNaN(Date.parse(d.date))) bad.push('date');
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(d.time)) bad.push('time');
  }
  return { data: d, bad };
}

function asText(d) {
  const rows = [
    ['Type', d.type === 'booking' ? 'Request for a 15-minute call' : 'Callback request'],
    ['Name', d.name], ['Email', d.email], ['Phone', d.phone], ['Practice area', d.area || 'Not given']
  ];
  if (d.type === 'booking') rows.push(['Requested time', `${d.date} at ${d.time} (UK time)`]);
  else rows.push(['Wants email updates', d.updates ? 'Yes' : 'No']);
  rows.push(['Sent from page', d.page || 'home']);
  return rows.map(([k, v]) => `${k}: ${v}`).join('\n') + (d.message ? `\n\nMessage:\n${d.message}` : '');
}

async function deliver(d, env, fetchFn) {
  const signal = AbortSignal.timeout(8000);
  if (env.ENQUIRY_WEBHOOK_URL) {
    const r = await fetchFn(env.ENQUIRY_WEBHOOK_URL, {
      method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...d, receivedAt: new Date().toISOString() })
    });
    return r.ok;
  }
  const r = await fetchFn('https://api.resend.com/emails', {
    method: 'POST', signal,
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      from: env.ENQUIRY_FROM,
      to: env.ENQUIRY_TO.split(',').map(s => s.trim()).filter(Boolean),
      reply_to: d.email,
      subject: `Website ${d.type === 'booking' ? 'call request' : 'enquiry'}: ${d.name}`,
      text: asText(d)
    })
  });
  return r.ok;
}

const configured = env => Boolean(env.ENQUIRY_WEBHOOK_URL || (env.RESEND_API_KEY && env.ENQUIRY_TO && env.ENQUIRY_FROM));

function sameOrigin(req) {
  const origin = req.headers.origin;
  if (!origin) return true;
  try { return new URL(origin).host === (req.headers['x-forwarded-host'] || req.headers.host); } catch (e) { return false; }
}

function createHandler({ env = process.env, fetchFn = (...a) => fetch(...a) } = {}) {
  return async function handler(req, res) {
    const reply = (status, body) => {
      res.statusCode = status;
      res.setHeader('Content-Type', 'application/json; charset=utf-8');
      res.setHeader('Cache-Control', 'no-store');
      res.end(JSON.stringify(body));
    };
    if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return reply(405, { ok: false, error: 'method' }); }
    if (!sameOrigin(req)) return reply(403, { ok: false, error: 'origin' });
    if (!String(req.headers['content-type'] || '').toLowerCase().startsWith('application/json')) return reply(415, { ok: false, error: 'type' });

    let body;
    try {
      body = req.body; /* Vercel parses JSON here and throws on malformed input */
      if (typeof body === 'string') body = JSON.parse(body);
    } catch (e) { return reply(400, { ok: false, error: 'json' }); }
    if (!body || typeof body !== 'object' || Array.isArray(body)) return reply(400, { ok: false, error: 'json' });
    if (JSON.stringify(body).length > MAX_BODY) return reply(413, { ok: false, error: 'size' });

    /* honeypot: people never see this field. Accept and drop, so bots learn nothing. */
    if (body.hp_field) return reply(200, { ok: true });

    const { data, bad } = validate(body);
    if (bad.length) return reply(400, { ok: false, error: 'invalid', fields: bad });
    if (!configured(env)) return reply(503, { ok: false, error: 'not_configured' });

    try {
      if (!(await deliver(data, env, fetchFn))) throw new Error('rejected');
    } catch (e) {
      console.error('enquiry delivery failed:', e && e.name); /* no personal data */
      return reply(502, { ok: false, error: 'delivery' });
    }
    return reply(200, { ok: true });
  };
}

module.exports = createHandler();
module.exports.createHandler = createHandler;
