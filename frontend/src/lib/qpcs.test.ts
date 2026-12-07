import test from 'node:test';
import assert from 'node:assert/strict';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { QUESTIONNAIRES, factorTranslationKey, isReusableProfile } from './questionnaires.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { FACTOR_DICTS } from './i18n-factors.ts';
import factors from './qpcs-schema.json' with { type: 'json' };

test('QPCS uses official factor order, names and direct scale direction', () => {
    assert.deepEqual(QUESTIONNAIRES.QPCS.factors.map(f => f.code), ['F1', 'F2', 'F3', 'F4', 'F5', 'F6']);
    assert.deepEqual(QUESTIONNAIRES.QPCS.invertedFactors, []);
    for (const [lang, dictionary] of Object.entries(FACTOR_DICTS)) {
        for (const factor of factors) {
            assert.equal(dictionary[factorTranslationKey('QPCS', factor.code)], factor.labels[lang as keyof typeof factor.labels]);
        }
    }
});

test('the legacy result stays outside new QPCS readings', () => {
    const scores = Object.fromEntries(factors.map(f => [f.code, 5]));
    assert.ok(isReusableProfile('QPCS', scores));
    const invalidProfiles: Record<string, number>[] = [
        { S1: 5, S2: 5, S3: 5, S4: 5, S5: 5 }, { F1: 5 }, { ...scores, F2: 5.5 }, { ...scores, F6: 10 },
    ];
    for (const invalid of invalidProfiles) {
        assert.equal(isReusableProfile('QPCS', invalid), false);
    }
});
