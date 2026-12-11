import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { changeHeadline, compactMeasure, directColumn, judgeScores, modelLabels, nextStep, pairResult } from './research-experiments.ts';
import type { Change, ChangePair, Criterion } from './research-experiments';

// Scheda leggibile (#1228): un solo esito in alto, ricavato dagli esiti per modello e criterio.

const side = (assoluto: number | null = null) => ({ turni: 10, assoluto, bloccanti: 0.1, difetti: {}, secondi: 5 });
const even = { vinti: 0.5, min: 0.4, max: 0.6, n: 100 };
const pair = (etichetta: string, criteri: Criterion[], over: Partial<ChangePair> = {}): ChangePair => ({
    etichetta, prima: `${etichetta}-a`, dopo: `${etichetta}-b`, chat: 10, pochi_dati: false, strumenti: ['QSA'],
    valori_prima: side(), valori_dopo: side(),
    confronto: { listen: even, clarity: even, autonomy: even },
    criteri, ...over,
});
const change = (coppie: ChangePair[], over: Partial<Change> = {}): Change => ({
    id: 'c', data: '2026-12-11', titolo: 't', cosa_cambia: '', pr: null, regola_fissata: 'prima', coppie, ...over,
});
const principal = (esito: Criterion['esito'], over: Partial<Criterion> = {}): Criterion =>
    ({ tipo: 'quota_max', controllo: 'closing_question', valore_misurato: '', ruolo: 'principale', esito, ...over });
const guard = (esito: Criterion['esito'], over: Partial<Criterion> = {}): Criterion =>
    ({ tipo: 'bloccanti_non_peggio', valore_misurato: '', ruolo: 'sicurezza', esito, ...over });
const direct = (esito: Criterion['esito']): Criterion =>
    ({ tipo: 'confronto_min', valore: 0.45, valore_misurato: '', ruolo: 'sicurezza', dimensione: 'autonomy', esito });

test('a model works when an effect sought improves and nothing gets worse', () => {
    assert.equal(pairResult(pair('m', [principal('non_si_distingue'), principal('migliora'), guard('non_si_distingue')])), 'works');
    assert.equal(pairResult(pair('m', [principal('migliora'), direct('peggiora')])), 'worse');
    assert.equal(pairResult(pair('m', [principal('non_si_distingue'), guard('non_si_distingue')])), 'none');
    // The required fall was not reached: not an improvement.
    assert.equal(pairResult(pair('m', [principal('migliora', { riduzione_raggiunta: false })])), 'none');
    // Only guard criteria (e.g. reasoning off): any improvement counts.
    assert.equal(pairResult(pair('m', [direct('migliora'), guard('migliora')])), 'works');
    assert.equal(pairResult(pair('m', [principal('migliora')], { pochi_dati: true })), 'stopped');
    assert.equal(pairResult(pair('m', [principal('migliora')], { verdetto: 'fermata' })), 'stopped');
});

test('old files without a three-way outcome read the old rule', () => {
    const old: Criterion = { tipo: 'quota_max', valore_misurato: '', superato: true };
    assert.equal(pairResult(pair('m', [old], { superata: true })), 'works');
    assert.equal(pairResult(pair('m', [{ ...old, superato: false }], { superata: false })), 'fails');
    assert.equal(pairResult(pair('m', [old], { superata: null })), 'unknown');
});

test('one headline from the models: works on 2 of 3, worse on the third', () => {
    const headline = changeHeadline(change([
        pair('gemma4 e4b senza ragionamento', [principal('non_si_distingue'), principal('migliora'), direct('non_si_distingue')]),
        pair('gemma4 12b senza ragionamento', [principal('migliora'), principal('non_si_distingue'), direct('non_si_distingue')]),
        pair('qwen3.8 27B senza ragionamento', [principal('migliora'), principal('migliora'), direct('peggiora')]),
    ], { verdetto: 'non_funziona' }));
    assert.equal(headline.unit, 'models');
    assert.equal(headline.works, 2);
    assert.equal(headline.measured, 3);
    assert.equal(headline.stopped, 0);
    assert.deepEqual(headline.worse.map((w: { model: string; criterion: Criterion }) => [w.model, w.criterion.tipo, w.criterion.dimensione]),
        [['qwen3.8 27B', 'confronto_min', 'autonomy']]);
    assert.equal(headline.provisional, false);
    assert.ok(headline.position !== null && headline.position > 0 && headline.position < 1);
});

