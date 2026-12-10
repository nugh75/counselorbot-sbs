import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { groupDocuments, headingSlug, resolveDocLink, splitDetails } from './research-docs.ts';

const KNOWN = new Set([
    'esperimenti/README.md',
    'esperimenti/prova/README.md',
    'griglia-valutazione-conversazioni.md',
    'conversazioni-simulate/chat/README.md',
    'conversazioni-simulate/decisioni.md',
    'conversazioni-simulate/modelli/gemma/qsa.json',
]);

test('relative links open the document inside the page', () => {
    const from = 'esperimenti/README.md';
    assert.deepEqual(resolveDocLink(from, '../griglia-valutazione-conversazioni.md#taratura', KNOWN),
        { kind: 'doc', path: 'griglia-valutazione-conversazioni.md', anchor: 'taratura' });
    assert.deepEqual(resolveDocLink(from, 'prova/README.md', KNOWN), { kind: 'doc', path: 'esperimenti/prova/README.md', anchor: '' });
    assert.deepEqual(resolveDocLink(from, './prova/', KNOWN), { kind: 'doc', path: 'esperimenti/prova/README.md', anchor: '' });
    assert.deepEqual(resolveDocLink('conversazioni-simulate/chat/gemma/qsa.md', '../../modelli/gemma/qsa.json', KNOWN),
        { kind: 'doc', path: 'conversazioni-simulate/modelli/gemma/qsa.json', anchor: '' });
    assert.deepEqual(resolveDocLink('conversazioni-simulate/chat/gemma/qsa.md', '../README.md', KNOWN),
        { kind: 'doc', path: 'conversazioni-simulate/chat/README.md', anchor: '' });
});

test('anchors, external links and unknown targets', () => {
    assert.deepEqual(resolveDocLink('a.md', '#come-si-legge', KNOWN), { kind: 'anchor', anchor: 'come-si-legge' });
    assert.deepEqual(resolveDocLink('a.md', 'https://example.org', KNOWN), { kind: 'external', href: 'https://example.org' });
    for (const href of ['../../etc/passwd', '/etc/passwd', 'javascript:alert(1)', 'esperimenti/prova/run.py', '', '%E0%A4%A.md']) {
        assert.deepEqual(resolveDocLink('esperimenti/README.md', href, KNOWN), { kind: 'missing' }, href);
    }
});

test('heading slugs match GitHub anchors', () => {
    assert.equal(headingSlug('Taratura'), 'taratura');
    assert.equal(headingSlug('Come si legge'), 'come-si-legge');
    assert.equal(headingSlug('G1 Ascolto — d1, solo risposte'), 'g1-ascolto--d1-solo-risposte');
    assert.equal(headingSlug('Lettura dei messaggi (2026-12-05)'), 'lettura-dei-messaggi-2026-12-05');
});

test('details blocks become their own segments', () => {
    const text = '**[1] Counselor**\n\nCiao\n\n<details><summary>12.7 s · G3 2</summary>\n\n- controlli: ok\n\n</details>\n\n**Studente**\n';
    assert.deepEqual(splitDetails(text), [
        { kind: 'markdown', content: '**[1] Counselor**\n\nCiao\n\n' },
        { kind: 'details', summary: '12.7 s · G3 2', content: '\n\n- controlli: ok\n\n' },
        { kind: 'markdown', content: '\n\n**Studente**\n' },
    ]);
    assert.deepEqual(splitDetails('# Solo testo'), [{ kind: 'markdown', content: '# Solo testo' }]);
});

test('documents keep their order inside groups', () => {
    const groups = groupDocuments([
        { path: 'chat/README.md', title: 'Chat', group: '' },
        { path: 'chat/a/1.md', title: '1', group: 'a' },
        { path: 'chat/a/2.md', title: '2', group: 'a' },
        { path: 'chat/b/1.md', title: 'b1', group: 'b' },
    ]);
    assert.deepEqual(groups.map((g: { group: string; documents: unknown[] }) => [g.group, g.documents.length]), [['', 1], ['a', 2], ['b', 1]]);
});
