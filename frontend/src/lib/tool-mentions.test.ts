import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
// @ts-expect-error -- Node's TypeScript runner requires the extension.
import { remarkToolMentions, replaceToolMentions, type ToolMention } from './tool-mentions.ts';

// Nomi visibili da i18n.ts (q.<id>.name), che il runner di Node non importa.
const NAMES: Record<string, Record<string, string>> = {
    it: { EVENTO_STUDIO: 'Evento di studio', OBIETTIVO_STUDIO: 'Obiettivo di apprendimento' },
    en: { EVENTO_STUDIO: 'Study event', OBIETTIVO_STUDIO: 'Learning objective' },
    es: { EVENTO_STUDIO: 'Evento de estudio', OBIETTIVO_STUDIO: 'Objetivo de aprendizaje' },
    fr: { EVENTO_STUDIO: 'Événement d’étude', OBIETTIVO_STUDIO: 'Objectif d’apprentissage' },
    de: { EVENTO_STUDIO: 'Lernereignis', OBIETTIVO_STUDIO: 'Lernziel' },
    sv: { EVENTO_STUDIO: 'Studiehändelse', OBIETTIVO_STUDIO: 'Inlärningsmål' },
};
const LANGUAGES = Object.keys(NAMES);
const IDS = ['QSA', 'QSAr', 'EVENTO_STUDIO', 'OBIETTIVO_STUDIO', 'IDEA'];

function mentionsFor(lang: string, disabled: string[] = []): Map<string, ToolMention> {
    const mentions = new Map<string, ToolMention>();
    for (const id of IDS) {
        const mention = { label: NAMES[lang][id] ?? (id === 'IDEA' ? 'Idea' : id), href: disabled.includes(id) ? undefined : `/?start=${id}` };
        mentions.set(id, mention);
        mentions.set(mention.label, mention);
    }
    return mentions;
}

function render(markdown: string, plugins: unknown[]): string {
    return renderToStaticMarkup(createElement(ReactMarkdown, { remarkPlugins: plugins as never }, markdown));
}

const pills = (html: string) => [...html.matchAll(/<span data-tool-mention="([^"]+)">([^<]+)<\/span>/g)].map(m => [m[1], m[2]]);

test('technical ids become the visible name with the tool link, in every language', () => {
    for (const code of LANGUAGES) {
        const mentions = mentionsFor(code);
        const label = mentions.get('EVENTO_STUDIO')!.label;
        const html = render('Riprendi il QSA, poi EVENTO_STUDIO. Non QSAr2 né xQSA.', [remarkGfm, remarkToolMentions(mentions)]);
        assert.deepEqual(pills(html), [['/?start=QSA', 'QSA'], ['/?start=EVENTO_STUDIO', label]], code);
        assert.ok(!html.includes('EVENTO_STUDIO<'), code);
    }
});

test('visible names in the current language are recognised, longest first', () => {
    for (const code of LANGUAGES) {
        const mentions = mentionsFor(code);
        const name = mentions.get('OBIETTIVO_STUDIO')!.label;
        const html = render(`- **${name}** ti aiuta.`, [remarkGfm, remarkToolMentions(mentions)]);
        assert.deepEqual(pills(html), [['/?start=OBIETTIVO_STUDIO', name]], code);
    }
    // «QSAr» non è «QSA» seguito da una lettera.
    assert.deepEqual(pills(render('Il QSAr è breve.', [remarkToolMentions(mentionsFor('it'))])), [['/?start=QSAr', 'QSAr']]);
});

test('a disabled tool shows its visible name without a link', () => {
    const mentions = mentionsFor('en', ['EVENTO_STUDIO']);
    const html = render('Try EVENTO_STUDIO.', [remarkToolMentions(mentions)]);
    assert.equal(html, '<p>Try Study event.</p>');
});

test('code and existing links are left untouched', () => {
    const mentions = mentionsFor('it');
    const markdown = '`QSA` e\n\n```\nEVENTO_STUDIO\n```\n\n[il QSA](https://example.org)';
    assert.equal(render(markdown, [remarkGfm, remarkToolMentions(mentions)]), render(markdown, [remarkGfm]));
});

test('the option off leaves the output unchanged', () => {
    const markdown = 'Il QSA e EVENTO_STUDIO.\n\n| A | B |\n| - | - |\n| QSA | Idea |';
    assert.equal(render(markdown, [remarkGfm, remarkToolMentions(new Map())]), render(markdown, [remarkGfm]));
    assert.equal(replaceToolMentions(markdown, undefined), markdown);
});

test('speech text reads visible names', () => {
    assert.equal(replaceToolMentions('Prova OBIETTIVO_STUDIO o IDEA.', mentionsFor('it', ['IDEA'])), 'Prova Obiettivo di apprendimento o Idea.');
});

test('RIASEC is a catalog id, so it becomes a pill linking to its start when enabled', async () => {
    // @ts-expect-error -- Node runs TypeScript files directly.
    const { ACTIVE_QUESTIONNAIRE_IDS, isStartableQuestionnaireId, orientationToolHref } = await import('./tool-catalog.ts');
    assert.ok(ACTIVE_QUESTIONNAIRE_IDS.includes('RIASEC'));
    for (const [toolKeys, expected] of [[['RIASEC'], [['/?start=RIASEC&amp;from=student', 'RIASEC']]], [['QSA'], []]] as const) {
        const access = { restricted: true, tool_keys: [...toolKeys] };
        const mention = { label: 'RIASEC', href: isStartableQuestionnaireId('RIASEC', null, access as never) ? orientationToolHref('RIASEC') : undefined };
        assert.deepEqual(pills(render('Hai già il RIASEC.', [remarkToolMentions(new Map([['RIASEC', mention]]))])), expected);
    }
});
