export type AccessRequestStatus = 'pending' | 'approved' | 'rejected';

export interface MyAccessRequest {
    id: number;
    group_id: number;
    group_name: string;
    status: AccessRequestStatus;
    role: string;
    requested_at: string | null;
    decided_at: string | null;
    decided_by: string | null;
}

export interface PendingAccessRequest {
    id: number;
    requester_username: string;
    requester_display_name: string | null;
    requester_email: string | null;
    role: string;
    requested_at: string | null;
}

function statusOf(value: unknown): AccessRequestStatus {
    return value === 'approved' || value === 'rejected' ? value : 'pending';
}

function text(value: unknown): string | null {
    return typeof value === 'string' && value.trim() ? value : null;
}

function idOf(value: unknown): number | null {
    return Number.isInteger(value) ? value as number : null;
}

export function parseMyAccessRequests(payload: unknown): MyAccessRequest[] {
    if (!Array.isArray(payload)) throw new Error('Invalid access requests');
    return payload.flatMap(row => {
        if (!row || typeof row !== 'object') return [];
        const data = row as Record<string, unknown>;
        const id = idOf(data.id);
        const groupId = idOf(data.group_id);
        const groupName = text(data.group_name);
        if (id === null || groupId === null || groupName === null) return [];
        return [{
            id, group_id: groupId, group_name: groupName,
            status: statusOf(data.status),
            role: text(data.role) ?? 'co_teacher',
            requested_at: text(data.requested_at),
            decided_at: text(data.decided_at),
            decided_by: text(data.decided_by),
        }];
    });
}

export function parsePendingAccessRequests(payload: unknown): PendingAccessRequest[] {
    if (!Array.isArray(payload)) throw new Error('Invalid access requests');
    return payload.flatMap(row => {
        if (!row || typeof row !== 'object') return [];
        const data = row as Record<string, unknown>;
        const id = idOf(data.id);
        const username = text(data.requester_username);
        if (id === null || username === null) return [];
        return [{
            id, requester_username: username,
            requester_display_name: text(data.requester_display_name),
            requester_email: text(data.requester_email),
            role: text(data.role) ?? 'co_teacher',
            requested_at: text(data.requested_at),
        }];
    });
}
