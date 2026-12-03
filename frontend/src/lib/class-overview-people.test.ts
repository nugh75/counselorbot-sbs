import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
// @ts-expect-error -- Node runs TypeScript files directly.
import { classOverviewRole } from '../components/teacher/class-group-types.ts';
// @ts-expect-error -- Node runs TypeScript files directly.
import { fallbackClassShareLink, resolveClassShareLink } from './class-share-link.ts';

test('tutor sees no edit action, owner and admin manage the class, co-teacher does not', () => {
    assert.deepEqual(classOverviewRole('tutor', false), { isTutor: true, canManage: false });
    assert.deepEqual(classOverviewRole('tutor', true), { isTutor: true, canManage: false });
    assert.deepEqual(classOverviewRole('owner', false), { isTutor: false, canManage: true });
    assert.deepEqual(classOverviewRole('co_teacher', false), { isTutor: false, canManage: false });
    assert.deepEqual(classOverviewRole(null, true), { isTutor: false, canManage: true });
});

test('a server without a configured origin falls back to the browser origin', () => {
    const link = resolveClassShareLink(
        { code: 'GR-1', origin: '', tunnel_required: false },
        'GR-1',
        'https://school.example.test',
    );
    assert.equal(link.webLink, 'https://school.example.test/gruppo?g=GR-1');
    assert.equal(link.missingTunnel, false);
});

test('a configured origin wins and trailing slashes are removed', () => {
    const link = resolveClassShareLink(
        { origin: 'https://tunnel.example.org/', tunnel_required: false },
        'GR-2',
        'https://school.example.test',
    );
    assert.equal(link.webLink, 'https://tunnel.example.org/gruppo?g=GR-2');
    assert.equal(link.origin, 'https://tunnel.example.org');
});

test('the tunnel warning appears only when the backend requires the tunnel', () => {
    const required = resolveClassShareLink(
        { origin: '', tunnel_required: true },
        'GR-3',
        'http://127.0.0.1:3107',
    );
    assert.equal(required.webLink, '');
    assert.equal(required.missingTunnel, true);

    const notRequired = resolveClassShareLink(
        { origin: '', tunnel_required: false },
        'GR-3',
        'http://127.0.0.1:3107',
    );
    assert.equal(notRequired.webLink, 'http://127.0.0.1:3107/gruppo?g=GR-3');
    assert.equal(notRequired.missingTunnel, false);
});

test('a failed share-link request falls back to the browser origin', () => {
    const link = fallbackClassShareLink('GR-5', 'https://school.example.test/');
    assert.equal(link.webLink, 'https://school.example.test/gruppo?g=GR-5');
    assert.equal(link.missingTunnel, false);
});

test('an invalid payload fails closed without a link', () => {
    for (const payload of [null, [], 'nope', 42]) {
        const link = resolveClassShareLink(payload, 'GR-4', 'https://school.example.test');
        assert.equal(link.webLink, '');
        assert.equal(link.missingTunnel, false);
    }
});

test('the tutor banner is present in the overview source', () => {
    const source = readFileSync(new URL('../components/teacher/ClassOverviewTab.tsx', import.meta.url), 'utf8');
    assert.match(source, /isTutor && \(\s*<Callout variant="info" title=\{l\('tutorReadOnly'\)\}/);
});
