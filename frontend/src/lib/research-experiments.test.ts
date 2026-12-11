import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { baseline, changeHref, changeState, changeSummary, compactMeasure, criterionArrow, dataFreshness, knownCheck, endEstimate, linkedChangeId, phaseGroups, todaySummary, intervalWords, pairOutcome, pairState, pairVerdict, progressShare, topDefects } from './research-experiments.ts';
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

test('the outcome calls a change only when the intervals say so', () => {
    const before = { turni: 40, bloccanti: 0.32, bloccanti_min: 0.2, bloccanti_max: 0.46, difetti: { 'disagio ignorato': 0.03 }, secondi: 38 };
    const after = { turni: 40, bloccanti: 0.07, bloccanti_min: 0.02, bloccanti_max: 0.18, difetti: {}, secondi: 10 };
    const out = pairOutcome(pair({
        valori_prima: before, valori_dopo: after,
        confronto: { listen: { vinti: 0.81, min: 0.6, max: 0.92, n: 21 }, clarity: { vinti: 0.76, min: 0.55, max: 0.89, n: 21 }, autonomy: { vinti: 0.62, min: 0.41, max: 0.79, n: 21 } },
        criteri: [{ tipo: 'difetto_ridotto', difetto: 'disagio ignorato', superato: true, valore_misurato: '' }],
    }));
    assert.equal(out.blocked.trend, 'down');
    assert.equal(out.quality, 'better');
    assert.equal(Math.round((out.speed ?? 0) * 100), 26);
    assert.deepEqual(out.defect, { name: 'disagio ignorato', before: 0.03, after: 0 });
    const even = pairOutcome(pair({ confronto: { listen: { vinti: 0.49, min: 0.41, max: 0.57, n: 141 }, clarity: { vinti: 0.56, min: 0.51, max: 0.6, n: 141 }, autonomy: { vinti: 0.4, min: 0.3, max: 0.48, n: 141 } } }));
    assert.equal(even.blocked.trend, 'same');
    assert.equal(even.quality, 'mixed');
});

const progress = (fatti: number, in_coda: number, motivo = '') => ({ fatti, in_coda, fermati: motivo ? 20 : 0, motivo });
const minimal = (over: Partial<ChangePair>): ChangePair => ({
    etichetta: 'x', prima: 'a', dopo: 'b', chat: 10, pochi_dati: false, strumenti: [],
    valori_prima: { turni: 0, bloccanti: null, difetti: {}, secondi: null },
    valori_dopo: { turni: 0, bloccanti: null, difetti: {}, secondi: null },
    confronto: { listen: { vinti: null, n: 0 }, clarity: { vinti: null, n: 0 }, autonomy: { vinti: null, n: 0 } },
    criteri: [], superata: null, ...over,
});

test('pair state: verdict with enough data, stopped when the queue brings no more', () => {
    assert.equal(pairState(minimal({ superata: true })), 'funziona');
    assert.equal(pairState(minimal({ superata: false })), 'non_funziona');
    assert.equal(pairState(minimal({ superata: true, pochi_dati: true, avanzamento: { prima: progress(4, 2), dopo: progress(2, 3) } })), 'in_misura');
    assert.equal(pairState(minimal({ pochi_dati: true, avanzamento: { prima: progress(30, 0), dopo: progress(4, 0, 'scartata') } })), 'fermata');
    assert.equal(pairState(minimal({ superata: true, verdetto: 'in_misura' })), 'in_misura');
});

test('change state: one failing pair fails it, stopped pairs make a working one partial', () => {
    const change = (coppie: ChangePair[]) => ({ coppie } as unknown as Change);
    assert.equal(changeState(change([minimal({ superata: false }), minimal({ superata: true })])), 'non_funziona');
    assert.equal(changeState(change([minimal({ superata: true }), minimal({ pochi_dati: true, avanzamento: { prima: progress(1, 0, 'x'), dopo: progress(1, 0) } })])), 'parziale');
    assert.equal(changeState(change([minimal({ superata: true }), minimal({ superata: true })])), 'funziona');
    assert.equal(changeState(change([minimal({ pochi_dati: true, avanzamento: { prima: progress(1, 0, 'x'), dopo: progress(1, 0) } })])), 'fermata');
    assert.equal(changeState(change([minimal({ superata: true }), minimal({ pochi_dati: true })])), 'in_misura');
    const fix = { tipo: 'correzione', coppie: [], metriche: [{ verdetto: 'funziona' }, { verdetto: 'in_misura' }] } as unknown as Change;
    assert.equal(changeState(fix), 'in_misura');
});

