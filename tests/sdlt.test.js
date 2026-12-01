'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const sdlt = require('../src/sdlt.js');

const cases = [
  /* price, buyer, non-resident, tax */
  [0, 'mover', false, 0],
  [125000, 'mover', false, 0],
  [250000, 'mover', false, 2500],
  [295000, 'mover', false, 4750], /* GOV.UK worked example */
  [925000, 'mover', false, 36250],
  [1500000, 'mover', false, 93750],
  [2000000, 'mover', false, 153750],
  [300000, 'first', false, 0],
  [500000, 'first', false, 10000], /* GOV.UK worked example */
  [500001, 'first', false, 15000], /* relief stops above 500,000 */
  [295000, 'additional', false, 19500],
  [39999, 'additional', false, 0], /* surcharge starts at 40,000 */
  [40000, 'additional', false, 2000],
  [200000, 'mover', true, 5500]
];

for (const [price, buyer, nonResident, tax] of cases) {
  test(`${buyer} at ${price}${nonResident ? ', non-UK resident' : ''} pays ${tax}`, () => {
    assert.equal(sdlt(price, buyer, nonResident).total, tax);
  });
}

test('band rows add up to the total', () => {
  const r = sdlt(1750000, 'additional', true);
  assert.equal(Math.floor(r.rows.reduce((sum, b) => sum + b.tax, 0)), r.total);
  assert.equal(r.rows[0].from, 0);
  assert.equal(r.rows.at(-1).to, 1750000);
});

test('flags first-time buyer relief', () => {
  assert.equal(sdlt(400000, 'first').relief, true);
  assert.equal(sdlt(600000, 'first').reliefLost, true);
});

test('ignores nonsense input', () => {
  for (const v of [-5, NaN, 'abc', undefined]) assert.equal(sdlt(v, 'mover').total, 0);
});
