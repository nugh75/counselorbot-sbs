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

test('resume rows map every server kind to an existing illustration', async () => {
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { resumeIllustration } = await import('./orientation-name.ts');
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { toolIllustration } = await import('./tool-illustrations.ts');
    const fallback = toolIllustration('unknown-tool');
    for (const kind of ['idea', 'tavolo', 'assignment', 'class_path', 'administration', 'meeting', 'timeline', 'goal_review', 'forum']) {
        assert.notEqual(toolIllustration(resumeIllustration({ kind, title: 'x' })), fallback, kind);
    }
    // A paused chat shows its own tool.
    assert.equal(resumeIllustration({ kind: 'chat', title: 'ZTPI' }), 'ZTPI');
});

test('only real deadlines are highlighted', async () => {
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { isResumeDeadline } = await import('./orientation-name.ts');
    assert.equal(isResumeDeadline({ kind: 'assignment', due: '2026-12-12' }), true);
    assert.equal(isResumeDeadline({ kind: 'assignment', due: null }), false);
    // For a paused chat the date is the last change, not a deadline.
    assert.equal(isResumeDeadline({ kind: 'chat', due: '2026-12-02' }), false);
});

test('start tools: starting tool first, tried ones out, at most four', async () => {
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { startTools } = await import('./orientation-name.ts');
    const catalog = ['ZTPI', 'QSA', 'QSAr', 'QPCS', 'IDEA', 'SAVICKAS'];
    assert.deepEqual(startTools(catalog, []), ['QSA', 'ZTPI', 'QSAr', 'QPCS']);
    // Without QSA the first enabled questionnaire of the starting group leads.
    assert.deepEqual(startTools(['IDEA', 'ZTPI', 'QSAr'], []), ['QSAr', 'IDEA', 'ZTPI']);
    // «Riprendi il filo»: only tools not tried yet.
    assert.deepEqual(startTools(catalog, ['QSA', 'ZTPI']), ['QSAr', 'QPCS', 'IDEA', 'SAVICKAS']);
    assert.deepEqual(startTools(['QSA'], ['QSA']), []);
    // RIASEC belongs to the starting group, and a compiled one drops out.
    assert.deepEqual(startTools(['IDEA', 'RIASEC'], []), ['RIASEC', 'IDEA']);
    assert.deepEqual(startTools(['IDEA', 'RIASEC'], ['RIASEC']), ['IDEA']);
});