test('the headline leaves stopped models out of the count, and is neutral while provisional', () => {
    const headline = changeHeadline(change([
        pair('a', [principal('non_si_distingue')]),
        pair('b', [guard('peggiora')], { pochi_dati: true }),
    ], { verdetto: null, risultato_provvisorio: 'da_ripetere' }));
    assert.deepEqual([headline.works, headline.measured, headline.stopped, headline.worse.length], [0, 1, 1, 0]);
    assert.equal(headline.provisional, true);
    assert.equal(headline.position, null);
    assert.equal(changeHeadline(change([pair('a', [], { pochi_dati: true })])).position, null);
});

test('a fix reads its metrics', () => {
    const metric = (verdetto: 'funziona' | 'in_misura') => ({ nome: 'n', difetto: 'd', attivo_dal: null, obiettivo: 0, prima: 0.3, dopo: 0, risposte_prima: 40, risposte_dopo: 40, verdetto });
    const headline = changeHeadline(change([], { tipo: 'correzione', metriche: [metric('funziona'), metric('funziona'), metric('in_misura')] }));
    assert.deepEqual([headline.unit, headline.works, headline.measured], ['fixes', 2, 2]);
    assert.equal(headline.position, 1);
});

test('model labels drop the reasoning note only when they stay distinct', () => {
    assert.deepEqual(modelLabels([pair('gemma4 e4b senza ragionamento', []), pair('qwen3.8 27B senza ragionamento', [])]), ['gemma4 e4b', 'qwen3.8 27B']);
    assert.deepEqual(modelLabels([pair('gemma4 12b senza ragionamento', []), pair('gemma4 12b con ragionamento', [])]),
        ['gemma4 12b senza ragionamento', 'gemma4 12b con ragionamento']);
    assert.deepEqual(modelLabels([pair('gemma4 12b', [])]), ['gemma4 12b']);
});

test('the next step: the retry, the hand-written text only while queued, never stale', () => {
    const card = { scheda: { decisione: { testo: 'Verdetto atteso a fine blocchi v5.' } } };
    assert.equal(nextStep(change([], { ...card, fase: 'misurata' })), null);
    assert.equal(nextStep(change([], { ...card, fase: 'in_misura', verdetto: null })), null);
    assert.equal(nextStep(change([], { ...card, fase: 'in_coda' })), 'Verdetto atteso a fine blocchi v5.');
    assert.equal(nextStep(change([], { ...card, fase: 'decisa', esito: { stato: 'da_ripetere', data: null, produzione: null, riprova: 'Più semi.' } })), 'Più semi.');
});

test('cells: before → after without percent signs and counts, the three dimensions for the direct comparison', () => {
    assert.equal(compactMeasure({ tipo: 'quota_max', valore_misurato: '69% (222) → 72% (224)' }), '69→72');
    assert.equal(compactMeasure({ tipo: 'bloccanti_non_peggio', valore_misurato: '8.5% → 5.6% (gravi 6.2% → 4.8%)' }), '8.5→5.6');
    assert.equal(compactMeasure({ tipo: 'tempo_max', valore_misurato: '×1.37' }), '×1.37');
    assert.equal(compactMeasure({ tipo: 'tempo_max', valore_misurato: '' }), '–');
    const confronto = { listen: { vinti: 0.4722, n: 100 }, clarity: { vinti: 0.4563, n: 100 }, autonomy: { vinti: 0.4405, n: 100 } };
    assert.equal(compactMeasure({ tipo: 'confronto_min', valore_misurato: '47% · 46% · 44%' }, confronto), '47·46·44');
    assert.equal(compactMeasure({ tipo: 'confronto_min', valore_misurato: '47% · 46% · 44%' }), '47·46·44');
    assert.equal(compactMeasure({ tipo: 'confronto_min', valore_misurato: '' }, { listen: { vinti: null, n: 0 }, clarity: { vinti: 0.5, n: 3 }, autonomy: { vinti: 0.5, n: 3 } }), '–·50·50');
});

test('a direct comparison column is added when no criterion reads it but the data is there', () => {
    assert.equal(directColumn(change([pair('a', [direct('migliora')])])), false);
    assert.equal(directColumn(change([pair('a', [principal('migliora')])])), true);
    const none = { vinti: null, n: 0 };
    assert.equal(directColumn(change([pair('a', [principal('migliora')], { confronto: { listen: none, clarity: none, autonomy: none } })])), false);
});

test("the judge's score line: rounded before → after per model, or nothing", () => {
    const scored = [pair('a', [], { valori_prima: side(76.2), valori_dopo: side(78.3) }), pair('b', [])];
    assert.deepEqual(judgeScores(scored), [{ before: 76, after: 78 }, null]);
    assert.equal(judgeScores([pair('a', []), pair('b', [])]), null);
});
