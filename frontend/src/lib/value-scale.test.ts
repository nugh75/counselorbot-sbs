import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { centredDomain, relativeDomain, scaleColor, scalePosition } from './value-scale.ts';

test('position goes from worst (0) to best (1)', () => {
    assert.equal(scalePosition(1, { min: 1, max: 3 }), 0);
    assert.equal(scalePosition(3, { min: 1, max: 3 }), 1);
    assert.equal(scalePosition(2, { min: 1, max: 3 }), 0.5);
});

test('lower is better flips the scale', () => {
    assert.equal(scalePosition(0.1, { min: 0.1, max: 0.6, lowerIsBetter: true }), 1);
});

test('values outside the domain are clamped, flat domains sit in the middle', () => {
    assert.equal(scalePosition(95, centredDomain(50, 30)), 1);
    assert.equal(scalePosition(5, centredDomain(50, 30)), 0);
    assert.equal(scalePosition(2, relativeDomain([2, 2, null])), 0.5);
});

test('colours use the shared tokens: red, yellow, green', () => {
    assert.match(scaleColor(0), /var\(--scale-mid\) 0%, var\(--scale-bad\)/);
    assert.match(scaleColor(0.5), /var\(--scale-mid\) 100%, var\(--scale-bad\)/);
    assert.match(scaleColor(1), /var\(--scale-good\) 100%, var\(--scale-mid\)/);
    assert.match(scaleColor(1), /var\(--surface\)/);
});
