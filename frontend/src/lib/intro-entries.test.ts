import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { INTRO_ENTRIES } from './intro-entries.ts';

test('the introduction entries open distinct student-area destinations (#1096)', () => {
    const hrefs = Object.fromEntries(INTRO_ENTRIES.map((entry) => [entry.key, entry.href]));
    assert.equal(hrefs.compass, null);
    assert.equal(hrefs.profiles, '/profilo/taccuino');
    assert.equal(hrefs.paths, '/profilo#tools-guided');
    assert.equal(hrefs.workspace, '/profilo#profile-instrument-catalog');
});

test('the introduction no longer links to the dead tools-assessment anchor', () => {
    assert.equal(INTRO_ENTRIES.some((entry) => entry.href?.includes('#tools-assessment')), false);
});
