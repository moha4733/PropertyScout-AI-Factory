const assert = require('node:assert/strict');
const test = require('node:test');
const { validateOptionalPhone } = require('./phoneField');

test('accepts an empty or whitespace-only optional phone number', () => {
  for (const text of ['', ' \t\n ']) {
    assert.deepEqual(validateOptionalPhone(text), { ok: true, value: '', error: '' });
  }
});

test('formats Danish phone numbers with or without a country prefix', () => {
  for (const text of ['+45 12 34 56 78', '0045 12345678', '12 34 56 78', ' 12-34.56 78 ']) {
    assert.deepEqual(validateOptionalPhone(text), { ok: true, value: '12 34 56 78', error: '' });
  }
});

test('rejects invalid text and non-string values', () => {
  for (const text of [null, undefined, 12345678, '1234567', '123456789', '12ab5678', '+46 12345678', {}]) {
    assert.deepEqual(validateOptionalPhone(text), {
      ok: false,
      value: '',
      error: 'Telefonnummeret er ikke gyldigt. Brug 8 cifre, evt. med +45.',
    });
  }
});