test('progress share and baseline', () => {
    assert.equal(progressShare(progress(13, 11)), 13 / 24);
    assert.equal(progressShare(progress(0, 0)), null);
    const list = [{ id: 'a', esito: { stato: 'promossa' } }, { id: 'b', esito: { stato: 'archiviata' } }, { id: 'c' }] as unknown as Change[];
    const base = baseline(list);
    assert.deepEqual([base.promoted.map((c) => c.id), base.archived.map((c) => c.id), base.trial.map((c) => c.id)], [['a'], ['b'], ['c']]);
});

test('a verdict held back while blocks are queued reads as provisional, never as a failure', async () => {
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { changePhase, isProvisional } = await import('./research-experiments.ts');
    const running = { coppie: [minimal({ superata: false })], verdetto: null, risultato_provvisorio: 'non_funziona', blocchi_fatti: 20, blocchi_totali: 48, fase: 'in_misura' } as unknown as Change;
    assert.equal(isProvisional(running), true);
    assert.equal(changeState(running), 'non_funziona');
    assert.equal(changePhase(running), 'in_misura');
    const old = { coppie: [minimal({ superata: true })], verdetto: 'funziona' } as unknown as Change;
    assert.equal(isProvisional(old), false);
    assert.equal(changePhase(old), 'misurata');
    assert.equal(changePhase({ ...old, esito: { stato: 'da_ripetere', data: null, produzione: null } }), 'decisa');
    assert.equal(changePhase({ ...old, esito: { stato: 'promossa', data: null, produzione: 'PR #1' } }), 'in_produzione');
    assert.equal(changePhase({ ...old, verdetto: undefined, coppie: [minimal({})] } as unknown as Change), 'in_misura');
});

test('changes to repeat stay out of the baseline, with the ones on trial', () => {
    const c = (id: string, stato?: 'promossa' | 'archiviata' | 'da_ripetere') => ({ id, coppie: [], esito: stato ? { stato, data: null, produzione: null } : undefined }) as unknown as Change;
    const out = baseline([c('a', 'promossa'), c('b', 'archiviata'), c('c', 'da_ripetere'), c('d')]);
    assert.deepEqual([out.promoted, out.archived, out.trial].map((l) => l.map((x) => x.id)), [['a'], ['b'], ['c', 'd']]);
});

test('the end estimate is shown as written by the script, or not at all', () => {
    const now = new Date('2026-12-11T12:58:00+01:00');
    const end = { da: '2026-12-11T13:30+01:00', a: '2026-12-11T14:30+01:00' };
    const shown = endEstimate(end, '2026-12-11T12:56:10+01:00', '2026-12-11T13:10+01:00', 'it', now);
    const hm = (iso: string) => new Date(iso).toLocaleTimeString('it', { hour: '2-digit', minute: '2-digit' });
    assert.deepEqual(shown, { from: hm(end.da), to: hm(end.a), data: hm('2026-12-11T12:56:10+01:00'), next: hm('2026-12-11T13:10+01:00') });
    // Old files and too few measured blocks: nothing to show.
    assert.equal(endEstimate(undefined, '2026-12-11T12:56+01:00', null, 'it', now), null);
    assert.equal(endEstimate(null, null, null, 'it', now), null);
    assert.equal(endEstimate({ da: 'x', a: 'y' }, null, null, 'it', now), null);
    // Idle runner: no next update; an end on another day carries the day.
    const later = endEstimate({ da: '2026-12-12T09:00+01:00', a: '2026-12-12T10:00+01:00' }, null, null, 'it', now);
    assert.equal(later?.next, null);
    assert.notEqual(later?.from, hm('2026-12-12T09:00+01:00'));
});

