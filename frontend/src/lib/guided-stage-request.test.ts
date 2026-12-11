import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import test from 'node:test';
// @ts-expect-error -- Node direct TypeScript runner requires extension.
import { normalizeStageText, STAGE_KEYWORDS, stageMentioned, stageRequest } from './guided-stage-request.ts';

const QSA = ['intro', 'cognitive', 'affective', 'sl-elaboration', 'sl-selfcontrol', 'sl-motivation', 'sl-emotions', 'sl-attribution', 'sl-social', 'sl-synthesis', 'sl-strategies'];
const QSA_FREE = QSA.slice(3, 9);
const QSAR = ['qsar-intro', 'qsar-cognitive', 'qsar-affective', 'qsar-processing', 'qsar-selfcontrol', 'qsar-motivation', 'qsar-emotions', 'qsar-attributions', 'qsar-synthesis', 'qsar-strategies'];
const QSAR_FREE = QSAR.slice(3, 8);
const OPENING = ['intro', 'cognitive', 'affective'];

const qsa = (current: string, message: string, covered: string[] = [...OPENING, current]) =>
    stageRequest({ phases: QSA, freeIds: QSA_FREE, covered, current, message });

test('named stage from the last opening stage jumps straight there', () => {
    assert.deepEqual(qsa('affective', 'passiamo alla dimensione sociale'), { mode: 'jump', target: 'sl-social' });
});

test('named stage from a free stage jumps straight there, skipped stages stay missing', () => {
    assert.deepEqual(qsa('sl-elaboration', 'Ok, passiamo alla dimensione sociale'), { mode: 'jump', target: 'sl-social' });
    // Le tappe saltate non entrano tra le coperte: la scelta successiva le offre ancora.
    const after = qsa('sl-social', 'passiamo a un altro argomento, non so quale', [...OPENING, 'sl-elaboration', 'sl-social']);
    assert.deepEqual(after, { mode: 'choose', options: ['sl-selfcontrol', 'sl-motivation', 'sl-emotions', 'sl-attribution'] });
});

test('English and other languages are recognised', () => {
    assert.deepEqual(qsa('sl-elaboration', "Let's move on to the social dimension"), { mode: 'jump', target: 'sl-social' });
    assert.deepEqual(qsa('affective', 'Can we talk about emotions now?'), { mode: 'jump', target: 'sl-emotions' });
    assert.deepEqual(qsa('affective', 'Pasemos a la motivación'), { mode: 'jump', target: 'sl-motivation' });
    assert.deepEqual(qsa('affective', "Passons au style d'attribution"), { mode: 'jump', target: 'sl-attribution' });
    assert.deepEqual(qsa('affective', 'Lass uns über Selbstkontrolle sprechen'), { mode: 'jump', target: 'sl-selfcontrol' });
    assert.deepEqual(qsa('affective', 'Kan vi gå till känslohantering?'), { mode: 'jump', target: 'sl-emotions' });
});

test('a very short message that only names the stage is enough', () => {
    assert.deepEqual(qsa('sl-motivation', 'dimensione sociale'), { mode: 'jump', target: 'sl-social' });
});

test('ambiguous or unknown stage with a change request offers the remaining stages', () => {
    const ambiguous = qsa('affective', 'passiamo alle emozioni o alla motivazione');
    assert.deepEqual(ambiguous, { mode: 'choose', options: QSA_FREE });
    const unknown = qsa('affective', 'passiamo a parlare dei miei voti');
    assert.deepEqual(unknown, { mode: 'choose', options: QSA_FREE });
});

test('no change request, or a generic "next", keeps today behaviour', () => {
    assert.equal(qsa('affective', 'ok'), null);
    assert.equal(qsa('affective', 'andiamo avanti'), null);
    assert.equal(qsa('affective', "Let's go to the next one"), null);
    // Parla di emozioni dentro la tappa, senza chiedere di cambiarla.
    assert.equal(qsa('sl-motivation', 'quando studio mi sale un po di ansia e perdo la motivazione per tutto il pomeriggio'), null);
});

test('naming the current stage alone is not a jump', () => {
    assert.equal(qsa('sl-social', 'dimensione sociale'), null);
});

test('opening stages jump only when the whole opening is done and the agreement is accepted', () => {
    assert.equal(qsa('cognitive', 'passiamo alla dimensione sociale', ['intro', 'cognitive']), null);
    assert.deepEqual(qsa('intro', 'passiamo alla dimensione sociale'), { mode: 'jump', target: 'sl-social' });
    assert.equal(stageRequest({ phases: QSA, freeIds: QSA_FREE, covered: QSA, current: 'affective', message: 'passiamo alla sociale', accepted: false }), null);
    assert.equal(qsa('sl-synthesis', 'passiamo alla dimensione sociale', QSA), null);
});

test('linear paths are never affected', () => {
    assert.equal(stageRequest({ phases: ['a', 'b'], freeIds: [], covered: ['a'], current: 'a', message: 'passiamo alla dimensione sociale' }), null);
});

test('QSAr uses its own stage ids; a stage it does not have is unknown', () => {
    const qsar = (message: string) => stageRequest({ phases: QSAR, freeIds: QSAR_FREE, covered: ['qsar-intro', 'qsar-cognitive', 'qsar-affective'], current: 'qsar-affective', message });
    assert.deepEqual(qsar('passiamo alle attribuzioni causali'), { mode: 'jump', target: 'qsar-attributions' });
    assert.deepEqual(qsar('passiamo alla dimensione sociale'), { mode: 'choose', options: QSAR_FREE });
});

test('the label shown to the student is recognised even when customised', () => {
    const result = stageRequest({ phases: QSA, freeIds: QSA_FREE, covered: [...OPENING], current: 'affective', message: 'andiamo al lavoro di gruppo', labels: { 'sl-social': '3.6 Lavoro di gruppo' } });
    assert.deepEqual(result, { mode: 'jump', target: 'sl-social' });
});

// Ogni etichetta `label_i18n` del backend (e quella italiana di base) deve
// riconoscere la propria tappa e nessun'altra.
test('every backend label of a free stage, in every language, names its own stage', () => {
    const backend = path.resolve(import.meta.dirname, '../../../backend');
    const i18n = readFileSync(path.join(backend, 'guided_step_label_i18n.py'), 'utf8');
    const config = readFileSync(path.join(backend, 'prompt_config.py'), 'utf8');
    const ids = Object.keys(STAGE_KEYWORDS);
    let checked = 0;
    for (const id of ids) {
        const block = i18n.match(new RegExp(`"${id}": \\{([^}]*)\\}`));
        assert.ok(block, `labels for ${id}`);
        const labels = [...block[1].matchAll(/"[a-z]{2}": "([^"]+)"/g)].map(m => m[1]);
        const italian = config.match(new RegExp(`"id": "${id}",\\s*"sort_order": \\d+,\\s*"label": "([^"]+)"`));
        assert.ok(italian, `italian label for ${id}`);
        labels.push(italian[1]);
        assert.ok(labels.length >= 6, `${id} has every language`);
        const siblings = ids.filter(other => other.startsWith('qsar-') === id.startsWith('qsar-'));
        for (const label of labels) {
            const text = normalizeStageText(label);
            assert.deepEqual(siblings.filter(other => stageMentioned(text, other)), [id], `${label} → ${id}`);
            checked += 1;
        }
    }
    assert.ok(checked >= 66);
});
