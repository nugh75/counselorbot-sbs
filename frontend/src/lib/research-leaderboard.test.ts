import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { ALL_GIRI, EXPERIMENTS_GIRO, absoluteRows, bestAbsolute, countExperimentRows, defaultGiro, discardedInGiro, filterRows, giroProgress, giroRows, intervalsOverlap, isExperimentRow, parseFolder, settingMatrix, headline, instrumentNames, isReliable, modelsDistinct, percent, score, scoreInterval, sortRows, tiedLeaders, winShare, type LeaderboardRow } from './research-leaderboard.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { headerNavigation } from './header-navigation.ts';
import type { ResearchSection } from './research-access';

const row = (variante: string, vince: number | null, bloccanti: number, canale: LeaderboardRow['canale'] = 'local'): LeaderboardRow => ({
    variante, modello: variante, vince_media: vince, bloccanti, canale,
});

const ROWS = [row('gemma', 0.49, 0.08), row('qwen', 0.6, 0.26), row('deepseek', 0.55, 0.2, 'api'), row('nuovo', null, 0)];

test('reliable means at most 20% blocking replies', () => {
    assert.ok(isReliable(row('a', 0.5, 0.2)));
    assert.ok(!isReliable(row('a', 0.5, 0.2001)));
    assert.ok(isReliable({ variante: 'x', modello: 'x', canale: null, affidabile: 'sì' }));
});

test('headline names the first reliable and the strongest when different', () => {
    const { bestReliable, strongest } = headline(ROWS);
    assert.equal(bestReliable?.variante, 'deepseek');
    assert.equal(strongest?.variante, 'qwen');
    const local = headline(filterRows(ROWS, 'local'));
    assert.equal(local.bestReliable?.variante, 'gemma');
    const onlyReliable = headline([row('gemma', 0.49, 0.08)]);
    assert.equal(onlyReliable.bestReliable?.variante, 'gemma');
    assert.equal(onlyReliable.strongest, null);
    assert.deepEqual(headline([]), { bestReliable: null, strongest: null });
});

test('rows sort by wins and filter by channel', () => {
    assert.deepEqual(sortRows(ROWS).map((r: LeaderboardRow) => r.variante), ['qwen', 'deepseek', 'gemma', 'nuovo']);
    assert.deepEqual(filterRows(ROWS, 'api').map((r: LeaderboardRow) => r.variante), ['deepseek']);
    assert.equal(filterRows(ROWS, 'all').length, 4);
    assert.equal(percent(0.5952), '60%');
    assert.equal(percent(null), '–');
});

test('the research group lists every section the backend opens', () => {
    const identity = { email: '', username: 'd', name: 'D', groups: ['docenti'], is_admin: false, authenticated: true };
    const keys = (sections: ResearchSection[]) => headerNavigation({ identity, access: null, accessLoading: false, research: { sections } })
        .links.filter((link: { group: string }) => link.group === 'research').map((link: { key: string }) => link.key);
    assert.deepEqual(keys(['evaluations', 'leaderboard', 'docs']), ['research-leaderboard', 'research-evaluations', 'research-docs']);
    assert.deepEqual(keys(['leaderboard']), ['research-leaderboard']);
});

test('instruments follow the app order, unknown ones last', () => {
    const data = { available: true, rows: [], meta: [], instruments: { LIBERA: [], ZTPI: [], ALTRO: [], QSA: [] } };
    assert.deepEqual(instrumentNames(data), ['QSA', 'ZTPI', 'LIBERA', 'ALTRO']);
    assert.deepEqual(instrumentNames(null), []);
});

test('the win share prefers the count with broken replies as losses', () => {
    const base = { variante: 'x', modello: 'x', canale: null } as LeaderboardRow;
    assert.equal(winShare({ ...base, vince_media: 0.6, vince_netto: 0.5 }), 0.5);
    assert.equal(winShare({ ...base, vince_media: 0.6 }), 0.6);
    assert.equal(winShare(undefined), null);
});

test('strength orders the leaderboard when present, with its interval', () => {
    const base = { variante: 'x', modello: 'x', canale: null } as LeaderboardRow;
    const strong = { ...base, variante: 'a', vince_media: 0.4, forza: 0.7, forza_min: 0.6, forza_max: 0.8 };
    const weak = { ...base, variante: 'b', vince_media: 0.9, forza: 0.3 };
    assert.deepEqual(sortRows([weak, strong]).map((r: LeaderboardRow) => r.variante), ['a', 'b']);
    assert.equal(score(weak), 0.3);
    assert.deepEqual(scoreInterval(strong), [0.6, 0.8]);
    assert.equal(scoreInterval(weak), null);
    assert.equal(score({ ...base, vince_media: 0.5 }), 0.5);
});

