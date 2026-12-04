import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// Scheda strumento: una chat guidata in pausa si riprende da qui.
const page = readFileSync(new URL('../app/strumenti/[id]/page.tsx', import.meta.url), 'utf8');

test('the tool card reads the same paused chats as «Da riprendere»', () => {
    assert.match(page, /useResumeEntries\(/);
    assert.match(page, /pausedChatsForTool\(frozen, questionnaire\.id\)/);
});

test('with a paused chat, resuming is primary and a new path is secondary', () => {
    assert.match(page, /href=\{resumeHref\(latestPaused\)\}/);
    assert.match(page, /buttonClasses\('primary'/);
    assert.match(page, /t\('detail\.resume\.action'\)/);
    assert.match(page, /selector\.badge\.pausedOn/);
    // Nuovo percorso: stesso link di oggi, ma come azione secondaria.
    assert.match(page, /latestPaused\s*\?\s*\(?\s*<ButtonLink href=\{instrumentStartHref\(questionnaire\.id, true\)\} variant="secondary"/);
});

test('more paused chats link to the personal area list, no new list', () => {
    assert.match(page, /pausedChats\.length > 1/);
    assert.match(page, /href="\/profilo#personal-resume-title"/);
    assert.match(page, /t\('detail\.resume\.others', \{ count: pausedChats\.length - 1 \}\)/);
});

test('without a paused chat (or logged out) the card keeps the forward start button', () => {
    assert.match(page, /<ForwardButton href=\{instrumentStartHref\(questionnaire\.id, true\)\}/);
});

test('resume labels exist in all six languages', () => {
    const i18n = readFileSync(new URL('./i18n.ts', import.meta.url), 'utf8');
    for (const key of ['detail.resume.action', 'detail.resume.others']) {
        assert.equal(i18n.split(`'${key}'`).length - 1, 6, `missing ${key}`);
    }
});
