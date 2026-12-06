import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { placeLabels } from './research-chart-labels.ts';

const bounds = { x: 0, y: 0, width: 600, height: 400 };
const overlap = (a: { x: number; y: number; width: number; height: number }, b: typeof a) =>
    a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;

test('a lone point keeps its label beside it, without a leader line', () => {
    const [label] = placeLabels([{ id: 'a', x: 100, y: 100, width: 80, height: 14 }], bounds);
    assert.equal(label.leader, false);
    assert.ok(label.x > 100);
});

test('crowded points get labels that never overlap, the moved ones with a leader line', () => {
    const labels = Array.from({ length: 6 }, (_, i) => ({ id: `p${i}`, x: 300 + i * 4, y: 200 + (i % 2) * 3, width: 120, height: 14 }));
    const placed = placeLabels(labels, bounds);
    for (let i = 0; i < placed.length; i += 1) {
        for (let j = i + 1; j < placed.length; j += 1) assert.equal(overlap(placed[i], placed[j]), false, `${placed[i].id} / ${placed[j].id}`);
    }
    assert.ok(placed.some((label) => label.leader));
    for (const label of placed) {
        assert.ok(label.x >= 0 && label.y >= 0 && label.x + label.width <= 600 && label.y + label.height <= 400);
    }
});

test('a point at the right edge puts its label on the left', () => {
    const [label] = placeLabels([{ id: 'a', x: 590, y: 100, width: 80, height: 14 }], bounds);
    assert.ok(label.x + label.width < 590);
});
