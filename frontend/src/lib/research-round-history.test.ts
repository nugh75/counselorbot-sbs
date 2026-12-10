import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// Storia dei giri (#1187): il pannello mostra un gradino per giro e, sotto ognuno, le modifiche
// provate con verdetto ed esito. Il colore del verdetto è il semaforo condiviso (StateBadge).
const lib = readFileSync(new URL('./research-experiments.ts', import.meta.url), 'utf8');
const page = readFileSync(new URL('../app/ricerca/modifiche/page.tsx', import.meta.url), 'utf8');
const i18n = readFileSync(new URL('./i18n-research.ts', import.meta.url), 'utf8');
const verdict = readFileSync(new URL('../components/research/ChangeVerdict.tsx', import.meta.url), 'utf8');

test('a round step carries the changes tried with verdict and outcome, on N rounds', () => {
    assert.match(lib, /export interface RoundHistoryChange \{[^}]*verdetto: ChangeState;/);
    assert.match(lib, /esito: 'promossa' \| 'archiviata' \| 'in_prova' \| null;/);
    assert.match(lib, /modifiche: RoundHistoryChange\[\];/);
    assert.match(lib, /punteggi: Record<string, number \| null>/);
    assert.doesNotMatch(lib, /modifiche_promosse/);
});

test('the panel lists every step and every change with the shared verdict colour', () => {
    assert.match(page, /steps\.map\(\(step\) =>/);
    assert.match(page, /step\.modifiche\.map\(\(m\) =>/);
    assert.match(page, /<StateBadge state=\{m\.verdetto\} text=\{text\} \/>/);
    assert.match(page, /experiments\.esito\.\$\{m\.esito\}/);
    assert.doesNotMatch(page, /modifiche_promosse/);
    assert.match(verdict, /import \{ scaleColor \} from '@\/lib\/value-scale';/);
    assert.match(verdict, /funziona: 1,/);
    assert.match(verdict, /non_funziona: 0,/);
});

test('the outcome labels exist in both languages', () => {
    for (const key of ['experiments.history.changes', 'experiments.esito.promossa',
        'experiments.esito.archiviata', 'experiments.esito.in_prova']) {
        assert.match(i18n, new RegExp(`'${key.replaceAll('.', '\\.')}'`), key);
    }
});
