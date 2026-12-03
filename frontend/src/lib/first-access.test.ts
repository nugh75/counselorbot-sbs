import assert from 'node:assert/strict';
import test from 'node:test';
import type { Identity } from './auth';
// @ts-expect-error -- Node runs TypeScript files directly.
import { INTRO_HREF, STUDENT_AREA_HREF, TEACHER_AREA_HREF, isFirstAccess, resolveAccessDestination } from './first-access.ts';

const student: Identity = {
    authenticated: true, username: 'student', email: '', name: '', groups: ['studenti'], is_admin: false,
};
const teacher: Identity = {
    authenticated: true, username: 'teacher', email: '', name: '', groups: ['docenti'], is_admin: false,
};

test('a first-access student without an invitation lands on the introduction', () => {
    assert.deepEqual(resolveAccessDestination(student, { firstAccess: true }),
        { href: INTRO_HREF, classView: null });
});

test('a first-access student from a class invitation lands in that class view', () => {
    assert.deepEqual(resolveAccessDestination(student, { firstAccess: true, joinedClassId: 12 }),
        { href: STUDENT_AREA_HREF, classView: 12 });
});

test('a teacher lands in the teacher area on first access, invitation or not', () => {
    assert.deepEqual(resolveAccessDestination(teacher, { firstAccess: true }),
        { href: TEACHER_AREA_HREF, classView: null });
    assert.deepEqual(resolveAccessDestination(teacher, { firstAccess: true, joinedClassId: 12 }),
        { href: TEACHER_AREA_HREF, classView: null });
});

test('later accesses keep the role area', () => {
    assert.deepEqual(resolveAccessDestination(student, { firstAccess: false }),
        { href: STUDENT_AREA_HREF, classView: null });
    assert.deepEqual(resolveAccessDestination(student, { firstAccess: false, joinedClassId: 12 }),
        { href: STUDENT_AREA_HREF, classView: null });
});

test('an explicit validated next wins over every destination', () => {
    assert.deepEqual(resolveAccessDestination(student, { firstAccess: true, search: '?next=%2Fprofilo%2Ftaccuino' }),
        { href: '/profilo/taccuino', classView: null });
    assert.deepEqual(resolveAccessDestination(teacher, { firstAccess: true, search: 'next=/docente%3Ftab%3Dclassi' }),
        { href: '/docente?tab=classi', classView: null });
});

test('an invalid next does not change the destination', () => {
    for (const next of ['https://evil.example', '//evil.example', '/login', '/login?next=/admin']) {
        assert.deepEqual(resolveAccessDestination(student, { firstAccess: true, search: `?next=${encodeURIComponent(next)}` }),
            { href: INTRO_HREF, classView: null });
    }
});

test('the first-access signal reuses completed onboarding', () => {
    assert.equal(isFirstAccess(null), true);
    assert.equal(isFirstAccess({ setup_completed: false }), true);
    assert.equal(isFirstAccess({ setup_completed: true }), false);
});
