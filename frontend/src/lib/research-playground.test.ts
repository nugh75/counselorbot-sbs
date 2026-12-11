import assert from 'node:assert/strict';
import test from 'node:test';
import {
    applyPlaygroundHeader,
    choiceFromExperiment,
    playgroundActive,
    playgroundHeaderValue,
    playgroundSummary,
    PLAYGROUND_HEADER,
    readPlaygroundChoice,
    savePlaygroundChoice,
    setPlaygroundActive,
    showPlaygroundBar,
    type PlaygroundCatalog,
// @ts-expect-error -- Node runs TypeScript files directly.
} from './research-playground.ts';

function memoryStorage() {
    const data = new Map<string, string>();
    return {
        getItem: (key: string) => data.get(key) ?? null,
        setItem: (key: string, value: string) => { data.set(key, value); },
        removeItem: (key: string) => { data.delete(key); },
    };
}

const GEMMA_OFF = { provider: 'ollama', model: 'gemma4:e4b', reasoning: 'off' as const };
const LABELS = { counselorFallback: '—', modelCounselor: 'counselor model', reasoning: { on: 'reasoning on', off: 'reasoning off' } };

test('header only with the playground flag and a saved choice', () => {
    const storage = memoryStorage();
    savePlaygroundChoice({ model: GEMMA_OFF, directives: ['hold_no_question'], counselorName: 'Luz' }, storage);
    assert.equal(playgroundHeaderValue(storage), null);
    assert.equal(applyPlaygroundHeader(new Headers(), storage).has(PLAYGROUND_HEADER), false);

    setPlaygroundActive(true, storage);
    const value = playgroundHeaderValue(storage);
    assert.deepEqual(JSON.parse(value ?? ''), { model: GEMMA_OFF, directives: ['hold_no_question'] });
    assert.equal(applyPlaygroundHeader(new Headers(), storage).get(PLAYGROUND_HEADER), value);
});

test('header without a chosen model keeps the counselor model and sends only the directives', () => {
    const storage = memoryStorage();
    setPlaygroundActive(true, storage);
    assert.equal(playgroundHeaderValue(storage), null);
    savePlaygroundChoice({ model: null, directives: [] }, storage);
    assert.deepEqual(JSON.parse(playgroundHeaderValue(storage) ?? ''), { directives: [] });
});

test('switching the flag off drops the saved choice too', () => {
    const storage = memoryStorage();
    setPlaygroundActive(true, storage);
    savePlaygroundChoice({ model: GEMMA_OFF, directives: [] }, storage);
    setPlaygroundActive(false, storage);
    assert.equal(playgroundActive(storage), false);
    assert.equal(readPlaygroundChoice(storage), null);
    assert.equal(playgroundHeaderValue(storage), null);
});

test('a broken saved choice reads as none or is cleaned', () => {
    const storage = memoryStorage();
    storage.setItem('cb-research-playground-config', '{not json');
    assert.equal(readPlaygroundChoice(storage), null);
    storage.setItem('cb-research-playground-config', JSON.stringify({ model: { model: 'x' }, directives: ['a', 3] }));
    assert.deepEqual(readPlaygroundChoice(storage), { model: null, directives: ['a'] });
});

const HOLD: PlaygroundCatalog['experiments'][number] = {
    id: 'sintesi-senza-domanda', title: 'Sintesi', key: 'hold_no_question', verdict: null, outcome: 'da_ripetere',
    models: [GEMMA_OFF],
};

test('experiment shortcut: before = key off, after = key on, model prefilled', () => {
    const start = { model: null, directives: ['distress_first', 'hold_no_question'] };
    const before = choiceFromExperiment(HOLD, 'before', start);
    assert.deepEqual(before.directives, ['distress_first']);
    assert.deepEqual(before.model, GEMMA_OFF);
    assert.deepEqual(before.experiment, { id: HOLD.id, side: 'before' });
    const after = choiceFromExperiment(HOLD, 'after', before);
    assert.deepEqual(after.directives, ['distress_first', 'hold_no_question']);
});

test('experiment without a key keeps the directives', () => {
    const rewritten = { ...HOLD, key: null, models: [] };
    const next = choiceFromExperiment(rewritten, 'after', { model: GEMMA_OFF, directives: ['stage_choice'] });
    assert.deepEqual(next.directives, ['stage_choice']);
    assert.deepEqual(next.model, GEMMA_OFF);
});

test('bar: only on the chat routes with the flag on', () => {
    const storage = memoryStorage();
    assert.equal(showPlaygroundBar('/', storage), false);
    setPlaygroundActive(true, storage);
    for (const path of ['/', '/counselor', '/inizia']) assert.equal(showPlaygroundBar(path, storage), true, path);
    for (const path of ['/ricerca/prova', '/studente', null]) assert.equal(showPlaygroundBar(path, storage), false, String(path));
});

test('bar summary: counselor, model and switched-on instructions', () => {
    assert.deepEqual(playgroundSummary({ model: GEMMA_OFF, directives: ['stage_choice'], counselorName: 'Luz' }, LABELS), {
        counselor: 'Luz', model: 'gemma4:e4b · reasoning off', directives: ['stage_choice'],
    });
    assert.deepEqual(playgroundSummary(null, LABELS), { counselor: '—', model: 'counselor model', directives: [] });
    const api = { provider: 'openrouter', model: 'google/gemini-3.8-flash', reasoning: 'on' as const };
    assert.equal(playgroundSummary({ model: api, directives: [] }, LABELS).model, 'google/gemini-3.8-flash (openrouter) · reasoning on');
});
