'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { createHandler } = require('../api/enquiry.js');

const enquiry = {
  type: 'enquiry', name: 'Test Person', email: 'test@example.com', phone: '020 7946 0000',
  area: 'Employment Law', message: 'I need advice about a settlement offer.', updates: false, page: 'home', hp_field: ''
};
const booking = { ...enquiry, type: 'booking', area: '', message: undefined, date: '2027-01-05', time: '10:00' };
const webhook = { ENQUIRY_WEBHOOK_URL: 'https://hooks.example.test/in' };
const resend = { RESEND_API_KEY: 'test-key', ENQUIRY_TO: 'a@example.test, b@example.test', ENQUIRY_FROM: 'web@example.test' };

async function call(body, { env = {}, ok = true, method = 'POST', headers = {}, fail } = {}) {
  const sent = [];
  const handler = createHandler({
    env,
    fetchFn: async (url, options) => { if (fail) throw new Error(fail); sent.push({ url, options }); return { ok }; }
  });
  const res = { headers: {}, setHeader(k, v) { this.headers[k] = v; }, end(text) { this.body = JSON.parse(text); } };
  const req = { method, headers: { host: 'firm.example.test', 'content-type': 'application/json', ...headers }, body };
  await handler(req, res);
  return { status: res.statusCode, body: res.body, headers: res.headers, sent };
}

test('only accepts POST', async () => {
  const r = await call(enquiry, { method: 'GET' });
  assert.equal(r.status, 405);
  assert.equal(r.headers.Allow, 'POST');
});

test('rejects another origin and accepts its own', async () => {
  assert.equal((await call(enquiry, { env: webhook, headers: { origin: 'https://evil.example.test' } })).status, 403);
  assert.equal((await call(enquiry, { env: webhook, headers: { origin: 'https://firm.example.test' } })).status, 200);
});

test('requires JSON', async () => {
  assert.equal((await call('name=x', { headers: { 'content-type': 'application/x-www-form-urlencoded' } })).status, 415);
  assert.equal((await call('{broken')).status, 400);
  assert.equal((await call([1, 2])).status, 400);
});

test('limits the size', async () => {
  assert.equal((await call({ ...enquiry, extra: 'x'.repeat(9000) }, { env: webhook })).status, 413);
});

test('names every invalid field', async () => {
  const r = await call({ type: 'enquiry', name: 'x', email: 'no', phone: '12', area: '', message: 'short' }, { env: webhook });
  assert.equal(r.status, 400);
  assert.deepEqual(r.body.fields.sort(), ['area', 'email', 'message', 'name', 'phone']);
  assert.equal(r.sent.length, 0);
});

test('drops honeypot submissions without delivery', async () => {
  const r = await call({ ...enquiry, hp_field: 'bot' }, { env: webhook });
  assert.equal(r.status, 200);
  assert.equal(r.sent.length, 0);
});

test('reports demo mode when no delivery service is set', async () => {
  const r = await call(enquiry);
  assert.equal(r.status, 503);
  assert.equal(r.body.error, 'not_configured');
});

test('sends an enquiry to a webhook', async () => {
  const r = await call(enquiry, { env: webhook });
  assert.deepEqual([r.status, r.body.ok], [200, true]);
  assert.equal(r.sent[0].url, webhook.ENQUIRY_WEBHOOK_URL);
  assert.equal(JSON.parse(r.sent[0].options.body).message, enquiry.message);
});

test('sends a booking by email', async () => {
  const r = await call(booking, { env: resend });
  assert.equal(r.status, 200);
  const mail = JSON.parse(r.sent[0].options.body);
  assert.deepEqual(mail.to, ['a@example.test', 'b@example.test']);
  assert.equal(mail.reply_to, booking.email);
  assert.match(mail.text, /2027-01-05 at 10:00/);
});

test('keeps new lines out of the subject', async () => {
  const r = await call({ ...enquiry, name: 'Eve\r\nBcc: someone@example.test' }, { env: resend });
  assert.doesNotMatch(JSON.parse(r.sent[0].options.body).subject, /[\r\n]/);
});

test('checks booking date and time', async () => {
  const r = await call({ ...booking, date: 'tomorrow', time: '25:00' }, { env: webhook });
  assert.deepEqual(r.body.fields, ['date', 'time']);
});

test('reports a delivery failure', async () => {
  assert.equal((await call(enquiry, { env: webhook, ok: false })).status, 502);
  assert.equal((await call(enquiry, { env: webhook, fail: 'offline' })).status, 502);
});
