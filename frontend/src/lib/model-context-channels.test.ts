import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

// Doppio canale di contesto (docs/superpowers/specs/2026-12-04-doppio-canale-contesto-design.md):
// il pannello mostra canale e livello che ogni modello usa, e "non assegnato" segue il canale.
const panel = readFileSync(new URL('../components/admin/ModelContextSettings.tsx', import.meta.url), 'utf-8');
const i18n = readFileSync(new URL('./i18n-prompt-map.ts', import.meta.url), 'utf-8');
const KEYS = ['admin.context.channels', 'admin.context.channelsHelp', 'admin.context.channel_locale', 'admin.context.channel_grande'];

test('the panel lists the resolved channel and level of each model', () => {
    assert.match(panel, /data\.resolved/);
    assert.match(panel, /admin\.context\.channel_\$\{/);
    for (const key of ['admin.context.channels', 'admin.context.channelsHelp']) assert.ok(panel.includes(key), key);
});

test('channel copy exists in all six languages and unassigned follows the channel', () => {
    for (const key of KEYS) assert.equal(i18n.split(`"${key}"`).length - 1, 6, key);
    assert.doesNotMatch(i18n, /"admin\.context\.unassigned": "Non assegnato: comportamento attuale"/);
});