test('method v2: the file verdict wins, da_ripetere is its own state, old files still read', () => {
    assert.equal(pairVerdict(pair({ superata: false, verdetto: 'funziona', verdetto_originale: 'non_funziona', ricalcolato: true })), 'passed');
    assert.equal(pairVerdict(pair({ superata: undefined, verdetto: 'da_ripetere' })), 'repeat');
    assert.equal(pairVerdict(pair({ superata: undefined, verdetto: 'in_misura' })), 'unknown');
    assert.equal(pairState(pair({ superata: undefined, verdetto: undefined })), 'in_misura');
    const change = (states: ChangePair[]) => ({ coppie: states }) as unknown as Change;
    assert.equal(changeState(change([pair({ verdetto: 'funziona' }), pair({ verdetto: 'da_ripetere' })])), 'da_ripetere');
    assert.equal(changeState(change([pair({ verdetto: 'da_ripetere' }), pair({ verdetto: 'non_funziona' })])), 'non_funziona');
});

test('the interval is said in points: falls, rises, same, wins', () => {
    const quota = { tipo: 'quota_max', controllo: 'closing_question', valore_misurato: '' } as const;
    assert.deepEqual(intervalWords({ ...quota, intervallo: { punto: -0.3, min: -0.41, max: -0.18 } }),
        { key: 'experiments.interval.down', values: { n: 30, from: 18, to: 41 } });
    assert.deepEqual(intervalWords({ ...quota, intervallo: { punto: 0.05, min: -0.03, max: 0.12 } }),
        { key: 'experiments.interval.up', values: { n: 5, from: -3, to: 12 } });
    assert.equal(intervalWords({ ...quota, intervallo: { punto: 0, min: -0.29, max: 0.29 } })?.key, 'experiments.interval.same');
    assert.deepEqual(intervalWords({ tipo: 'confronto_min', valore_misurato: '', dimensione: 'clarity', intervallo: { punto: 0.37, min: 0.29, max: 0.46, n: 128 } }),
        { key: 'experiments.interval.wins', values: { dim: 'clarity', n: 37, from: 29, to: 46 } });
    assert.equal(intervalWords({ ...quota, superato: false }), null);
});

const change = (over: Partial<Change>): Change => ({
    id: 'c', data: '2026-12-01', titolo: 't', cosa_cambia: '', pr: null, regola_fissata: 'prima', coppie: [], ...over,
});

test('today: measuring, to decide and latest decisions, newest first', () => {
    const changes = [
        change({ id: 'run', fase: 'in_misura', verdetto: null, risultato_provvisorio: 'non_funziona', blocchi_fatti: 75, blocchi_totali: 96 }),
        change({ id: 'wait', fase: 'misurata', verdetto: 'da_ripetere', ricalcolato: true, verdetto_originale: 'non_funziona' }),
        change({ id: 'old', fase: 'decisa', esito: { stato: 'archiviata', data: '2026-12-05', produzione: null } }),
        change({ id: 'live', fase: 'in_produzione', esito: { stato: 'promossa', data: '2026-12-06', produzione: 'PR #1' } }),
        change({ id: 'next', fase: 'in_coda' }),
    ];
    const today = todaySummary(changes);
    assert.deepEqual(today.measuring.map((c) => c.id), ['run']);
    assert.deepEqual(today.toDecide.map((c) => c.id), ['wait']);
    assert.deepEqual(today.decided.map((c) => c.id), ['live', 'old']);
    assert.equal(todaySummary(changes, 1).decided.length, 1);
});

test('today: an empty queue or an old file without phases still reads', () => {
    assert.deepEqual(todaySummary([]), { measuring: [], toDecide: [], decided: [] });
    const legacy = [
        change({ id: 'promoted', esito: { stato: 'promossa', data: '2026-11-01', produzione: 'PR #2' } }),
        change({ id: 'measured', verdetto: 'funziona' }),
    ];
    const today = todaySummary(legacy);
    assert.deepEqual(today.decided.map((c) => c.id), ['promoted']);
    assert.deepEqual(today.toDecide.map((c) => c.id), ['measured']);
});

test('the link to a change card opens that change, unknown ids are ignored', () => {
    const changes = [change({ id: '2026-12-09-niente rilancio' })];
    const href = changeHref('2026-12-09-niente rilancio');
    assert.equal(href, '/ricerca/modifiche?modifica=2026-12-09-niente%20rilancio');
    assert.equal(linkedChangeId(changes, href.split('?')[1]), '2026-12-09-niente rilancio');
    assert.equal(linkedChangeId(changes, '?modifica=missing'), null);
    assert.equal(linkedChangeId(changes, ''), null);
});

