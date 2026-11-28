'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Copy, KeyRound, Power, UserPlus, Users } from 'lucide-react';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { instituteText, type InstituteTextKey } from '@/lib/i18n-institute-auth';
import { Button } from '@/components/ui/Button';
import { Field, Input, Select } from '@/components/ui/Field';

type InstituteUser = {
    id: number;
    username: string;
    role: 'institute_admin' | 'teacher' | 'student';
    display_name: string | null;
    is_active: boolean;
    must_change_password: boolean;
};

const MIN_PASSWORD = 8;

export function InstituteUsersPanel() {
    const { lang } = useI18n();
    const l = (key: InstituteTextKey, vars?: Record<string, string | number>) => instituteText(lang, key, vars);
    const [users, setUsers] = useState<InstituteUser[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState<string>('');
    const [message, setMessage] = useState('');

    const [username, setUsername] = useState('');
    const [displayName, setDisplayName] = useState('');
    const [role, setRole] = useState<'teacher' | 'student'>('teacher');
    const [tempPassword, setTempPassword] = useState('');

    const [resetId, setResetId] = useState<number | null>(null);
    const [resetPassword, setResetPassword] = useState('');
    const [link, setLink] = useState('');

    const roleLabel = (value: InstituteUser['role']) =>
        value === 'institute_admin' ? l('roleAdmin') : value === 'teacher' ? l('roleTeacher') : l('roleStudent');

    const fetchUsers = useCallback(async () => {
        const response = await apiFetch('/api/institute-admin/users');
        if (!response.ok) throw new Error('users');
        return await response.json() as { users: InstituteUser[] };
    }, []);

    const load = useCallback(async () => {
        try {
            const body = await fetchUsers();
            setUsers(body.users);
            setError('');
        } catch {
            setError(instituteText(lang, 'usersError'));
        } finally {
            setLoading(false);
        }
    }, [fetchUsers, lang]);

    useEffect(() => {
        let active = true;
        fetchUsers()
            .then((body) => {
                if (!active) return;
                setUsers(body.users);
                setLoading(false);
            })
            .catch(() => {
                if (!active) return;
                setError(instituteText(lang, 'usersError'));
                setLoading(false);
            });
        return () => { active = false; };
    }, [fetchUsers, lang]);

    const createUser = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
        setError('');
        setMessage('');
        if (tempPassword.length < MIN_PASSWORD) {
            setError(l('passwordTooShort', { min: MIN_PASSWORD }));
            return;
        }
        setBusy('create');
        try {
            const response = await apiFetch('/api/institute-admin/users', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    username,
                    role,
                    temporary_password: tempPassword,
                    display_name: displayName.trim() || null,
                }),
            });
            if (!response.ok) {
                setError(response.status === 409 ? l('usernameTaken') : l('createUserError'));
                return;
            }
            setUsername('');
            setDisplayName('');
            setTempPassword('');
            setMessage(l('resetTempCreated'));
            await load();
        } catch {
            setError(l('createUserError'));
        } finally {
            setBusy('');
        }
    };

    const toggleActive = async (user: InstituteUser) => {
        if (busy) return;
        setBusy(`toggle-${user.id}`);
        setError('');
        setMessage('');
        try {
            const response = await apiFetch(`/api/institute-admin/users/${user.id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_active: !user.is_active }),
            });
            if (!response.ok) {
                setError(l('updateError'));
                return;
            }
            await load();
        } catch {
            setError(l('updateError'));
        } finally {
            setBusy('');
        }
    };

    const resetTemporary = async (user: InstituteUser) => {
        if (resetPassword.length < MIN_PASSWORD) {
            setError(l('passwordTooShort', { min: MIN_PASSWORD }));
            return;
        }
        setBusy(`reset-${user.id}`);
        setError('');
        setMessage('');
        setLink('');
        try {
            const response = await apiFetch(`/api/institute-admin/users/${user.id}/reset-password`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ temporary_password: resetPassword }),
            });
            if (!response.ok) {
                setError(l('resetError'));
                return;
            }
            setResetPassword('');
            setMessage(l('resetTempCreated'));
            await load();
        } catch {
            setError(l('resetError'));
        } finally {
            setBusy('');
        }
    };

    const resetLink = async (user: InstituteUser) => {
        setBusy(`link-${user.id}`);
        setError('');
        setMessage('');
        setLink('');
        try {
            const response = await apiFetch(`/api/institute-admin/users/${user.id}/reset-password`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({}),
            });
            if (!response.ok) {
                setError(l('resetError'));
                return;
            }
            const body = await response.json() as { link: string };
            setLink(body.link);
            setMessage(l('resetLinkCreated'));
        } catch {
            setError(l('resetError'));
        } finally {
            setBusy('');
        }
    };

    return (
        <div className="space-y-6">
            <div className="rounded-card border border-line bg-surface shadow-card p-4 space-y-2">
                <h2 className="text-lg font-semibold text-ink flex items-center gap-2">
                    <Users className="h-5 w-5 text-brand" />
                    {l('adminUsersTitle')}
                </h2>
                <p className="text-sm text-ink-muted">{l('adminUsersSubtitle')}</p>
            </div>

            {error && <p className="text-sm text-danger" role="alert">{error}</p>}
            {message && <p className="text-sm text-success" role="status">{message}</p>}
            {link && (
                <div className="rounded-card border border-line bg-surface-raised p-4 space-y-2">
                    <p className="break-all text-xs text-ink-body">{link}</p>
                    <Button type="button" variant="secondary" size="sm"
                        onClick={() => { void navigator.clipboard.writeText(link); }}>
                        <Copy className="h-4 w-4" /> {l('copyLink')}
                    </Button>
                </div>
            )}

            <form onSubmit={createUser} className="rounded-card border border-line bg-surface shadow-card p-4 space-y-4">
                <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
                    <UserPlus className="h-4 w-4 text-brand" /> {l('createUserSubmit')}
                </h3>
                <div className="grid gap-4 sm:grid-cols-2">
                    <Field label={l('usernameLabel')}>
                        <Input value={username} onChange={(event) => setUsername(event.target.value)}
                            placeholder={l('usernamePlaceholder')} required />
                    </Field>
                    <Field label={l('displayNameLabel')}>
                        <Input value={displayName} onChange={(event) => setDisplayName(event.target.value)} />
                    </Field>
                    <Field label={l('roleLabel')}>
                        <Select value={role} onChange={(event) => setRole(event.target.value as 'teacher' | 'student')}>
                            <option value="teacher">{l('roleTeacher')}</option>
                            <option value="student">{l('roleStudent')}</option>
                        </Select>
                    </Field>
                    <Field label={l('tempPasswordLabel')} help={l('tempPasswordHint')}>
                        <Input type="password" autoComplete="new-password" value={tempPassword}
                            onChange={(event) => setTempPassword(event.target.value)} required />
                    </Field>
                </div>
                <Button type="submit" disabled={busy === 'create'}>
                    {busy === 'create' ? l('createUserBusy') : l('createUserSubmit')}
                </Button>
            </form>

            {loading ? (
                <p className="text-sm text-ink-muted">{l('usersLoading')}</p>
            ) : users.length === 0 ? (
                <p className="text-sm text-ink-muted">{l('noUsers')}</p>
            ) : (
                <ul className="space-y-3">
                    {users.map((user) => (
                        <li key={user.id} className="rounded-card border border-line bg-surface shadow-card p-4 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-3">
                                <div>
                                    <p className="font-semibold text-ink">{user.display_name || user.username}</p>
                                    <p className="text-xs text-ink-muted">{user.username} · {roleLabel(user.role)} · {user.is_active ? l('statusActive') : l('statusInactive')}</p>
                                </div>
                                {user.role !== 'institute_admin' && (
                                    <div className="flex flex-wrap gap-2">
                                        <Button type="button" variant="secondary" size="sm"
                                            disabled={busy === `toggle-${user.id}`}
                                            onClick={() => { void toggleActive(user); }}>
                                            <Power className="h-4 w-4" />
                                            {user.is_active ? l('deactivate') : l('activate')}
                                        </Button>
                                        <Button type="button" variant="secondary" size="sm"
                                            onClick={() => { setResetId(resetId === user.id ? null : user.id); setResetPassword(''); }}>
                                            <KeyRound className="h-4 w-4" /> {l('resetTempTitle')}
                                        </Button>
                                    </div>
                                )}
                            </div>
                            {resetId === user.id && (
                                <div className="grid gap-3 border-t border-line pt-3 sm:grid-cols-[minmax(0,1fr)_auto_auto] sm:items-end">
                                    <Field label={l('resetTempTitle')} help={l('tempPasswordHint')}>
                                        <Input type="password" autoComplete="new-password" value={resetPassword}
                                            onChange={(event) => setResetPassword(event.target.value)} />
                                    </Field>
                                    <Button type="button" size="sm" disabled={busy === `reset-${user.id}`}
                                        onClick={() => { void resetTemporary(user); }}>
                                        {l('resetTempSubmit')}
                                    </Button>
                                    <Button type="button" size="sm" variant="secondary" disabled={busy === `link-${user.id}`}
                                        onClick={() => { void resetLink(user); }}>
                                        {l('resetLinkSubmit')}
                                    </Button>
                                </div>
                            )}
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}
