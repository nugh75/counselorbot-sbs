'use client';

import { useCallback, useEffect, useId, useState, type FormEvent } from 'react';
import { Check, Copy, Mail, Send, X } from 'lucide-react';
import { Button, buttonClasses } from '@/components/ui/Button';
import { Input, Textarea } from '@/components/ui/Field';
import { RoleBadge } from '@/components/ui/RoleBadge';
import { apiFetch, getIdentity } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { guideUIText } from '@/lib/i18n-guide-ui';
import { fillTemplate, invitationMailto, parseEmails, type GroupInvitation } from '@/lib/class-invitations';

type TextKey = keyof typeof classSettingsTexts;

// Copy to clipboard with a short "copied" confirmation. #1090: mailto does not
// work for everyone, so the invitation text and the addresses can be copied.
function useClipboard() {
    const [copied, setCopied] = useState<string | null>(null);
    const copy = async (key: string, text: string) => {
        if (typeof navigator === 'undefined' || !navigator.clipboard) return;
        try {
            await navigator.clipboard.writeText(text);
            setCopied(key);
            setTimeout(() => setCopied(null), 1500);
        } catch {
            // A denied clipboard leaves the mailto and the visible text available.
        }
    };
    return { copied, copy };
}

// #836: the teacher adds students by email. Each student signs in or signs up
// through ai4auth with that email (own password) and is enrolled on arrival.
// #846: the message opens in the teacher's mail client and the invitation is
// marked as sent. One form accepts several addresses separated by comma,
// semicolon, space or line break, and opens one message with every recipient.
export function useClassInvitations(groupId: number, groupName: string, webLink: string, ownerUsername = '') {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const [invitations, setInvitations] = useState<GroupInvitation[]>([]);
    const [email, setEmail] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    // #1093: the invite names the teacher sending it; the class owner is the
    // fallback until the identity is loaded.
    const [teacherName, setTeacherName] = useState(ownerUsername);
    const base = `/api/admin/groups/${groupId}/invitations`;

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
            // The list stays as it was; actions report their own errors.
        }
    }, [base]);

    useEffect(() => {
        let active = true;
        apiFetch(base)
            .then(res => (res.ok ? res.json() : null))
            .then(data => { if (active && Array.isArray(data)) setInvitations(data); })
            .catch(() => undefined);
        return () => { active = false; };
    }, [base]);

    const subject = fillTemplate(l('invitationMailSubject'), { class_name: groupName });
    const body = (to: string | readonly string[]) => fillTemplate(l('invitationMailBody'), {
        class_name: groupName,
        teacher_name: teacherName,
        email: typeof to === 'string' ? to : to.join(', '),
        // #1084: an empty share link must never reach the invitation body.
        link: webLink || l('linkUnavailable'),
    });
    // #1092: one copyable text with the placeholders already filled.
    const message = (to: string | readonly string[]) => `${subject}\n\n${body(to)}`;
    const mailto = (to: string | readonly string[]) => invitationMailto(to, subject, body(to));

    const run = async (action: () => Promise<Response>, onOk?: (res: Response) => void | Promise<void>) => {
        setBusy(true);
        setError('');
        try {
            const res = await action();
            if (res.status === 409) setError(l('invitationDuplicate'));
            else if (!res.ok) setError(l('invitationError'));
            else await onOk?.(res);
            await load();
        } catch {
            setError(l('invitationError'));
        } finally {
            setBusy(false);
        }
    };

    const add = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const addresses = parseEmails(email);
        if (busy || addresses.length === 0) return;
        void (async () => {
            setBusy(true);
            setError('');
            const created: GroupInvitation[] = [];
            try {
                for (const address of addresses) {
                    const res = await apiFetch(base, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ email: address }),
                    });
                    if (res.status === 409) setError(l('invitationDuplicate'));
                    else if (!res.ok) setError(l('invitationError'));
                    else created.push(await res.json());
                }
                setEmail('');
                if (!webLink) return; // no web link: the teacher sends it from the pending list
                if (created.length === 0) return;
                window.location.assign(mailto(created.map(invitation => invitation.email)));
                for (const invitation of created) {
                    await apiFetch(`${base}/${invitation.id}/sent`, { method: 'POST' });
                }
                await load();
            } catch {
                setError(l('invitationError'));
            } finally {
                setBusy(false);
            }
        })();
    };

    return { invitations, email, setEmail, busy, error, base, add, run, mailto, subject, body, message, teacherName };
}

type ClassInvitations = ReturnType<typeof useClassInvitations>;