test('absolute ranking sorts by the 0-100 score and drops rows without it', () => {
    const base = { variante: 'x', modello: 'x', canale: null } as LeaderboardRow;
    const rows = [{ ...base, variante: 'a', assoluto: 61.2, forza: 0.9 }, { ...base, variante: 'b', assoluto: 70.4, forza: 0.2 }, { ...base, variante: 'c' }];
    assert.deepEqual(absoluteRows(rows).map((r: LeaderboardRow) => r.variante), ['b', 'a']);
});

test('a folder name gives model, setting and round or experiment', () => {
    assert.deepEqual(parseFolder('gemma4_12b-off-x-v2'), { modello: 'gemma4_12b', setting: 'off', prova: 'v2' });
    assert.deepEqual(parseFolder('qwen3.8_latest-lettura'), { modello: 'qwen3.8_latest', setting: 'on-lettura', prova: null });
    assert.deepEqual(parseFolder('gemma4_12b-off-lettura'), { modello: 'gemma4_12b', setting: 'off-lettura', prova: null });
});

test('rounds: default is the first with rows or planned chats, rows are filtered by round', () => {
    const base = { modello: 'g', canale: 'local' } as LeaderboardRow;
    const rows = [{ ...base, variante: 'a', giro: 'v1' }, { ...base, variante: 'b', giro: 'v2' }, { ...base, variante: 'c', giro: null }];
    const giri = [{ id: 'v2', titolo: 'Giro v2', avanzamento: { 'g-x-v2': { fatti: 3, previsti: 18 }, 'g-off-x-v2': { fatti: 0, previsti: 18 } } }, { id: 'v1', titolo: 'Giro v1' }];
    assert.equal(defaultGiro({ available: true, rows: [], meta: [], giri }), 'v2');
    assert.equal(defaultGiro({ available: true, rows, meta: [] }), ALL_GIRI);
    assert.deepEqual(giroRows(rows, 'v2').map((r: LeaderboardRow) => r.variante), ['b']);
    assert.deepEqual(giroRows(rows, ALL_GIRI).map((r: LeaderboardRow) => r.variante), ['a', 'b']);
    assert.deepEqual(giroRows(rows, EXPERIMENTS_GIRO).map((r: LeaderboardRow) => r.variante), ['c']);
    assert.equal(countExperimentRows(rows), 1);
    assert.equal(isExperimentRow(rows[2]), true);
    const legacy = [{ ...base, variante: 'old1' }, { ...base, variante: 'old2' }];
    assert.equal(giroRows(legacy, ALL_GIRI).length, 2);
    assert.equal(countExperimentRows(legacy), 0);
    assert.deepEqual(giroProgress(giri[0]), { done: 3, planned: 36 });
});

test('setting matrix puts each variant in its model row, with empty planned cells, best model first', () => {
    const r = (cartella: string, ragionamento: string, assoluto: number): LeaderboardRow =>
        ({ variante: cartella, modello: parseFolder(cartella).modello, cartella, ragionamento, lettura: 'no', assoluto, canale: 'local', giro: 'v2' });
    const rows = [r('gemma_e4b-x-v2', 'on', 60), r('gemma_12b-off-x-v2', 'off', 80), r('gemma_12b-x-v2', 'on', 70)];
    const giro = { id: 'v2', titolo: 'v2', avanzamento: { 'gemma_e4b-off-x-v2': { fatti: 0, previsti: 18 }, 'gemma_12b-x-v2': { fatti: 5, previsti: 18 } } };
    const m = settingMatrix(rows, giro);
    assert.deepEqual(m.settings, ['off', 'on']);
    assert.deepEqual(m.rows.map((x) => x.id), ['gemma_12b', 'gemma_e4b']);
    assert.equal(m.rows[0].cells.on?.row?.assoluto, 70);
    assert.deepEqual(m.rows[0].cells.on?.progress, { fatti: 5, previsti: 18 });
    assert.equal(m.rows[1].cells.off?.row, undefined);
    assert.equal(m.rows[1].cells.off?.progress?.previsti, 18);
});

test('setting matrix keeps queued trials in their own named rows', () => {
    const row: LeaderboardRow = { variante: 'a', modello: 'gemma_e4b', cartella: 'gemma_e4b-off-x-v4-base', ragionamento: 'off', lettura: 'no', assoluto: 76, canale: 'local', giro: 'v4' };
    const giro = { id: 'v4', titolo: 'v4', avanzamento: {
        'gemma_e4b-off-x-v4-base': { fatti: 16, previsti: 16 },
        'gemma_e4b-off-x-v4-tappe': { fatti: 0, previsti: 8 },
        'gemma_e4b-off-x-v4-copertura': { fatti: 0, previsti: 8 },
    } };
    const m = settingMatrix([row], giro);
    assert.deepEqual(m.rows.map((x) => x.id), ['gemma_e4b-x-v4-base', 'gemma_e4b-x-v4-copertura', 'gemma_e4b-x-v4-tappe']);
    assert.deepEqual(m.rows[0].cells.off?.progress, { fatti: 16, previsti: 16 });
    assert.equal(m.rows[1].prova, 'v4-copertura');
    assert.equal(m.rows[2].cells.off?.progress?.previsti, 8);
});

