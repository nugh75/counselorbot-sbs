import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// Bug ba5fe8b8: after RIASEC the guided chat did not start and a completed
// RIASEC could not be resumed.
const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

test('the RIASEC result offers the guided chat with the raw totals the server stores', () => {
    const runner = read('../components/administration/QuestionnaireRunner.tsx');
    const riasecView = runner.slice(runner.indexOf("instrument === 'RIASEC' && riasecProfile"), runner.indexOf('const dimensions = [...new Set('));
    assert.match(riasecView, /href=\{`\/\?session_id=\$\{createdSessionId\}&instrument=\$\{instrument\}`\}/);
    assert.match(riasecView, /t\('admin\.run\.startChat'\)/);
    assert.match(runner, /profile\.riasec\.dimensions\) mappedScores\[d\.code\] = d\.raw_total/);
});

test('the guided chat reads RIASEC totals out of 40, not as stanines', () => {
    const chat = read('../components/qsa/GuidedChatInterface.tsx');
    assert.match(chat, /questionnaireType === 'RIASEC'[\s\S]{0,400}\/40`/);
});

test('a saved RIASEC compilation can be resumed from the tool entry', () => {
    const home = read('../app/page.tsx');
    assert.match(home, /requestedId === 'RIASEC' && !startedFromPlan[\s\S]{0,400}questionnaire_type === 'RIASEC'[\s\S]{0,200}\/somministrazione\/RIASEC/);
    const profile = read('../app/profilo/page.tsx');
    assert.match(profile, /'QAP', 'RIASEC'\]\.includes\(s\.questionnaire_type\)/);
    const method = read('../components/qsa/InputMethodSelector.tsx');
    assert.match(method, /questionnaire\?\.id !== 'RIASEC' \? \[\{ key: 'manual'/);
});
