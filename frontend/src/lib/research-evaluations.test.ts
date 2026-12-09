import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { ABSTAIN_VOTE, abstainCase, canMark, caseState, firstOpenCase, isSkipped, nextCaseIndex, partitionCaseBlocks, scaleVotes, setVote, toggleMulti, toggleSingle, type EvaluationTask } from './research-evaluations.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { headerNavigation } from './header-navigation.ts';
import type { ResearchAccess } from './research-access';

const task = (answers: EvaluationTask['answers'] = {}): EvaluationTask => ({
    id: 't',
    title: 'T',
    description: '',
    cases: ['a', 'b', 'c'].map((id) => ({ id, meta: {}, blocks: [], items: ['x', 'y'] })),
    actions: { multi: { key: 'drop', label: 'Togli' }, single: { key: 'best', label: 'Metti in alto' } },
    note: true,
    answers,
});

test('an item is either dropped or put on top, never both', () => {
    const t = task();
    const dropped = toggleMulti(t, undefined, 'x');
    assert.deepEqual(dropped.drop, ['x']);
    const best = toggleSingle(t, dropped, 'x');
    assert.equal(best.best, 'x');
    assert.deepEqual(best.drop, []);
    const droppedAgain = toggleMulti(t, best, 'x');
    assert.deepEqual(droppedAgain.drop, ['x']);
    assert.equal(droppedAgain.best, null);
    assert.equal(toggleSingle(t, { best: 'y' }, 'y').best, null);
});

test('case state and navigation follow the marked cases', () => {
    assert.equal(caseState(undefined), 'todo');
    assert.equal(caseState({ drop: [] }), 'draft');
    assert.equal(caseState({ done: true }), 'done');
    const t = task({ a: { done: true }, b: { done: false } });
    assert.equal(firstOpenCase(t), 1);
    assert.equal(nextCaseIndex(t, 1), 2);
    assert.equal(nextCaseIndex(task({ a: { done: true }, c: { done: true } }), 2), 1);
    assert.equal(nextCaseIndex(task({ a: { done: true }, b: { done: true }, c: { done: true } }), 2), 2);
});

test('the research group appears only with the evaluations section', () => {
    const identity = { email: '', username: 'd', name: 'D', groups: ['docenti'], is_admin: false, authenticated: true };
    const base = { identity, access: null, accessLoading: false };
    const keys = (research: ResearchAccess | null | undefined) => headerNavigation({ ...base, research }).links.map((link: { key: string }) => link.key);
    assert.ok(!keys(undefined).includes('research-evaluations'));
    assert.ok(!keys(null).includes('research-evaluations'));
    assert.ok(keys({ sections: ['evaluations'] }).includes('research-evaluations'));
});

test('votes toggle, stay on the scale and gate the mark', () => {
    const rating: EvaluationTask = {
        ...task(),
        actions: { multi: null, single: null, scale: { key: 'voti', points: 5, labels: [], criteria: [{ key: 'ascolto', label: 'Ascolto', help: '' }, { key: 'complessivo', label: 'Complessivo', help: '' }] } },
    };
    let answer = setVote(rating, undefined, 'ascolto', 4);
    assert.deepEqual(scaleVotes(answer, rating.actions.scale), { ascolto: 4 });
    assert.equal(canMark(rating, answer), false);
    answer = setVote(rating, answer, 'complessivo', 2);
    assert.equal(canMark(rating, answer), true);
    answer = setVote(rating, answer, 'complessivo', 2);
    assert.deepEqual(scaleVotes(answer, rating.actions.scale), { ascolto: 4 });
    assert.deepEqual(setVote(rating, answer, 'ascolto', 6), answer);
    assert.deepEqual(setVote(rating, answer, 'altro', 3), answer);
    assert.equal(canMark(task(), undefined), true);
});

test('non rispondo works per criterion (0) and for the whole case', () => {
    const rating: EvaluationTask = {
        ...task(),
        actions: { multi: null, single: null, scale: { key: 'voti', points: 4, labels: ['non pertinente', 'no', 'in parte', 'sì'], criteria: [{ key: 'ascolto', label: 'Ascolto', help: '' }, { key: 'complessivo', label: 'Complessivo', help: '' }] } },
    };
    let ans = setVote(rating, undefined, 'ascolto', ABSTAIN_VOTE);
    assert.equal(scaleVotes(ans, rating.actions.scale).ascolto, 0);
    assert.equal(canMark(rating, ans), false);
    ans = setVote(rating, ans, 'complessivo', 3);
    assert.equal(canMark(rating, ans), true);

    const skipped = abstainCase(rating, { ...ans, note: 'caso ambiguo' });
    assert.equal(isSkipped(skipped), true);
    assert.equal(skipped.done, true);
    assert.equal(skipped.note, 'caso ambiguo');
    assert.deepEqual(scaleVotes(skipped, rating.actions.scale), {});
    assert.equal(canMark(rating, skipped), true);
    assert.equal(isSkipped(setVote(rating, skipped, 'ascolto', 2)), false);
});

test('partitionCaseBlocks separates profile, immediate context and target exchange', () => {
    const split = partitionCaseBlocks([
        { label: 'Profilo dello studente simulato (QSA)', text: '...', markdown: true },
        { label: 'Counselor, turno precedente (contesto)', text: 'Domanda intera?', markdown: true },
        { label: 'Studente', text: 'Risposta', markdown: false },
        { label: 'Risposta da valutare', text: 'Ok', markdown: true },
    ]);
    assert.equal(split.profileBlocks.length, 1);
    assert.equal(split.contextBlocks.length, 1);
    assert.deepEqual(split.exchangeBlocks.map((b) => b.label), ['Studente', 'Risposta da valutare']);

    const fallback = partitionCaseBlocks([{ label: 'Unico blocco (contesto)', text: 'Testo', markdown: false }]);
    assert.deepEqual(fallback.contextBlocks, []);
    assert.equal(fallback.exchangeBlocks.length, 1);
});