test('the changes page groups cards by phase in the agreed order and hides empty groups', () => {
    const changes = [
        change({ id: 'next', fase: 'in_coda' }),
        change({ id: 'live', fase: 'in_produzione', esito: { stato: 'promossa', data: '2026-12-06', produzione: 'PR #1' } }),
        change({ id: 'wait-a', fase: 'misurata', verdetto: 'da_ripetere' }),
        change({ id: 'run', fase: 'in_misura', verdetto: null, risultato_provvisorio: 'non_funziona' }),
        change({ id: 'wait-b', fase: 'misurata', verdetto: 'non_funziona' }),
    ];
    assert.deepEqual(phaseGroups(changes).map((g) => [g.phase, g.changes.map((c) => c.id)]), [
        ['in_misura', ['run']], ['misurata', ['wait-a', 'wait-b']], ['in_produzione', ['live']], ['in_coda', ['next']],
    ]);
    assert.deepEqual(phaseGroups([]), []);
    // Old files without `fase`: the phase is derived, as in the home page.
    const legacy = phaseGroups([change({ id: 'old', esito: { stato: 'archiviata', data: '2026-11-01', produzione: null } }), change({ id: 'done', verdetto: 'funziona' })]);
    assert.deepEqual(legacy.map((g) => [g.phase, g.changes.map((c) => c.id)]), [['misurata', ['done']], ['decisa', ['old']]]);
});

test('the freshness line shows the data time and the next update, or nothing', () => {
    const now = new Date('2026-12-11T09:20:00+01:00');
    const hm = (iso: string) => new Date(iso).toLocaleTimeString('it', { hour: '2-digit', minute: '2-digit' });
    assert.deepEqual(dataFreshness('2026-12-11T09:15:16+01:00', '2026-12-11T09:24+01:00', 'it', now),
        { data: hm('2026-12-11T09:15:16+01:00'), next: hm('2026-12-11T09:24+01:00') });
    assert.deepEqual(dataFreshness('2026-12-11T09:15:16+01:00', null, 'it', now), { data: hm('2026-12-11T09:15:16+01:00'), next: null });
    assert.equal(dataFreshness(undefined, undefined, 'it', now), null);
    assert.equal(dataFreshness('x', 'y', 'it', now), null);
});

test('the compact cell: before → after without counts, the win share for the direct comparison', () => {
    assert.equal(compactMeasure({ tipo: 'quota_max', valore_misurato: '77% (138) → 73% (140)' }), '77% → 73%');
    assert.equal(compactMeasure({ tipo: 'bloccanti_non_peggio', valore_misurato: '7.3% → 7.5% (gravi 6.9% → 6.3%)' }), '7.3% → 7.5%');
    assert.equal(compactMeasure({ tipo: 'confronto_min', valore_misurato: '40% · 39% · 43%', dimensione: 'clarity', intervallo: { punto: 0.3889, min: 0.29, max: 0.5 } }), '39%');
    // Old files: no interval, the measure as written.
    assert.equal(compactMeasure({ tipo: 'confronto_min', valore_misurato: '40% · 39% · 43%' }), '40% · 39% · 43%');
    assert.equal(compactMeasure({ tipo: 'tempo_max', valore_misurato: '' }), '–');
});

test('the arrow follows the three-way outcome and the good side of each criterion', () => {
    const quota = { tipo: 'quota_max', valore_misurato: '' } as const;
    assert.equal(criterionArrow({ ...quota, esito: 'migliora' }), 'down');
    assert.equal(criterionArrow({ ...quota, esito: 'peggiora' }), 'up');
    assert.equal(criterionArrow({ ...quota, esito: 'non_si_distingue' }), 'same');
    assert.equal(criterionArrow({ ...quota, esito: 'migliora', riduzione_raggiunta: false }), 'same');
    assert.equal(criterionArrow({ tipo: 'confronto_min', valore_misurato: '', esito: 'migliora' }), 'up');
    assert.equal(criterionArrow({ tipo: 'confronto_min', valore_misurato: '', esito: 'peggiora' }), 'down');
    // Old files without outcome: no arrow.
    assert.equal(criterionArrow({ ...quota, superato: true }), null);
    assert.equal(criterionArrow({ ...quota, esito: null }), null);
});

test('known simulator checks get a plain name, unknown ones fall back to the technical name', () => {
    assert.equal(knownCheck('closing_question'), 'closing_question');
    assert.equal(knownCheck('missing_stage_content'), 'missing_stage_content');
    assert.equal(knownCheck('new_check'), null);
    assert.equal(knownCheck(undefined), null);
});
