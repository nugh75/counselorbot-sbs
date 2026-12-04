import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { orientationLabelKey, orientationTitleKey, resumeCardRows, resumeDueLabel } from './orientation-name.ts';

test('the name switches once, from First steps to Pick up the thread', () => {
    assert.equal(orientationTitleKey(false), 'orientation.title.first');
    assert.equal(orientationTitleKey(true), 'orientation.title.resume');
    assert.equal(orientationLabelKey(false), 'nav.orientation.first');
    assert.equal(orientationLabelKey(true), 'nav.orientation.resume');
    // Teacher, admin and guide views always show both names.
    assert.equal(orientationTitleKey(false, true), 'orientation.title.both');
    assert.equal(orientationLabelKey(true, true), 'nav.orientation.both');
});

test('browser-only interrupted chat becomes a card without duplicates', () => {
    const server = [{ id: 'chat:1', kind: 'chat', title: 'QSA', status: 'in_progress', due: null, href: '/?frozen=1' }];
    assert.deepEqual(resumeCardRows(server, null, null), server);
    const withLocal = resumeCardRows(server, { instrument: 'IDEA' }, 'Idea');
    assert.equal(withLocal.length, 2);
    assert.equal(withLocal[1].id, 'local');
    assert.equal(withLocal[1].href, '/?resume=1');
    assert.equal(withLocal[1].title, 'Idea');
    assert.equal(resumeCardRows([{ ...server[0], id: 'local' }], { instrument: 'IDEA' }, 'Idea').length, 1);
});

test('deadlines render as a readable date and missing ones stay empty', () => {
    assert.equal(resumeDueLabel(null, 'it'), null);
    assert.match(resumeDueLabel('2026-05-01', 'it') ?? '', /2026/);
    assert.match(resumeDueLabel('2026-05-01T09:00:00Z', 'en') ?? '', /2026/);
});
