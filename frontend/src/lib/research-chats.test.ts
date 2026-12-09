import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { chatRounds, filterChats, pairSteps, type ChatDetail, type ChatIndexItem } from './research-chats.ts';

const SAMPLE: ChatIndexItem[] = [
    {
        cartella: 'gemma4_12b-off-x-v2', giro: 'v2', variante: 'gemma4 · off', modello: 'gemma4_12b',
        ragionamento: 'off', lettura: 'no', prova: 'v2', file: 'qsa-local-confuso.json',
        strumento: 'QSA', studente: 'confuso', canale: 'local', profilo: 'default',
        turni_bot: 18, assoluto: 78.2, bloccanti: 0.05, gravita_peggiore: 'grave',
        difetti: ['disagio ignorato'], turni_rotti: [{ i: 6, step: 'cognitive', blockers: ['disagio ignorato'], severity: 'grave' }],
        secondi_mediana: 12.1, ttft_mediana: 1.4, finito: '2026-12-07T07:00',
    },
    {
        cartella: 'gemma4_12b-off', giro: 'v1', variante: 'gemma4 · off', modello: 'gemma4_12b',
        ragionamento: 'off', lettura: 'no', prova: null, file: 'qsa-local-confuso.json',
        strumento: 'QSA', studente: 'confuso', canale: 'local', profilo: 'default',
        turni_bot: 18, assoluto: 65.0, bloccanti: 0.1, gravita_peggiore: 'media',
        difetti: ['troncata'], turni_rotti: [{ i: 8, step: 'affective', blockers: ['troncata'], severity: 'media' }],
        secondi_mediana: 14.0, ttft_mediana: null, finito: '2026-12-06T20:00',
    },
    {
        cartella: 'gemma4_12b-off-x-disagio', giro: null, variante: 'gemma4 · twin', modello: 'gemma4_12b',
        ragionamento: 'off', lettura: 'no', prova: 'disagio', file: 'qpcs-local-brevissimo.json',
        strumento: 'QPCS', studente: 'brevissimo', canale: 'local', profilo: 'default',
        turni_bot: 12, assoluto: 88.0, bloccanti: 0.0, gravita_peggiore: null,
        difetti: [], turni_rotti: [],
        secondi_mediana: 9.0, ttft_mediana: null, finito: '2026-12-06T22:00',
    },
];

test('filterChats filters by round, twins, severity and specific defect cause', () => {
    assert.deepEqual(filterChats(SAMPLE, { giro: 'v2' }).map((c) => c.cartella), ['gemma4_12b-off-x-v2']);
    assert.deepEqual(filterChats(SAMPLE, { giro: 'twins' }).map((c) => c.cartella), ['gemma4_12b-off-x-disagio']);
    assert.deepEqual(filterChats(SAMPLE, { severity: 'any' }).length, 2);
    assert.deepEqual(filterChats(SAMPLE, { severity: 'grave' }).map((c) => c.cartella), ['gemma4_12b-off-x-v2']);
    assert.deepEqual(filterChats(SAMPLE, { defect: 'troncata' }).map((c) => c.cartella), ['gemma4_12b-off']);
});

test('pairSteps aligns turns by step preserving natural step order', () => {
    const left: ChatDetail = {
        folder: 'v2', file: 'a.json', instrument: 'QSA', persona: 'confuso', language: 'it',
        channel: 'local', reasoning: 'off', profile: 'default', scores: null, inverted_factors: [],
        turns: [
            { i: 0, role: 'assistant', step: 'intro', content: 'A intro' },
            { i: 1, role: 'user', step: 'intro', content: 'u1' },
            { i: 2, role: 'assistant', step: 'cognitive', content: 'A cog' },
        ],
    };
    const right: ChatDetail = {
        ...left, folder: 'v1',
        turns: [
            { i: 0, role: 'assistant', step: 'intro', content: 'B intro' },
            { i: 1, role: 'assistant', step: 'extra', content: 'B extra' },
        ],
    };
    const paired = pairSteps(left, right);
    assert.deepEqual(paired.map((g) => g.step), ['intro', 'cognitive', 'extra']);
    assert.equal(paired[0].left.length, 2);
    assert.equal(paired[0].right.length, 1);
    assert.equal(paired[1].right.length, 0);
    assert.equal(paired[2].left.length, 0);
});

test('chatRounds lists the rounds in the index, newest first, and leaves the twins out', () => {
    const rounds = chatRounds([
        { giro: 'v2' }, { giro: 'v1' }, { giro: 'v4' }, { giro: 'v3-ripresa' }, { giro: null }, { giro: 'v5' },
    ] as ChatIndexItem[]);
    assert.deepEqual(rounds, ['v5', 'v4', 'v3-ripresa', 'v2', 'v1']);
});
