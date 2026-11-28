import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { addFuturoNote, fetchFuturoNotice, futuroChunkUrl, futuroNoticeUrl, futuroNotesUrl, generateFuturoChunk, noticeNeedsGeneration, parseFuturoNotice } from './futuro-notice.ts';

const chunk = 'a'.repeat(64);
const payload = {
    username: 'marta', instrument: 'FUTURO', status: 'stale',
    sections: {
        motivation: [{ text: 'Le piace imparare facendo', evidence: [
            { id: 's1', kind: 'conversation', title: '', author: 'marta', date: '2026-09-20T10:00:00+00:00', instrument: 'FUTURO', quote: 'imparo facendo' },
            { id: 's2', kind: 'conversation', title: '', author: 'marta', date: null, instrument: 'FUTURO', quote: '' },
        ] }],
        future_attitude: [], self_perception: [], values_themes: [], scenario_first_step: [],
    },
    section_titles: { motivation: 'Cosa lo motiva', unknown: 'Scartato' },
    conversation_prompts: ['Chiedile del laboratorio', '   ', 4],
    notes: [
        { id: 1, author_username: 'marta', author_role: 'student', text: 'Prima nota', created_at: '2026-09-21T09:00:00+00:00' },
        { id: 2, author_username: 'prof', author_role: 'teacher', text: 'Osservazione', created_at: null },
        { id: 3, author_username: 'x', author_role: 'other', text: 'Scartata', created_at: null },
    ],
    pending_chunks: [chunk], total_chunks: 2, source_count: 3,
    generated_at: '2026-09-21T09:00:00+00:00', fingerprint: 'f1',
};

test('notice parsing keeps verified items, prompts and append-only notes', () => {
    const notice = parseFuturoNotice(payload);
    assert.equal(notice.status, 'stale');
    assert.equal(notice.sections.motivation.length, 1);
    assert.equal(notice.sections.motivation[0].evidence.length, 1);
    assert.deepEqual(notice.conversation_prompts, ['Chiedile del laboratorio']);
    assert.deepEqual(notice.notes.map(note => note.id), [1, 2]);
    assert.equal(notice.notes[1].author_role, 'teacher');
    assert.deepEqual(notice.section_titles, { motivation: 'Cosa lo motiva' });
    assert.equal(noticeNeedsGeneration(notice), true);
    assert.equal(noticeNeedsGeneration({ ...notice, status: 'ready', pending_chunks: [] }), false);
    assert.equal(noticeNeedsGeneration({ ...notice, status: 'empty', pending_chunks: [] }), false);
    assert.throws(() => parseFuturoNotice({ ...payload, status: 'other' }));
    assert.throws(() => parseFuturoNotice(null));
});

test('notice URLs carry the language and the current chunk', () => {
    assert.equal(futuroNoticeUrl('/api/user/futuro-notice', 'it'), '/api/user/futuro-notice?lang=it');
    assert.equal(futuroChunkUrl('/api/user/futuro-notice', chunk, 'en'), `/api/user/futuro-notice?chunk=${chunk}&lang=en`);
    assert.equal(futuroNotesUrl('/api/user/futuro-notice'), '/api/user/futuro-notice/notes');
});

test('the GET loads and validates the notice without calling the model', async (t) => {
    const fetch = t.mock.method(globalThis, 'fetch', async (url: unknown, init?: RequestInit) => {
        assert.equal(url, '/api/user/futuro-notice?lang=it');
        assert.equal(init?.method, undefined);
        return Response.json(payload);
    });
    const notice = await fetchFuturoNotice('/api/user/futuro-notice', 'it', globalThis.fetch);
    assert.equal(notice.username, 'marta');
    assert.equal(fetch.mock.callCount(), 1);
});

test('generating a chunk posts to the current chunk and returns the updated notice', async (t) => {
    t.mock.method(globalThis, 'fetch', async (url: unknown, init?: RequestInit) => {
        assert.equal(url, `/api/user/futuro-notice?chunk=${chunk}&lang=de`);
        assert.equal(init?.method, 'POST');
        return Response.json({ ...payload, status: 'ready', pending_chunks: [] });
    });
    const notice = await generateFuturoChunk('/api/user/futuro-notice', chunk, 'de', globalThis.fetch);
    assert.equal(notice.status, 'ready');
    assert.deepEqual(notice.pending_chunks, []);
});

test('adding a note posts its text and parses the saved note', async (t) => {
    t.mock.method(globalThis, 'fetch', async (url: unknown, init?: RequestInit) => {
        assert.equal(url, '/api/admin/groups/7/students/marta/futuro-notice/notes');
        assert.equal(init?.method, 'POST');
        assert.equal(new Headers(init?.headers).get('Content-Type'), 'application/json');
        assert.deepEqual(JSON.parse(String(init?.body)), { text: 'Nota del docente' });
        return Response.json({ id: 9, author_username: 'prof', author_role: 'teacher', text: 'Nota del docente', created_at: null }, { status: 201 });
    });
    const note = await addFuturoNote('/api/admin/groups/7/students/marta/futuro-notice', 'Nota del docente', globalThis.fetch);
    assert.equal(note.id, 9);
    assert.equal(note.author_role, 'teacher');
});

test('failed reads, generations and note writes are errors', async (t) => {
    t.mock.method(globalThis, 'fetch', async () => Response.json({ detail: 'error' }, { status: 500 }));
    await assert.rejects(fetchFuturoNotice('/api/user/futuro-notice', 'it', globalThis.fetch));
    await assert.rejects(generateFuturoChunk('/api/user/futuro-notice', chunk, 'it', globalThis.fetch));
    await assert.rejects(addFuturoNote('/api/user/futuro-notice', 'testo', globalThis.fetch));
});
