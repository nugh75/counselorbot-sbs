import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { researchText, type ResearchTextKey } from './i18n-research.ts';
import type { Criterion } from './research-experiments';

const criteri: Criterion[] = [
    { tipo: 'quota_max', controllo: 'closing_question', valore: 0.2, superato: false, valore_misurato: '65% (216) → 65% (216)' },
    { tipo: 'bloccanti_non_peggio', superato: true, valore_misurato: '8.7% → 9.3% (gravi 6.3% → 5.1%)' },
    { tipo: 'confronto_min', valore: 0.45, superato: false, valore_misurato: '45% · 50% · 54%' },
    { tipo: 'quota_max', controllo: 'missing_stage_content', valore: 0.0, superato: null, valore_misurato: '' },
    { tipo: 'quota_max', controllo: 'hold_closing_question', valore: 0.0, superato: null, valore_misurato: '' },
    { tipo: 'quota_max', controllo: 'stage_announced', valore: 0.05, superato: null, valore_misurato: '' },
    { tipo: 'difetto_ridotto', difetto: 'disagio ignorato', superato: true, valore_misurato: '3.2% → 1.8%' },
    { tipo: 'tempo_max', valore: 1.15, superato: true, valore_misurato: '×1.00' },
    { tipo: 'bloccanti_max', valore: 0.2, superato: true, valore_misurato: '7%' },
];

test('every v4 criterion has a label, so the Modifiche page does not crash', () => {
    for (const lang of ['it', 'en']) {
        for (const criterion of criteri) {
            const value = criterion.valore;
            const shown = typeof value === 'number' ? (criterion.tipo === 'tempo_max' ? value.toFixed(2) : `${Math.round(value * 100)}%`) : '';
            const key = `experiments.crit.${criterion.tipo}` as ResearchTextKey;
            const label = researchText(lang, key, { value: shown, defect: criterion.difetto ?? '', check: criterion.controllo ?? '' });
            assert.ok(label.length > 0, `${criterion.tipo} (${lang})`);
        }
    }
});
