'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Send, UserMinus, UserPlus, Users, X } from 'lucide-react';
import { Button, buttonClasses } from '@/components/ui/Button';
import { Select, Textarea } from '@/components/ui/Field';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { apiFetch, getIdentity } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import {
    fillTemplate, invitationMailto, parseEmails,
    type CoTeacher, type CoTeacherShare, type GroupInvitation, type ShareRole,
} from '@/lib/class-invitations';
import { ClassPendingAccessRequests } from './ClassAccessRequests';

type TextKey = keyof typeof classSettingsTexts;

export interface ClassTeacherRow {
    shareId: number | null;
    username: string;
    displayName: string | null;
    email: string | null;
    role: ShareRole;
    grantedBy: string | null;
}

function useRoleLabel() {
    const { lang } = useI18n();
    return (role: ShareRole | null | undefined) => classSettingsText(lang, role === 'tutor' ? 'roleTutor' : 'roleCoTeacher');
}

// Co-teachers and tutors with their share id (needed to change role or remove).
// The co-teachers endpoint adds display name and email; the shares endpoint
// carries the id, so the two lists are merged by username.
export function useClassTeachers(groupId: number) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const [rows, setRows] = useState<ClassTeacherRow[]>([]);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    const fetchRows = useCallback(async () => {
        const [sharesRes, teachersRes] = await Promise.all([
            apiFetch(`/api/admin/groups/${groupId}/shares`),
            apiFetch(`/api/admin/groups/${groupId}/co-teachers`),
        ]);
        const sharesPayload = sharesRes.ok ? await sharesRes.json() : [];
        const teachersPayload = teachersRes.ok ? await teachersRes.json() : [];
        const shares: CoTeacherShare[] = Array.isArray(sharesPayload) ? sharesPayload : [];
        const teachers: CoTeacher[] = Array.isArray(teachersPayload) ? teachersPayload : [];
        const info = new Map(teachers.map(row => [row.username, row]));
        return shares.map(share => {
            const extra = info.get(share.shared_with_username);
            return {
                shareId: share.id,
                username: share.shared_with_username,
                displayName: extra?.display_name ?? null,
                email: extra?.email ?? null,
                role: (share.role === 'tutor' ? 'tutor' : 'co_teacher') as ShareRole,
                grantedBy: share.granted_by_username ?? null,
            };
        });
    }, [groupId]);

    const load = useCallback(async () => {
        try {
            setRows(await fetchRows());
        } catch {
            setError(classSettingsText(lang, 'shareError'));
        } finally {
            setLoading(false);
        }
    }, [fetchRows, lang]);

    useEffect(() => {
        let active = true;
        fetchRows()
            .then(rows => { if (active) { setRows(rows); setError(''); } })
            .catch(() => { if (active) setError(classSettingsText(lang, 'shareError')); })
            .finally(() => { if (active) setLoading(false); });
        return () => { active = false; };
    }, [fetchRows, lang]);

    const setRole = async (shareId: number, role: ShareRole) => {
        setBusy(true);
        setError('');
        try {
            const res = await apiFetch(`/api/admin/groups/${groupId}/shares/${shareId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ role }),
            });
            if (!res.ok) throw new Error('role failed');
            await load();
        } catch {
            setError(l('shareError'));
        } finally {
            setBusy(false);
        }
    };

    const remove = async (shareId: number) => {
        setBusy(true);
        setError('');
        try {
            const res = await apiFetch(`/api/admin/groups/${groupId}/shares/${shareId}`, { method: 'DELETE' });
            if (!res.ok) throw new Error('remove failed');
            await load();
        } catch {
            setError(l('shareError'));
        } finally {
            setBusy(false);
        }
    };

    return { rows, loading, busy, error, setRole, remove, reload: load };
}

export function useTeacherInvitations(groupId: number, groupName: string, webLink: string, enabled: boolean, ownerUsername = '') {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const roleLabel = useRoleLabel();
    const [invitations, setInvitations] = useState<GroupInvitation[]>([]);
    const [email, setEmail] = useState('');
    const [role, setRole] = useState<ShareRole>('co_teacher');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    // #1093: name the teacher who sends the invitation; the class owner is the
    // fallback until the identity is loaded.
    const [teacherName, setTeacherName] = useState(ownerUsername);
    const base = `/api/admin/groups/${groupId}/teacher-invitations`;

    useEffect(() => {
        let active = true;
        getIdentity()
            .then(identity => {
                const name = (identity?.name || identity?.username || '').trim();
                if (active && name) setTeacherName(name);
            })
            .catch(() => undefined);
        return () => { active = false; };
    }, []);

    const load = useCallback(async () => {
        try {
            const res = await apiFetch(base);
            const data: unknown = res.ok ? await res.json() : null;
            if (Array.isArray(data)) setInvitations(data);
        } catch {
            // Actions report their own errors.
        }
    }, [base]);

    useEffect(() => {
        if (!enabled) return;
        let active = true;
        apiFetch(base)
            .then(res => (res.ok ? res.json() : null))
            .then(data => { if (active && Array.isArray(data)) setInvitations(data); })
            .catch(() => undefined);
        return () => { active = false; };
    }, [enabled, base]);

    const mailto = (to: string | readonly string[], invitationRole: ShareRole) => invitationMailto(
        to,
        fillTemplate(l('teacherInvitationMailSubject'), { class_name: groupName }),
        fillTemplate(l('teacherInvitationMailBody'), {
            class_name: groupName,
            teacher_name: teacherName,
            role: roleLabel(invitationRole),
            link: webLink || l('linkUnavailable'),
        }),
    );

    const add = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const addresses = parseEmails(email);
        if (!enabled || busy || addresses.length === 0) return;
        const invitationRole = role;
        void (async () => {
            setBusy(true);
            setError('');
            const invited: GroupInvitation[] = [];
            try {
                for (const address of addresses) {
                    const res = await apiFetch(base, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ email: address, role: invitationRole }),
                    });
                    if (res.status === 409) setError(l('invitationDuplicate'));
                    else if (!res.ok) setError(l('invitationError'));
                    else {
                        const body = await res.json() as { status: string; invitation: GroupInvitation };
                        // An account already exists: the backend shares at once.
                        if (body.status === 'invited') invited.push(body.invitation);
                    }
                }
                setEmail('');
                if (webLink && invited.length > 0) {
                    window.location.assign(mailto(invited.map(invitation => invitation.email), invitationRole));
                    for (const invitation of invited) {
                        await apiFetch(`${base}/${invitation.id}/sent`, { method: 'POST' });
                    }
                }
                await load();
            } catch {
                setError(l('invitationError'));
            } finally {
                setBusy(false);
            }
        })();
    };

    const run = async (action: () => Promise<Response>) => {
        setBusy(true);
        setError('');
        try {
            const res = await action();
            if (!res.ok) throw new Error('invitation failed');
            await load();
        } catch {
            setError(l('invitationError'));
        } finally {
            setBusy(false);
        }
    };

    return {
        invitations, pending: invitations.filter(invitation => !invitation.accepted_at),
        email, setEmail, role, setRole, busy, error, base, add, run, mailto, reload: load,
    };
}

type TeacherInvitations = ReturnType<typeof useTeacherInvitations>;

function TeacherPendingList({ webLink, state }: { webLink: string; state: TeacherInvitations }) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const roleLabel = useRoleLabel();
    const { pending, busy, base, run, mailto } = state;
    return (
        <div className="space-y-2">
            <h4 className="text-sm font-semibold text-ink">
                {fillTemplate(l('pendingInvitationsCount'), { count: String(pending.length) })}
            </h4>
            {pending.length === 0 ? (
                <p className="text-xs text-ink-muted">{l('noPendingInvitations')}</p>
            ) : (
                <ul className="divide-y divide-line border-y border-line">
                    {pending.map(invitation => (
                        <li key={invitation.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                            <div className="min-w-0">
                                <p className="truncate text-sm text-ink">{invitation.email}</p>
                                <p className="text-xs text-ink-muted">
                                    {roleLabel(invitation.role)} · {invitation.sent_at
                                        ? `${l('invitationSent')} ${new Date(invitation.sent_at).toLocaleDateString(lang)}`
                                        : l('invitationNotSent')}
                                </p>
                            </div>
                            <div className="flex gap-2">
                                {webLink && (
                                    <a
                                        href={mailto(invitation.email, invitation.role ?? 'co_teacher')}
                                        onClick={() => void run(() => apiFetch(`${base}/${invitation.id}/resend`, { method: 'POST' }))}
                                        className={buttonClasses('secondary')}
                                    >
                                        <Send className="h-3.5 w-3.5" aria-hidden />
                                        {invitation.sent_at ? l('resendInvitation') : l('sendInvitation')}
                                    </a>
                                )}
                                <Button
                                    type="button"
                                    variant="ghost"
                                    disabled={busy}
                                    onClick={() => void run(() => apiFetch(`${base}/${invitation.id}`, { method: 'DELETE' }))}
                                    aria-label={`${l('cancelInvitation')}: ${invitation.email}`}
                                >
                                    <X className="h-3.5 w-3.5" aria-hidden />
                                    {l('cancelInvitation')}
                                </Button>
                            </div>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}

export function ClassTeacherColumn({
    groupId, groupName, ownerUsername, webLink, canManage, canInvite, isTutor, headingId,
}: {
    groupId: number; groupName: string; ownerUsername: string; webLink: string;
    canManage: boolean; canInvite: boolean; isTutor: boolean; headingId?: string;
}) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const roleLabel = useRoleLabel();
    const teachers = useClassTeachers(groupId);
    const invitations = useTeacherInvitations(groupId, groupName, webLink, canInvite, ownerUsername);
    return (
        <div className="space-y-4">
            <h3 id={headingId} className="flex flex-wrap items-center gap-2 text-lg font-semibold text-ink">
                <Users className="h-5 w-5 text-link" aria-hidden />
                {l('teacherPeopleTitle')}
            </h3>

            <ul className="divide-y divide-line border-y border-line">
                <li className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                    <span className="min-w-0">
                        <span className="block truncate text-sm font-semibold text-ink">@{ownerUsername}</span>
                        <span className="text-xs text-ink-muted">{l('owner')}</span>
                    </span>
                    <StatusBadge>{l('roleOwner')}</StatusBadge>
                </li>
                {teachers.rows.map(row => (
                    <li key={row.username} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                        <span className="min-w-0">
                            <span className="block truncate text-sm font-semibold text-ink">{row.displayName || row.username}</span>
                            <span className="block truncate font-mono text-xs text-ink-muted">@{row.username}{row.email ? ` · ${row.email}` : ''}</span>
                        </span>
                        {canManage && row.shareId !== null ? (
                            <span className="flex flex-wrap items-center gap-2">
                                <Select
                                    aria-label={`${l('teacherRole')}: ${row.username}`}
                                    value={row.role}
                                    disabled={teachers.busy}
                                    onChange={event => void teachers.setRole(row.shareId as number, event.target.value as ShareRole)}
                                    className="w-40"
                                >
                                    <option value="co_teacher">{l('roleCoTeacher')}</option>
                                    <option value="tutor">{l('roleTutor')}</option>
                                </Select>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    disabled={teachers.busy}
                                    aria-label={`${l('removeShare')}: ${row.username}`}
                                    onClick={() => void teachers.remove(row.shareId as number)}
                                >
                                    <UserMinus className="h-4 w-4" aria-hidden />
                                    {l('removeShare')}
                                </Button>
                            </span>
                        ) : (
                            <span className="text-xs text-ink-muted">{roleLabel(row.role)}</span>
                        )}
                    </li>
                ))}
            </ul>
            {teachers.error && <p role="alert" className="text-xs text-warning">{teachers.error}</p>}

            {canManage && <ClassPendingAccessRequests groupId={groupId} onChanged={() => void teachers.reload()} />}

            {canInvite && (
                <div className="space-y-3 border-t border-line pt-4">
                    <div>
                        <h4 className="flex items-center gap-2 text-sm font-semibold text-ink">
                            <UserPlus className="h-4 w-4 text-link" aria-hidden />
                            {l('inviteTeacherTitle')}
                        </h4>
                        <p className="mt-1 text-xs text-ink-muted">{l('inviteTeacherHint')}</p>
                    </div>
                    <form onSubmit={invitations.add} className="space-y-2">
                        <label htmlFor={`invite-teacher-${groupId}`} className="sr-only">{l('teacherEmail')}</label>
                        <Textarea
                            id={`invite-teacher-${groupId}`}
                            rows={2}
                            required
                            value={invitations.email}
                            onChange={event => invitations.setEmail(event.target.value)}
                            placeholder={l('inviteEmailsPlaceholder')}
                        />
                        <div className="flex flex-wrap items-center gap-2">
                            <label htmlFor={`invite-teacher-role-${groupId}`} className="text-sm text-ink-body">{l('teacherRole')}</label>
                            <Select
                                id={`invite-teacher-role-${groupId}`}
                                value={invitations.role}
                                onChange={event => invitations.setRole(event.target.value as ShareRole)}
                                className="w-44"
                            >
                                <option value="co_teacher">{l('roleCoTeacher')}</option>
                                <option value="tutor">{l('roleTutor')}</option>
                            </Select>
                            <Button type="submit" variant="secondary" disabled={invitations.busy}>
                                {l('inviteAction')}
                            </Button>
                        </div>
                    </form>
                    {invitations.error && <p role="alert" className="text-xs text-warning">{invitations.error}</p>}
                    <TeacherPendingList webLink={webLink} state={invitations} />
                </div>
            )}

            {!canManage && !isTutor && (
                <p className="text-xs text-ink-muted">{l('teacherManageOwnerOnly')}</p>
            )}
        </div>
    );
}
