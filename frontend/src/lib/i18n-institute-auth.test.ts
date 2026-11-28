import assert from 'node:assert/strict';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { instituteText, instituteTexts } from './i18n-institute-auth.ts';

test('institute labels are complete in all six languages', () => {
    for (const [key, translations] of Object.entries(instituteTexts)) {
        assert.equal(translations.length, 6, key);
        for (const [index, lang] of ['it', 'en', 'es', 'fr', 'de', 'sv'].entries()) {
            const label = instituteText(lang, key as keyof typeof instituteTexts);
            assert.equal(label, translations[index]);
            assert.ok(label.trim().length > 0, `${key}/${lang} is empty`);
        }
    }
});

test('institute labels interpolate values and fall back to English', () => {
    assert.equal(
        instituteText('it', 'rateLimited', { seconds: 30 }),
        'Troppi tentativi. Attendi 30 secondi prima di riprovare.',
    );
    assert.equal(
        instituteText('unknown', 'passwordTooShort', { min: 8 }),
        'The password must be at least 8 characters.',
    );
});
