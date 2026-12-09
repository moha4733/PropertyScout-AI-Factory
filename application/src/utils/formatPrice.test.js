const assert = require('node:assert/strict');
const { test } = require('node:test');
const { formatPrice } = require('./formatPrice');

test('formats whole kroner with Danish grouping and signs', () => {
  assert.equal(formatPrice(2495000), '2.495.000 kr.');
  assert.equal(formatPrice(0), '0 kr.');
  assert.equal(formatPrice(-1500), '-1.500 kr.');
});

test('rounds decimal prices to whole kroner', () => {
  assert.equal(formatPrice(1999.6), '2.000 kr.');
  assert.equal(formatPrice(-1999.5), '-2.000 kr.');
  assert.equal(formatPrice(-0.4), '0 kr.');
});

test('returns an empty string for invalid prices without coercion', () => {
  for (const price of [null, undefined, NaN, Infinity, -Infinity, '1500', false, {}, Symbol()]) {
    assert.equal(formatPrice(price), '');
  }
});
