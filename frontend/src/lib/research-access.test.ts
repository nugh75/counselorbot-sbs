import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { playgroundActive, researchOnlyTarget, RESEARCH_HOME, RESEARCH_PLAYGROUND, setPlaygroundActive } from './research-access.ts';

function memoryStorage() {
    const data = new Map<string, string>();
    return {
        getItem: (key: string) => data.get(key) ?? null,
        setItem: (key: string, value: string) => { data.set(key, value); },
        removeItem: (key: string) => { data.delete(key); },
    };
}

test('research-only instance: every page outside /ricerca goes to the research home', () => {
    for (const path of ['/', '/counselor', '/inizia', '/profilo', '/docente', '/filo', '/strumenti/QSA']) {
        assert.equal(researchOnlyTarget(path, false), RESEARCH_HOME, path);
    }
    assert.equal(researchOnlyTarget('/ricerca', false), null);
    assert.equal(researchOnlyTarget('/ricerca/prova', false), null);
});

test('from «Prova chat» the chat routes stay open and the other exits return to it', () => {
    for (const path of ['/', '/counselor', '/inizia']) assert.equal(researchOnlyTarget(path, true), null, path);
    for (const path of ['/profilo', '/docente', '/filo', '/somministrazione/RIASEC', '/counselor/altro']) {
        assert.equal(researchOnlyTarget(path, true), RESEARCH_PLAYGROUND, path);
    }
    assert.equal(researchOnlyTarget('/ricerca/chat', true), null);
});

test('the playground flag lives in the given storage and fails closed', () => {
    const storage = memoryStorage();
    assert.equal(playgroundActive(storage), false);
    setPlaygroundActive(true, storage);
    assert.equal(playgroundActive(storage), true);
    setPlaygroundActive(false, storage);
    assert.equal(playgroundActive(storage), false);
    const broken = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); }, removeItem: () => {} };
    assert.doesNotThrow(() => setPlaygroundActive(true, broken));
    assert.equal(playgroundActive(broken), false);
    assert.equal(playgroundActive(null), false);
});
