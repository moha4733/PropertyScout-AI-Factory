const assert = require('node:assert/strict');
const { test } = require('node:test');
const { formatPrice, formatPriceRange } = require('./formatPrice');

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

test('formats a Danish price range with a spaced en dash', () => {
  assert.equal(formatPriceRange(2000000, 2495000), '2.000.000 kr. – 2.495.000 kr.');
});

test('returns a single price when both endpoints format to the same text', () => {
  assert.equal(formatPriceRange(1500, 1500), '1.500 kr.');
  assert.equal(formatPriceRange(1499.6, 1500.4), '1.500 kr.');
});

test('orders reversed endpoints numerically', () => {
  assert.equal(formatPriceRange(10000, 2000), '2.000 kr. – 10.000 kr.');
});

test('rejects invalid values in either endpoint without coercion', () => {
  const nonCoercible = {
    valueOf() {
      throw new Error('Price values must not be coerced');
    },
  };

  for (const price of [null, undefined, NaN, Infinity, -Infinity, '1500', false, {}, Symbol(), nonCoercible]) {
    assert.equal(formatPriceRange(price, 1500), '');
    assert.equal(formatPriceRange(1500, price), '');
  }
});
