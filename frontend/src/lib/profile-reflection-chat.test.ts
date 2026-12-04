import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

// La micro-chat dei Cambiamenti segue lo stesso standard delle altre chat
// (docs/design.md §4, audit chat §2): guscio, bolle, attesa, Markdown, composer,
// autoscroll condizionato, errori come avviso e feedback 👍/👎.
const i18n = readFileSync(new URL('./i18n.ts', import.meta.url), 'utf8');
const component = readFileSync(new URL('../components/profile/ProfileChangeReflection.tsx', import.meta.url), 'utf8');

test('profile reflection chat uses the shared chat primitives', () => {
    for (const primitive of ['ChatTranscript', 'ChatRow', 'ChatBubble', 'ChatPendingIndicator', 'ChatMarkdown', 'ChatComposerInput', 'ChatSendButton', 'ChatMessageActions']) {
        assert.match(component, new RegExp(`\\b${primitive}\\b`), primitive);
    }
    assert.match(component, /<ChatTranscript[\s\S]*aria-labelledby="profile-reflection-chat-title"/);
    assert.match(component, /<h3 id="profile-reflection-chat-title"/);
    assert.match(component, /<ChatComposerInput[\s\S]*aria-label=/);
    assert.match(component, /<ChatSendButton[^>]*sendLabel=\{t\('chat\.send'\)\}/);
});

test('profile reflection chat does not keep the old hand-made transcript', () => {
    assert.doesNotMatch(component, /ReactMarkdown|remarkGfm|TypingDots/);
    assert.doesNotMatch(component, /\bprose prose-sm\b/);
    assert.match(component, /<ChatComposerInput[\s\S]*?profileChanges\.chatPlaceholder/);
});

test('profile reflection chat scrolls only while the reader is at the bottom', () => {
    assert.match(component, /import \{ isNearBottom \} from '@\/lib\/chat-scroll'/);
    assert.match(component, /onScroll=\{\(event\) => \{ stickToBottom\.current = isNearBottom\(event\.currentTarget\); \}\}/);
});

test('profile reflection chat shows errors as an alert callout and saves thumbs feedback', () => {
    assert.match(component, /<Callout variant="danger"/);
    assert.match(component, /\/api\/strategy-feedback/);
    assert.match(component, /response_id: message\.responseId/);
    assert.match(component, /t\('assistant\.feedbackUp'\)/);
    assert.match(component, /t\('assistant\.feedbackDown'\)/);
});

test('the labels used by the chat exist in all six languages', () => {
    for (const key of ['profileChanges.assistantTitle', 'profileChanges.chatPlaceholder', 'profileChanges.errorPrefix', 'assistant.feedbackUp', 'assistant.feedbackDown', 'assistant.feedbackThanks']) {
        assert.equal(i18n.split(`'${key}':`).length - 1, 6, key);
    }
});