test('best of a round needs enough chats and few blocking replies', () => {
    const base = { modello: 'x', canale: 'local', bloccanti: 0.05 } as LeaderboardRow;
    const rows = [{ ...base, variante: 'few', assoluto: 90, chat: 2 }, { ...base, variante: 'broken', assoluto: 85, chat: 10, bloccanti: 0.3 },
        { ...base, variante: 'ok', assoluto: 75, chat: 10 }];
    assert.equal(bestAbsolute(rows)?.variante, 'ok');
});

test('tiedLeaders detects overlapping 95% intervals and provisional standings', () => {
    const base = { modello: 'x', canale: 'local', bloccanti: 0.05, chat: 10 } as LeaderboardRow;
    const a = { ...base, variante: 'a', assoluto: 78.0, assoluto_min: 72.0, assoluto_max: 84.0 };
    const b = { ...base, variante: 'b', assoluto: 75.0, assoluto_min: 70.0, assoluto_max: 80.0 };
    const c = { ...base, variante: 'c', assoluto: 62.0, assoluto_min: 55.0, assoluto_max: 68.0 };
    assert.equal(intervalsOverlap(a, b), true);
    assert.equal(intervalsOverlap(a, c), false);
    const res = tiedLeaders([c, b, a]);
    assert.equal(res.provisional, false);
    assert.deepEqual(res.leaders.map((r) => r.variante), ['a', 'b']);

    const prov = tiedLeaders([{ ...base, variante: 'early', chat: 2, assoluto: 81.0 }]);
    assert.equal(prov.provisional, true);
    assert.deepEqual(prov.leaders.map((r) => r.variante), ['early']);
});

test('discardedInGiro extracts stopped variants and keeps round twins out of giro views', () => {
    const giro = {
        id: 'v2', titolo: 'Giro v2',
        avanzamento: {
            'g4-x-v2': { fatti: 5, previsti: 18 },
            'e4b-x-v2': { fatti: 4, previsti: 18, fermati: 14, motivo: 'scarto precoce' },
        },
    };
    assert.deepEqual(discardedInGiro(giro), [{ folder: 'e4b-x-v2', fermati: 14, motivo: 'scarto precoce' }]);
    const rows = [
        { variante: 'twin', modello: 'g', canale: 'local', giro: null },
        { variante: 'v2', modello: 'g', canale: 'local', giro: 'v2' },
    ] as LeaderboardRow[];
    assert.deepEqual(giroRows(rows, 'v2').map((r) => r.variante), ['v2']);
    assert.deepEqual(giroRows(rows, ALL_GIRI).map((r) => r.variante), ['v2']);
    assert.deepEqual(giroRows(rows, EXPERIMENTS_GIRO).map((r) => r.variante), ['twin']);
});

test('modelsDistinct answers yes, no or partly from the absolute 95% intervals', () => {
    const base = { modello: 'x', canale: 'local', bloccanti: 0.05, chat: 10 } as LeaderboardRow;
    const a = { ...base, variante: 'a', assoluto: 78, assoluto_min: 72, assoluto_max: 84 };
    const b = { ...base, variante: 'b', assoluto: 75, assoluto_min: 70, assoluto_max: 80 };
    const c = { ...base, variante: 'c', assoluto: 62, assoluto_min: 55, assoluto_max: 68 };
    const partly = modelsDistinct([c, b, a]);
    assert.equal(partly?.kind, 'partly');
    assert.equal(partly?.top.variante, 'a');
    assert.deepEqual(partly?.tied.map((r) => r.variante), ['b']);
    assert.deepEqual(partly?.below.map((r) => r.variante), ['c']);
    assert.equal(modelsDistinct([a, c])?.kind, 'yes');
    assert.equal(modelsDistinct([a, b])?.kind, 'no');
    // Come tiedLeaders: le varianti non affidabili non entrano nel confronto.
    assert.equal(modelsDistinct([a, { ...c, bloccanti: 0.5 }]), null);
});

test('modelsDistinct stays silent without two intervals (old data files)', () => {
    const base = { modello: 'x', canale: 'local', bloccanti: 0.05, chat: 10 } as LeaderboardRow;
    assert.equal(modelsDistinct([]), null);
    assert.equal(modelsDistinct([{ ...base, variante: 'a', assoluto: 78, assoluto_min: 72, assoluto_max: 84 }]), null);
    // Righe senza intervallo (file dati vecchi) non contano: nessuna frase.
    assert.equal(modelsDistinct([{ ...base, variante: 'a', assoluto: 78 }, { ...base, variante: 'b', assoluto: 70 }]), null);
    assert.equal(modelsDistinct(ROWS), null);
});
