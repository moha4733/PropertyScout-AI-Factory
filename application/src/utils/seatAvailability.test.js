const assert = require('node:assert/strict');
const test = require('node:test');
const { getSeatAvailability } = require('./seatAvailability');

test('reports availability and uses the Danish singular for one free seat', () => {
  assert.deepEqual(getSeatAvailability(10, 7), {
    total: 10, taken: 7, free: 3, status: 'open', label: '3 af 10 ledige',
  });
  assert.deepEqual(getSeatAvailability(10, 8), {
    total: 10, taken: 8, free: 2, status: 'few', label: '2 af 10 ledige',
  });
  assert.deepEqual(getSeatAvailability(10, 9), {
    total: 10, taken: 9, free: 1, status: 'few', label: '1 af 10 ledig',
  });
});

test('reports full projects and clamps seat counts', () => {
  const full = { total: 10, taken: 10, free: 0, status: 'full', label: 'Fuldtegnet' };
  assert.deepEqual(getSeatAvailability(10, 10), full);
  assert.deepEqual(getSeatAvailability(10, 12), full);
  assert.deepEqual(getSeatAvailability(10, -2), {
    total: 10, taken: 0, free: 10, status: 'open', label: '10 af 10 ledige',
  });

  const empty = { total: 0, taken: 0, free: 0, status: 'full', label: 'Fuldtegnet' };
  assert.deepEqual(getSeatAvailability(0, 0), empty);
  assert.deepEqual(getSeatAvailability(-10, 2), empty);
});

test('reports unknown availability for invalid values in either field', () => {
  const unknown = { total: 0, taken: 0, free: 0, status: 'unknown', label: 'Ikke oplyst' };
  for (const invalid of [null, undefined, NaN, Infinity, -Infinity, '10', {}, 1.5]) {
    assert.deepEqual(getSeatAvailability(invalid, 2), unknown);
    assert.deepEqual(getSeatAvailability(10, invalid), unknown);
  }
});
