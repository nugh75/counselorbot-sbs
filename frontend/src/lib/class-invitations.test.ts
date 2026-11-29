import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
// @ts-expect-error -- Node runs TypeScript files directly.
import { fillTemplate, invitationMailto, parseEmails } from './class-invitations.ts';

test('mailto encodes recipient, subject and body', () => {
    const url = invitationMailto('anna+2a@example.test', 'Invito alla classe 2A & B', 'Apri: https://x.test/gruppo?g=GR-1&a=b');
    assert.equal(
        url,
        'mailto:anna%2B2a%40example.test?subject=Invito%20alla%20classe%202A%20%26%20B&body=Apri%3A%20https%3A%2F%2Fx.test%2Fgruppo%3Fg%3DGR-1%26a%3Db',
    );
});

test('mailto with several recipients keeps one encoded address per recipient', () => {
    const url = invitationMailto(['a+b@example.test', 'c@example.test'], 'Ciao', 'Testo');
    assert.equal(url, 'mailto:a%2Bb%40example.test,c%40example.test?subject=Ciao&body=Testo');
});

test('parseEmails splits commas and line breaks, trims and deduplicates', () => {
    assert.deepEqual(
        parseEmails(' Anna@Example.test, bob@example.test\nanna@example.test\ncarla@example.test, '),
        ['anna@example.test', 'bob@example.test', 'carla@example.test'],
    );
    assert.deepEqual(parseEmails('   '), []);
});

test('fillTemplate replaces known placeholders and keeps unknown ones', () => {
    assert.equal(fillTemplate('{class} - {email} {other}', { class: '2A', email: 'a@b.it' }), '2A - a@b.it {other}');
});

// #846: adding a student opens the mail client and marks the invitations sent.
test('add opens the mailto invitation and marks every invitation sent, only with a web link', () => {
    const source = readFileSync(new URL('../components/teacher/ClassEmailInvitations.tsx', import.meta.url), 'utf8');
    const add = source.slice(source.indexOf('const add ='), source.indexOf('return { invitations'));
    assert.match(add, /if \(!webLink\) return;/);
    assert.ok(add.indexOf('window.location.assign(mailto(created.map') > add.indexOf('if (!webLink) return;'));
    assert.match(add, /`\$\{base\}\/\$\{invitation\.id\}\/sent`, \{ method: 'POST' \}/);
});
