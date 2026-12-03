import assert from 'node:assert/strict';
import { test } from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { classForumHref, parseForumUnread, parseStudentForumClasses, parseTeacherForumClasses } from './class-forum-directory.ts';

test('student directory opens the class forum page for every membership', () => {
    const rows = parseStudentForumClasses([
        { group_id: 10, name: '1A' },
        { group_id: 'bad', name: 'ignored' },
        { false: true },
    ]);
    assert.deepEqual(rows, [{ id: 10, name: '1A', href: '/profilo/classi/10/forum' }]);
});

test('teacher directory keeps only owned or co-taught classes', () => {
    const rows = parseTeacherForumClasses([
        { id: 1, name: 'Owned', my_role: 'owner' },
        { id: 2, name: 'Co-taught', my_role: 'co_teacher' },
        { id: 3, name: 'Tutor', my_role: 'tutor' },
        { id: 4, name: 'No role', my_role: null },
    ]);
    assert.deepEqual(rows.map(row => row.id), [1, 2]);
    assert.equal(rows[0].href, '/docente/classi/1?tab=forum');
    assert.equal(classForumHref('student', 7), '/profilo/classi/7/forum');
});

test('unread badges reuse the existing by_group payload and drop empty counts', () => {
    assert.deepEqual(parseForumUnread({ total: 3, by_group: { '10': 3, '11': 0, '12': 'x' } }), { '10': 3 });
    assert.deepEqual(parseForumUnread(null), {});
    assert.deepEqual(parseForumUnread({ total: 0 }), {});
});
