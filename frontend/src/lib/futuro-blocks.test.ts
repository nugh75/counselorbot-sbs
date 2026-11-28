import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { cardsMessage, parseFuturoCards, parseFuturoScenarios, scenarioChoiceMessage, scenarioDraft, scenarioEditMessage, selectedCards, toggleCard } from './futuro-blocks.ts';
// @ts-expect-error -- Node runs TypeScript files directly.
import { isGoalInstrument } from './goal-draft.ts';

const cards = parseFuturoCards([
    { text: 'Ascolto gli altri', kind: 'real', note: 'Dalle cose che hai raccontato.' },
    { text: 'Mi organizzo con calma', kind: 'near', note: 'Una possibilità da esplorare.' },
    { text: 'Preferisco decidere da solo', kind: 'opposite', note: '' },
    { text: 'Cucino per la squadra', kind: 'distractor', note: '' },
    { text: '   ', kind: 'real', note: 'vuota' },
    { text: 'Curiosità', kind: 'unknown', note: '' },
]);

test('cards are parsed, invalid kinds fall back and empty text is dropped', () => {
    assert.deepEqual(cards.map(card => card.text), ['Ascolto gli altri', 'Mi organizzo con calma', 'Preferisco decidere da solo', 'Cucino per la squadra', 'Curiosità']);
    assert.equal(cards[0].kind, 'real');
    assert.equal(cards[3].kind, 'distractor');
    assert.equal(cards[4].kind, 'real');
});

test('selection toggles and the sent message never contains the kind', () => {
    assert.deepEqual(toggleCard([], 1), [1]);
    assert.deepEqual(toggleCard([1], 1), []);
    assert.deepEqual(toggleCard([0], 2), [0, 2]);
    assert.deepEqual(selectedCards(cards, [0, 2]).map(card => card.text), ['Ascolto gli altri', 'Preferisco decidere da solo']);

    const message = cardsMessage('it', cards, [0, 1, 2, 3]);
    assert.match(message, /Ascolto gli altri/);
    assert.match(message, /Mi organizzo con calma/);
    for (const kind of ['real', 'near', 'opposite', 'distractor']) assert.equal(message.includes(kind), false, kind);
    for (const note of cards.map(card => card.note).filter(Boolean)) assert.equal(message.includes(note), false, note);
    assert.equal(cardsMessage('it', cards, []), '');
});

test('scenarios parse to three options and keep story and steps', () => {
    const scenarios = parseFuturoScenarios([
        { title: 'Un anno fuori', story: 'Mi sveglio presto e lavoro in un laboratorio.', steps: ['Cercare un tirocinio', '', 'Parlare con un tutor'] },
        { title: '', story: 'Solo storia', steps: 'not-a-list' },
        { title: 'Terzo', story: 'Altra storia', steps: ['a', 'b', 'c', 'd', 'e', 'f'] },
        { title: 'Quarto scartato', story: 'Oltre il limite', steps: [] },
    ]);
    assert.equal(scenarios.length, 3);
    assert.deepEqual(scenarios[0].steps, ['Cercare un tirocinio', 'Parlare con un tutor']);
    assert.deepEqual(scenarios[1].steps, []);
    assert.equal(scenarios[2].steps.length, 5);
});

test('choosing or editing a scenario produces a natural student message', () => {
    const scenario = { title: 'Un anno fuori', story: 'Mi sveglio presto e lavoro in un laboratorio.', steps: ['Cercare un tirocinio', 'Parlare con un tutor'] };
    const chosen = scenarioChoiceMessage('it', scenario);
    assert.match(chosen, /Un anno fuori/);
    assert.match(chosen, /Mi sveglio presto/);
    assert.match(chosen, /Cercare un tirocinio/);

    const draft = scenarioDraft(scenario);
    assert.match(draft, /Un anno fuori/);
    assert.match(draft, /Parlare con un tutor/);
    assert.match(scenarioEditMessage('it', `${draft}\n\nAggiungo una pausa.`), /Aggiungo una pausa/);
});

test('FUTURO reuses the goal draft contract at the last step', () => {
    assert.equal(isGoalInstrument('FUTURO'), true);
    assert.equal(isGoalInstrument('SAVICKAS'), false);
});

test('the card component exposes selection but never renders the kind or the note', () => {
    const source = readFileSync(new URL('../components/qsa/FuturoCards.tsx', import.meta.url), 'utf8');
    assert.match(source, /aria-pressed=\{pressed\}/);
    assert.match(source, /type="button"/);
    assert.doesNotMatch(source, /\.kind\b/);
    assert.doesNotMatch(source, /card\.note/);
    assert.doesNotMatch(source, /notePrefix/);
});
