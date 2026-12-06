import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { orientationGateBypass, orientationToolHref, safeOrientationNext } from './tool-catalog.ts';

test('the tool opens questionnaires with the Student area experience', () => {
    assert.equal(orientationToolHref('QSA'), '/?start=QSA&from=student');
    assert.equal(orientationToolHref('IDEA'), '/?start=IDEA&from=student');
    assert.equal(orientationToolHref('pqbl'), '/profilo/pqbl');
    assert.equal(orientationToolHref('unknown'), '/profilo');
});

test('the return destination stays inside the app and outside the tool', () => {
    assert.equal(safeOrientationNext('/profilo?section=portfolio'), '/profilo?section=portfolio');
    assert.equal(safeOrientationNext('//outside.example'), null);
    assert.equal(safeOrientationNext('/filo?next=/profilo'), null);
    assert.equal(safeOrientationNext('https://outside.example'), null);
});

test('required orientation does not interrupt recovery links', () => {
    assert.equal(orientationGateBypass('/', '?frozen=session-1'), true);
    assert.equal(orientationGateBypass('/', '?resume=1'), true);
    assert.equal(orientationGateBypass('/ricerca/classifica'), true);
    assert.equal(orientationGateBypass('/', '?session_id=session-2&instrument=QSA'), true);
    assert.equal(orientationGateBypass('/', '?start=QSA'), false);
    assert.equal(orientationGateBypass('/filo'), true);
    assert.equal(orientationGateBypass('/pqbl'), true);
    assert.equal(orientationGateBypass('/profilo/pqbl'), true);
});

test('local student pairing is not interrupted by orientation', () => {
    assert.equal(orientationGateBypass('/unisciti'), true);
});

test('role landing and the explicit introduction bypass the tool orientation gate', () => {
    for (const search of ['', '?view=home', '?view=questionnaires', '?view=intro']) {
        assert.equal(orientationGateBypass('/', search), true);
    }
    assert.equal(orientationGateBypass('/', '?start=IDEA'), false);
    const source = readFileSync(new URL('../app/page.tsx', import.meta.url), 'utf8');
    const handler = source.slice(source.indexOf('const startFromIntro'), source.indexOf('const returnToStudentArea'));
    assert.match(handler, /router\.push\('\/filo'\)/);
    assert.match(source, /<IntroScreen onStart=\{startFromIntro\}/);
});

test('the tool header carries no feature blurbs', () => {
    const source = readFileSync(new URL('../app/filo/page.tsx', import.meta.url), 'utf8');
    assert.doesNotMatch(source, /orientation\.feature\.|orientation\.platform/);
});

test('the tool only advises: it writes neither notebook nor booklet', () => {
    const api = readFileSync(new URL('./orientation-api.ts', import.meta.url), 'utf8');
    assert.doesNotMatch(api, /notebook-review|notebook_draft|notebook_reviewed/);
});



test('counselor cards show the AI model used by each persona', () => {
    const source = readFileSync(
        new URL('../components/questionnaire/CounselorSelector.tsx', import.meta.url),
        'utf8',
    );
    assert.match(source, /c\.model &&/);
    assert.match(source, /counselor\.modelLabel/);
    assert.match(source, /\{c\.model\}/);
});

test('the gate settles once per page load instead of re-checking on every route', () => {
    const source = readFileSync(
        new URL('../components/layout/OrientationGate.tsx', import.meta.url),
        'utf8',
    );
    // Una volta accertato che la Bussola non serve, il cancello non interroga
    // più il server né svuota il contenuto a ogni cambio rotta.
    assert.match(source, /let gateSettled = false/);
    assert.match(source, /if \(gateSettled\) \{[\s\S]*?setChecking\(false\)/);
    assert.match(source, /if \(!status\.required\) \{\s*\n\s*gateSettled = true/);
    // Un errore di rete non deve spegnere il cancello per tutta la sessione.
    assert.doesNotMatch(source, /catch \{[\s\S]{0,200}gateSettled = true/);
});

test('the real identity is fetched once and shared by its callers', () => {
    const source = readFileSync(new URL('./auth.ts', import.meta.url), 'utf8');
    assert.match(source, /let identityRequest: Promise<Identity \| null> \| null = null/);
    assert.match(source, /if \(identityRequest\) return identityRequest/);
    // Un errore di rete non resta in cache.
    assert.match(source, /identityRequest = null/);
});

test('a concluded conversation has a way out even when no tool is opened', () => {
    const source = readFileSync(new URL('../app/filo/page.tsx', import.meta.url), 'utf8');
    // Senza `?next=` — cioè per chi apre la Bussola dalla topbar invece di
    // esserci rimandato dal cancello — il pannello finale non aveva alcun
    // collegamento: restavano le schede degli strumenti e nient'altro.
    assert.match(source, /<div className="flex flex-wrap gap-2">\s*<Button type="button" variant="accent" onClick=\{goToTools\}>/);

});

test('the resume cards do not use decorative left borders', () => {
    const source = readFileSync(new URL('../app/filo/page.tsx', import.meta.url), 'utf8');
    assert.doesNotMatch(source, /border-l-/);
});

test('the end of the conversation has one way home to every tool, and its close button sits left', () => {
    // Chi concludeva la Bussola aveva "Torna alla home" e "Vedi tutti gli
    // strumenti": due tasti per la stessa strada. Ne resta uno, e "Continua da
    // dove eri diretto" compare solo se il cancello ha mandato qui con `?next=`.
    const source = readFileSync(new URL('../app/filo/page.tsx', import.meta.url), 'utf8');
    const completed = source.slice(source.indexOf("session.status === 'completed' && ("), source.indexOf('{!session && errorNote}'));
    assert.match(completed, /onClick=\{goToTools\}>\{t\('orientation\.completed\.allTools'\)\}/);
    assert.doesNotMatch(completed, /nav\.home/);
    assert.match(completed, /\{nextHref && <Link href=\{nextHref\}[^]*?orientation\.continue/);
    const close = source.slice(source.indexOf("session.status === 'in_progress' && session.recommendations.length > 0"), source.indexOf("t('orientation.complete')"));
    assert.match(close, /justify-start/);
    const dict = readFileSync(new URL('./i18n-orientation.ts', import.meta.url), 'utf8');
    assert.equal(dict.match(/'orientation\.completed\.allTools'/g)?.length, 6);
});
