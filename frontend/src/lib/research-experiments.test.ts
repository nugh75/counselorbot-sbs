import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { changeSummary, pairVerdict, topDefects } from './research-experiments.ts';
import type { Change, ChangePair } from './research-experiments';

const side = (difetti: Record<string, number>) => ({ turni: 10, bloccanti: 0.1, difetti, secondi: 5 });
const pair = (over: Partial<ChangePair>): ChangePair => ({
    etichetta: 'm', prima: 'a', dopo: 'b', chat: 10, pochi_dati: false, strumenti: ['QSA'],
    valori_prima: side({ 'ID visibili': 0.2, troncata: 0.05 }), valori_dopo: side({ 'disagio ignorato': 0.01 }),
    confronto: { listen: { vinti: 0.5, n: 30 }, clarity: { vinti: 0.5, n: 30 }, autonomy: { vinti: 0.5, n: 30 } },
    criteri: [], superata: true, ...over,
});

test('few data wins over the verdict, a missing measure is unknown', () => {
    assert.equal(pairVerdict(pair({})), 'passed');
    assert.equal(pairVerdict(pair({ superata: false })), 'failed');
    assert.equal(pairVerdict(pair({ pochi_dati: true })), 'few');
    assert.equal(pairVerdict(pair({ superata: null })), 'unknown');
});

test('the summary counts passed pairs among the measured ones', () => {
    const change = { coppie: [pair({}), pair({ superata: false }), pair({ pochi_dati: true })] } as unknown as Change;
    assert.deepEqual(changeSummary(change), { passed: 1, measured: 2, total: 3 });
});

test('defects are ordered by total share before and after', () => {
    assert.deepEqual(topDefects([pair({})], 2), ['ID visibili', 'troncata']);
});
