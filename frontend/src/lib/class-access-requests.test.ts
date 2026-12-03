import assert from 'node:assert/strict';
import { test } from 'node:test';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { parseMyAccessRequests, parsePendingAccessRequests } from './class-access-requests.ts';

test('my access requests keep only complete rows and normalise the status', () => {
    const rows = parseMyAccessRequests([
        { id: 1, group_id: 10, group_name: '1A', status: 'approved', role: 'co_teacher', decided_by: 'owner' },
        { id: 2, group_id: 11, group_name: '2B', status: 'unexpected' },
        { id: 3, group_id: 12 },
        null,
    ]);
    assert.deepEqual(rows.map(row => [row.id, row.status, row.role]), [[1, 'approved', 'co_teacher'], [2, 'pending', 'co_teacher']]);
    assert.throws(() => parseMyAccessRequests({}), /Invalid access requests/);
});

test('pending requests carry the requester identity for the owner', () => {
    const rows = parsePendingAccessRequests([
        { id: 7, requester_username: 'other', requester_display_name: 'Other', requester_email: 'other@example.test' },
        { id: 8 },
    ]);
    assert.deepEqual(rows, [{
        id: 7, requester_username: 'other', requester_display_name: 'Other',
        requester_email: 'other@example.test', role: 'co_teacher', requested_at: null,
    }]);
});
