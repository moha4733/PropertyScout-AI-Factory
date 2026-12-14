const assert = require('node:assert/strict');
const { test } = require('node:test');
const { formatPhone } = require('./formatPhone');

test('formats eight digits in pairs', () => {
  assert.equal(formatPhone('12345678'), '12 34 56 78');
  assert.equal(formatPhone('00451234'), '00 45 12 34');
});

test('accepts spaces, dashes and dots between digits', () => {
  for (const phone of ['12 34 56 78', '12-34-56-78', '12.34.56.78', '12 34-56.78']) {
    assert.equal(formatPhone(phone), '12 34 56 78');
  }
});

test('removes either leading Danish country code', () => {
  assert.equal(formatPhone('+45 12 34 56 78'), '12 34 56 78');
  assert.equal(formatPhone('0045-12-34-56-78'), '12 34 56 78');
});

test('returns an empty string for invalid strings', () => {
  for (const phone of ['', '1234567', '123456789', '+45 1234567', '+46 12345678', '12a345678']) {
    assert.equal(formatPhone(phone), '');
  }
});

test('returns an empty string for non-string inputs without coercion', () => {
  const object = {
    toString() {
      assert.fail('formatPhone must not coerce objects');
    },
  };

  for (const phone of [null, undefined, 12345678, {}, object, NaN]) {
    assert.equal(formatPhone(phone), '');
  }
});
