import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { absoluteRows, filterRows, headline, instrumentNames, isReliable, percent, score, scoreInterval, sortRows, winShare, type LeaderboardRow } from './research-leaderboard.ts';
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
    assert.deepEqual(keys(['evaluations', 'leaderboard', 'docs']), ['research-evaluations', 'research-leaderboard', 'research-docs']);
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
