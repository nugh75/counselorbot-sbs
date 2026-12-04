import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

// Gruppo 2 dell'audit chat (docs/audit/chat-ui-coherence.md §2): «Primi passi /
// Riprendi il filo» adotta intestazione interna, composer standard, autoscroll
// condizionato, feedback 👍/👎 e streaming con stop.
const page = read('../app/filo/page.tsx');
const api = read('./orientation-api.ts');

test('the conversation has an internal header with only the tool name', () => {
    assert.match(page, /<h2 id="filo-chat-title"[^>]*>\{t\(titleKey\)\}<\/h2>/);
    assert.match(page, /aria-labelledby="filo-chat-title"/);
    assert.doesNotMatch(page, /CounselorBot AI/);
});

test('the composer uses the shared surface and send label', () => {
    assert.match(page, /className="border-t border-line bg-surface p-4"/);
    assert.doesNotMatch(page, /border-t border-line bg-surface-sunken p-4/);
    assert.match(page, /sendLabel=\{t\('chat\.send'\)\}/);
    assert.match(page, /stopLabel=\{t\('chat\.stop'\)\}/);
    assert.match(page, /onStop=\{stopGeneration\}/);
});

test('the chat streams and keeps the reader position', () => {
    assert.match(page, /useChatContinuation/);
    assert.match(page, /streamChat\(/);
    assert.match(page, /orientationMessageStreamPath\(session\.session_id\)/);
    assert.match(page, /isNearBottom\(event\.currentTarget\)/);
    assert.match(page, /<ChatContinuation locale=\{lang\}/);
    // La conversazione a voce legge la risposta mentre arriva, come nell'Assistente.
    assert.match(page, /onSend=\{\(text, onPartial\) => submitMessage\(/);
    assert.match(api, /message\/stream/);
});

test('assistant replies carry a response_id and vote through strategy-feedback', () => {
    assert.match(page, /message\.response_id/);
    assert.match(page, /\/api\/strategy-feedback/);
    assert.match(page, /questionnaire_type: 'ORIENTATION'/);
    assert.match(page, /ThumbsUp|ThumbsDown/);
});

test('layout: chat on top, tools proposed inside the reply, then resume and start sections', () => {
    const chat = page.indexOf('<ChatTranscript');
    const resume = page.indexOf('<ResumeSection items=');
    const start = page.indexOf('<StartTools');
    assert.ok(chat > 0 && chat < resume && resume < start);
    // The proposals live in the bubble of the last reply, as compact links on the
    // brand tint, and the old cards under the chat are gone.
    assert.match(page, /index === lastAssistantIndex && !sending && picks\.length > 0 && <ToolPicks/);
    assert.match(page, /rounded-control bg-brand-soft/);
    assert.doesNotMatch(page, /RecommendationSection|bussola-recommendations|orientation\.recommendations\./);
    // «Da riprendere» speaks the Personal area language.
    assert.match(page, /<EntrySection id="resume-cards-title"/);
    assert.match(page, /<EntryLink/);
    // «Da dove partire» uses no model: catalog and enabled tools only.
    const startTools = page.slice(page.indexOf('function StartTools'), page.indexOf('function ToolPicks'));
    assert.match(startTools, /resolveActiveStudentTools/);
    assert.doesNotMatch(startTools, /orientation\/sessions|streamChat/);
});
