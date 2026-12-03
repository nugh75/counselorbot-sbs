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

// #1091: comma and semicolon are both accepted, with spaces and line breaks.
test('parseEmails accepts semicolons mixed with commas, spaces and line breaks', () => {
    assert.deepEqual(
        parseEmails('a@example.test; b@example.test,  c@example.test\r\nd@example.test;\na@example.test'),
        ['a@example.test', 'b@example.test', 'c@example.test', 'd@example.test'],
    );
});

// #1093: the template fills the class and the teacher as well as the link.
test('fillTemplate fills teacher_name, class_name, email and link placeholders', () => {
    assert.equal(
        fillTemplate('{teacher_name} -> {class_name} ({email}) {link}', {
            teacher_name: 'Maria Rossi', class_name: '2A', email: 'a@b.it', link: 'https://x.test/gruppo?g=GR-1',
        }),
        'Maria Rossi -> 2A (a@b.it) https://x.test/gruppo?g=GR-1',
    );
});

function invitationTextLine(key: string): string {
    const source = readFileSync(new URL('./i18n-class-settings.ts', import.meta.url), 'utf8');
    const line = source.split('\n').find(row => row.trimStart().startsWith(`${key}:`));
    assert.ok(line, `missing ${key}`);
    return line;
}

test('the student invitation names the class and the teacher in every language', () => {
    const line = invitationTextLine('invitationMailBody');
    // The teacher name appears in the opening line and in the signature.
    assert.equal((line.match(/\{teacher_name\}/g) ?? []).length, 12);
    assert.equal((line.match(/\{class_name\}/g) ?? []).length, 6);
    assert.equal((line.match(/\{email\}/g) ?? []).length, 6);
    assert.equal((line.match(/\{link\}/g) ?? []).length, 6);
});

// #1092/#1093: the co-teacher message uses the same teacher/class placeholders.
test('the co-teacher invitation names the class and the inviting teacher in every language', () => {
    const subject = invitationTextLine('teacherInvitationMailSubject');
    const body = invitationTextLine('teacherInvitationMailBody');
    assert.equal((subject.match(/\{teacher_name\}/g) ?? []).length, 6);
    assert.equal((subject.match(/\{class_name\}/g) ?? []).length, 6);
    // The teacher name appears in the opening line and in the signature.
    assert.equal((body.match(/\{teacher_name\}/g) ?? []).length, 12);
    assert.equal((body.match(/\{class_name\}/g) ?? []).length, 6);
    assert.equal((body.match(/\{email\}/g) ?? []).length, 6);
    assert.equal((body.match(/\{link\}/g) ?? []).length, 6);
});

test('the approved warm invitation keeps its line breaks and steps', () => {
    const subject = invitationTextLine('invitationMailSubject');
    const body = invitationTextLine('invitationMailBody');
    const teacherBody = invitationTextLine('teacherInvitationMailBody');
    assert.match(subject, /"\{teacher_name\} ti invita nella classe «\{class_name\}»"/);
    assert.match(body, /"Ciao!\\nSono \{teacher_name\} e ti invito a far parte della classe/);
    assert.match(body, /\\n\\nPer entrare bastano pochi passi:\\n1\. apri questo link: \{link\}\\n2\. accedi/);
    assert.match(teacherBody, /ti invito a collaborare con me nella classe/);
    assert.match(teacherBody, /\\nTi aspetto!\\n\{teacher_name\}"/);
});

test('fillTemplate replaces known placeholders and keeps unknown ones', () => {
    assert.equal(fillTemplate('{class_name} - {email} {other}', { class_name: '2A', email: 'a@b.it' }), '2A - a@b.it {other}');
});

// #846: adding a student opens the mail client and marks the invitations sent.
test('add opens the mailto invitation and marks every invitation sent, only with a web link', () => {
    const source = readFileSync(new URL('../components/teacher/ClassEmailInvitations.tsx', import.meta.url), 'utf8');
    const add = source.slice(source.indexOf('const add ='), source.indexOf('return { invitations'));
    assert.match(add, /if \(!webLink\) return;/);
    assert.ok(add.indexOf('window.location.assign(mailto(created.map') > add.indexOf('if (!webLink) return;'));
    assert.match(add, /`\$\{base\}\/\$\{invitation\.id\}\/sent`, \{ method: 'POST' \}/);
});

// #1090/#1092: beside mailto, the invite text and the pending addresses can be copied.
test('the invitation offers copy-the-message and copy-the-addresses alternatives', () => {
    const source = readFileSync(new URL('../components/teacher/ClassEmailInvitations.tsx', import.meta.url), 'utf8');
    assert.match(source, /navigator\.clipboard\.writeText/);
    assert.match(source, /l\('invitationTemplateTitle'\)/);
    assert.match(source, /l\('copyInvitation'\)/);
    assert.match(source, /l\('copyAddresses'\)/);
    assert.match(source, /const preview = message\(/);
});
