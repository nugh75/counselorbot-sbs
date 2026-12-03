import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { ClassTool } from './class-settings';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { classToolHref, enabledClassToolKeys } from './class-tools.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { classToolsTexts } from './i18n-class-tools.ts';

const tool = (key: string, category: ClassTool['category'], enabled = true, extra: Partial<ClassTool> = {}): ClassTool => ({
    key, kind: category === 'assessment' || category === 'guided' ? 'instrument' : 'personal',
    category, label_i18n: {}, admin_enabled: true, enabled, always_on: category === 'always_on', ...extra,
});

test('the class tools filter drops disabled switches, the forum and always-on entries', () => {
    const settings = {
        disabled_tool_keys: ['ZTPI', 'tavolo'],
        tools: [
            tool('QSA', 'assessment'),
            tool('ZTPI', 'assessment', false),
            tool('IDEA', 'guided'),
            tool('tavolo', 'personal', false),
            tool('goals', 'personal'),
            tool('bussola', 'support'),
            tool('forum', 'forum'),
            tool('notebook', 'always_on'),
            tool('QPCC', 'assessment', false, { admin_enabled: false }),
            tool('QAP', 'assessment', false),
        ],
    };
    assert.deepEqual(enabledClassToolKeys(settings), ['QSA', 'IDEA', 'goals', 'bussola']);
});

test('class tools start instruments in the class view and keep personal pages', () => {
    assert.equal(classToolHref('QSA', true), '/?start=QSA&from=student');
    assert.equal(classToolHref('QSA', false), '/?start=QSA');
    assert.equal(classToolHref('goals', true), '/profilo/obiettivi');
    assert.equal(classToolHref('bussola', false), '/bussola');
    assert.equal(classToolHref('assistant', true), '/assistente');
});

test('class tools labels cover six languages', () => {
    for (const [key, translations] of Object.entries(classToolsTexts)) {
        assert.equal(translations.length, 6, key);
        assert.ok(translations.every(text => text.trim().length > 0), key);
    }
});
