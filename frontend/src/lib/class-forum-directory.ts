export type ClassForumVariant = 'student' | 'teacher';

export interface ClassForumEntry {
    id: number;
    name: string;
    href: string;
}

function rows(payload: unknown): Record<string, unknown>[] {
    if (!Array.isArray(payload)) throw new Error('Invalid class forum directory');
    return payload.filter(row => row && typeof row === 'object') as Record<string, unknown>[];
}

// One list point for every class forum (#1089): students see the classes they
// belong to, teachers the classes they own or co-teach. The directory reuses
// the existing class lists; no new tracking is introduced.
export function classForumHref(variant: ClassForumVariant, groupId: number): string {
    return variant === 'student'
        ? `/profilo/classi/${groupId}/forum`
        : `/docente/classi/${groupId}?tab=forum`;
}

export function parseStudentForumClasses(payload: unknown): ClassForumEntry[] {
    return rows(payload)
        .map(row => ({ id: row.group_id, name: row.name }))
        .filter((row): row is { id: number; name: string } => Number.isInteger(row.id) && typeof row.name === 'string')
        .map(row => ({ ...row, href: classForumHref('student', row.id) }));
}

export function parseTeacherForumClasses(payload: unknown): ClassForumEntry[] {
    return rows(payload)
        .filter(row => row.my_role === 'owner' || row.my_role === 'co_teacher')
        .map(row => ({ id: row.id, name: row.name }))
        .filter((row): row is { id: number; name: string } => Number.isInteger(row.id) && typeof row.name === 'string')
        .map(row => ({ ...row, href: classForumHref('teacher', row.id) }));
}

export function parseForumUnread(payload: unknown): Record<string, number> {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return {};
    const byGroup = (payload as { by_group?: unknown }).by_group;
    if (!byGroup || typeof byGroup !== 'object' || Array.isArray(byGroup)) return {};
    return Object.fromEntries(
        Object.entries(byGroup as Record<string, unknown>)
            .filter(([, value]) => Number.isInteger(value) && (value as number) > 0) as [string, number][],
    );
}
