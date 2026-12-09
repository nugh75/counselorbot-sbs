import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { caseState, firstOpenCase, nextCaseIndex, toggleMulti, toggleSingle, type EvaluationTask } from './research-evaluations.ts';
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