export function ClassAddStudent({ groupId, state }: { groupId: number; state: ClassInvitations }) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const { email, setEmail, busy, error, add, message } = state;
    const { copied, copy } = useClipboard();
    // #1092/#1093: the template shows the filled class and teacher as the
    // teacher types the recipients; a leftover {email} is still a placeholder.
    const typed = parseEmails(email);
    const preview = message(typed.length > 0 ? typed : '{email}');
    return (
        <div className="space-y-3">
            <div>
                <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
                    <Mail className="h-4 w-4 text-link" aria-hidden />
                    {l('addStudentByEmail')}
                </h3>
                <p className="mt-1 text-xs text-ink-muted">{l('addStudentEmailHint')}</p>
            </div>
            <form onSubmit={add} className="flex flex-col gap-2 sm:flex-row sm:items-start">
                <label htmlFor={`invite-email-${groupId}`} className="sr-only">{l('studentEmail')}</label>
                <Textarea
                    id={`invite-email-${groupId}`}
                    rows={2}
                    required
                    value={email}
                    onChange={event => setEmail(event.target.value)}
                    placeholder={l('inviteEmailsPlaceholder')}
                    className="flex-1"
                />
                <Button type="submit" variant="secondary" disabled={busy} className="shrink-0">
                    {l('inviteAction')}
                </Button>
            </form>
            {error && <p role="alert" className="text-xs text-warning">{error}</p>}
            <details className="rounded-control border border-line">
                <summary className="cursor-pointer px-3 py-2 text-xs font-semibold text-ink-body">
                    {l('invitationTemplateTitle')}
                </summary>
                <div className="space-y-2 border-t border-line p-3">
                    <p className="text-xs text-ink-muted">{l('invitationTemplateHint')}</p>
                    <Textarea
                        readOnly
                        rows={4}
                        value={preview}
                        aria-label={l('invitationTemplateTitle')}
                        className="bg-surface-sunken font-mono text-xs"
                    />
                    <Button type="button" variant="secondary" onClick={() => void copy('template', preview)}>
                        {copied === 'template' ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                        {copied === 'template' ? l('copied') : l('copyInvitation')}
                    </Button>
                </div>
            </details>
        </div>
    );
}

/** Pending invitations as a compact ruled list, for the People column in the overview. */
export function ClassPendingInvitationsInline({ webLink, state, showHeading = true }: { webLink: string; state: ClassInvitations; showHeading?: boolean }) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const { invitations, busy, base, run, mailto, message } = state;
    const { copied, copy } = useClipboard();
    const addressesId = useId();
    const addresses = invitations.map(invitation => invitation.email).join(', ');
    return (
        <div className="space-y-2">
            {showHeading && <h3 className="text-sm font-semibold text-ink">
                {fillTemplate(l('pendingInvitationsCount'), { count: String(invitations.length) })}
            </h3>}
            {invitations.length === 0 ? (
                <p className="text-xs text-ink-muted">{l('noPendingInvitations')}</p>
            ) : (
                <>
                    {/* #1090: the addresses in a text field with a copy button,
                        beside the mailto link that stays available. */}
                    <div className="space-y-1">
                        <label htmlFor={addressesId} className="block text-xs font-semibold text-ink-body">
                            {l('pendingAddresses')}
                        </label>
                        <div className="flex flex-col gap-2 sm:flex-row">
                            <Input
                                id={addressesId}
                                readOnly
                                value={addresses}
                                className="flex-1 bg-surface-sunken font-mono text-xs"
                            />
                            <Button
                                type="button"
                                variant="secondary"
                                onClick={() => void copy('addresses', addresses)}
                                className="shrink-0"
                            >
                                {copied === 'addresses' ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                                {copied === 'addresses' ? l('copied') : l('copyAddresses')}
                            </Button>
                        </div>
                    </div>
                    <ul className="divide-y divide-line border-y border-line">
                        {invitations.map(invitation => (
                            <li key={invitation.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                                <div className="min-w-0">
                                    <p className="truncate text-sm text-ink">{invitation.email}</p>
                                    <p className="text-xs text-ink-muted">
                                        {invitation.sent_at
                                            ? `${l('invitationSent')} ${new Date(invitation.sent_at).toLocaleDateString(lang)}`
                                            : l('invitationNotSent')}
                                    </p>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    {webLink && (
                                        <a
                                            href={mailto(invitation.email)}
                                            onClick={() => void run(() => apiFetch(`${base}/${invitation.id}/sent`, { method: 'POST' }))}
                                            className={buttonClasses('secondary')}
                                        >
                                            <Send className="h-3.5 w-3.5" aria-hidden />
                                            {invitation.sent_at ? l('resendInvitation') : l('sendInvitation')}
                                        </a>
                                    )}
                                    <Button
                                        type="button"
                                        variant="secondary"
                                        onClick={() => void copy(`row-${invitation.id}`, message(invitation.email))}
                                    >
                                        {copied === `row-${invitation.id}` ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                                        {copied === `row-${invitation.id}` ? l('copied') : l('copyInvitation')}
                                    </Button>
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
                </>
            )}
        </div>
    );
}

export function ClassPendingInvitations({ webLink, state }: { webLink: string; state: ClassInvitations }) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    return (
        <section aria-labelledby="class-pending-invitations-heading" className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 border-b border-line-strong pb-2">
                <h2 id="class-pending-invitations-heading" className="flex items-center gap-2 text-lg font-semibold text-ink">
                    <Send className="h-5 w-5 text-link" aria-hidden />
                    {l('pendingInvitations')}
                </h2>
                <RoleBadge role="teacher">{guideUIText(lang, 'teacher')}</RoleBadge>
            </div>
            <ClassPendingInvitationsInline webLink={webLink} state={state} showHeading={false} />
        </section>
    );
}
