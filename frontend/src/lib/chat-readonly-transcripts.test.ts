import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

// s6-chat-readonly: trascritti read-only e visualizzatore log allineati alle
// primitive della chat (audit chat-ui-coherence §1, derive Y/Z/AA/AC/AD).
const read = (name: string) => readFileSync(new URL(`../components/${name}.tsx`, import.meta.url), 'utf-8');

test('LogViewer renders log markdown with ChatMarkdown, not its own prose renderer', () => {
    const source = read('admin/LogViewer');
    assert.match(source, /<ChatMarkdown content=/);
    assert.doesNotMatch(source, /LogMarkdown|ReactMarkdown|\bprose\b/);
});

test('LogViewer overlay veil uses the theme token, no raw palette', () => {
    const source = read('admin/LogViewer');
    assert.match(source, /bg-backdrop/);
    assert.doesNotMatch(source, /bg-slate-/);
});

test('PlanActivityReview transcript uses ChatRow and ChatBubble with the student on the right', () => {
    const source = read('administration/PlanActivityReview');
    assert.match(source, /<ChatRow/);
    assert.match(source, /<ChatBubble/);
    assert.match(source, /role="log"/);
    assert.doesNotMatch(source, /bg-brand-soft/);
});

test('PracticeChats transcript uses bubbles and ChatMarkdown instead of plain text', () => {
    const source = read('teacher/PracticeChats');
    assert.match(source, /<ChatRow/);
    assert.match(source, /<ChatBubble/);
    assert.match(source, /<ChatMarkdown/);
    assert.match(source, /role="log"/);
    assert.doesNotMatch(source, /whitespace-pre-line/);
});

test('TavoloCompose uses ChatComposerInput and keeps Enter as a newline (generation form)', () => {
    const source = read('tavolo/TavoloCompose');
    assert.match(source, /<ChatComposerInput/);
    assert.doesNotMatch(source, /<textarea/);
    assert.match(source, /aria-label=\{label\('compose'\)\}/);
    assert.match(source, /onKeyDown=\{\(\) => undefined\}/);
});
