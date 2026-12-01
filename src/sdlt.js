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
