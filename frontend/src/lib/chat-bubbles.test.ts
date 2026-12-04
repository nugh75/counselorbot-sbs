import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

// Standard unico delle bolle (#935): padding nella primitiva, nessun override
// ai call-site, un solo bordo attorno al Markdown, azioni di feedback nella
// chat libera come nella guidata.
test('ChatBubble carries the shared responsive padding', () => {
    const bubble = read('../components/ui/ChatBubble.tsx');
    assert.match(bubble, /const BASE = '[^']*px-3 py-2[^']*sm:px-3 sm:py-2[^']*lg:px-5 lg:py-3\.5'/);
});

test('guided and free chat do not override the bubble padding', () => {
    for (const path of ['../components/qsa/GuidedChatInterface.tsx', '../components/qsa/FreeChatInterface.tsx']) {
        assert.doesNotMatch(read(path), /className="px-3 py-2 sm:px-3 sm:py-2 lg:px-5 lg:py-3\.5"/);
    }
});

test('guide and free chat do not wrap Markdown in a second box', () => {
    const guided = read('../components/qsa/GuidedChatInterface.tsx');
    const free = read('../components/qsa/FreeChatInterface.tsx');
    assert.doesNotMatch(guided, /overflow-hidden bg-surface lg:rounded-card lg:border lg:border-line/);
    assert.doesNotMatch(free, /bg-surface lg:rounded-card lg:border lg:border-line/);
});

test('free chat transcript is labelled by the internal title like the guided one', () => {
    const free = read('../components/qsa/FreeChatInterface.tsx');
    assert.match(free, /aria-labelledby="guided-chat-title"/);
});

test('free chat has a welcome empty state with a guide link', () => {
    const free = read('../components/qsa/FreeChatInterface.tsx');
    assert.match(free, /free\.intro\.title/);
    assert.match(free, /<GuideHelpLink task="chat" \/>/);
});

test('free chat saves thumbs up and thumbs down feedback', () => {
    const free = read('../components/qsa/FreeChatInterface.tsx');
    assert.match(free, /submitStrategyFeedback/);
    assert.match(free, /\/api\/strategy-feedback/);
    assert.match(free, /guided\.feedback\.helpful/);
    assert.match(free, /guided\.feedback\.notHelpful/);
});
