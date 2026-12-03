'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Check, UserPlus, X } from 'lucide-react';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Callout } from '@/components/ui/Callout';
import { Input } from '@/components/ui/Field';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { parseMyAccessRequests, parsePendingAccessRequests, type MyAccessRequest, type PendingAccessRequest } from '@/lib/class-access-requests';

type TextKey = keyof typeof classSettingsTexts;

function statusLabel(l: (key: TextKey) => string, status: MyAccessRequest['status']): string {
    if (status === 'approved') return l('accessRequestApproved');
    if (status === 'rejected') return l('accessRequestRejected');
    return l('accessRequestPending');
}

// #1086: a teacher pastes a class code or link and asks the owner for access.
// The outcome stays here, in the Teacher area, without sending email.
export function ClassAccessRequestsPanel() {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const [code, setCode] = useState('');
    const [requests, setRequests] = useState<MyAccessRequest[]>([]);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [notice, setNotice] = useState<'' | 'sent' | 'conflict' | 'invalid' | 'error'>('');

    const load = useCallback(async () => {
        try {
            const res = await apiFetch('/api/teacher/group-access-requests');
            if (res.ok) setRequests(parseMyAccessRequests(await res.json()));
        } catch {
            // The form still works; the list reports its own failure below.
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { void Promise.resolve().then(load); }, [load]);

    const submit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy || !code.trim()) return;
        setBusy(true);
        setNotice('');
        try {
            const res = await apiFetch('/api/teacher/group-access-requests', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code: code.trim() }),
            });
            if (res.status === 404) { setNotice('invalid'); return; }
            if (res.status === 409) { setNotice('conflict'); return; }
            if (!res.ok) { setNotice('error'); return; }
            setCode('');
            setNotice('sent');
            await load();
        } catch {
            setNotice('error');
        } finally {
            setBusy(false);
        }
    };

    return <Card variant="flat">
        <section aria-labelledby="class-access-request-heading" className="space-y-4">
            <div>
                <h2 id="class-access-request-heading" className="flex items-center gap-2 text-lg font-semibold text-ink">
                    <UserPlus className="h-5 w-5 text-link" aria-hidden />
                    {l('accessRequestTitle')}
                </h2>
                <p className="mt-1 text-sm text-ink-muted">{l('accessRequestHint')}</p>
            </div>
            <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row sm:items-start">
                <label htmlFor="class-access-request-code" className="sr-only">{l('accessRequestPlaceholder')}</label>
                <Input id="class-access-request-code" value={code} onChange={event => setCode(event.target.value)}
                    placeholder={l('accessRequestPlaceholder')} className="flex-1 font-mono text-sm" />
                <Button type="submit" variant="secondary" disabled={busy || !code.trim()} className="shrink-0">
                    {l('accessRequestSubmit')}
                </Button>
            </form>
            {notice && <p role="alert" className={notice === 'sent' ? 'text-sm font-semibold text-success' : 'text-sm font-semibold text-danger'}>
                {notice === 'sent' ? l('accessRequestSent') : notice === 'conflict' ? l('accessRequestConflict')
                    : notice === 'invalid' ? l('accessRequestInvalid') : l('accessRequestError')}
            </p>}
            <div className="space-y-2 border-t border-line pt-4">
                <h3 className="text-sm font-semibold text-ink">{l('accessRequestsTitle')}</h3>
                {loading ? null : requests.length === 0 ? <p className="text-xs text-ink-muted">{l('accessRequestsEmpty')}</p> : (
                    <ul className="divide-y divide-line border-y border-line">
                        {requests.map(request => <li key={request.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                            <span className="min-w-0">
                                <span className="block truncate text-sm font-semibold text-ink">{request.group_name}</span>
                                {request.decided_at && request.decided_by && <span className="block truncate text-xs text-ink-muted">
                                    {request.decided_by} · {new Date(request.decided_at).toLocaleDateString(lang)}
                                </span>}
                            </span>
                            <StatusBadge tone={request.status === 'approved' ? 'success' : request.status === 'rejected' ? 'danger' : 'warning'}>
                                {statusLabel(l, request.status)}
                            </StatusBadge>
                        </li>)}
                    </ul>
                )}
            </div>
        </section>
    </Card>;
}

// Owner/admin side: pending requests inside the class People section.
export function ClassPendingAccessRequests({ groupId, onChanged }: { groupId: number; onChanged?: () => void }) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const [requests, setRequests] = useState<PendingAccessRequest[]>([]);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState(false);

    const load = useCallback(async () => {
        try {
            const res = await apiFetch(`/api/admin/groups/${groupId}/access-requests`);
            if (res.ok) setRequests(parsePendingAccessRequests(await res.json()));
        } catch {
            // Keep the previous list; actions report their own failure.
        }
    }, [groupId]);

    useEffect(() => { void Promise.resolve().then(load); }, [load]);

    const decide = async (id: number, action: 'approve' | 'reject') => {
        setBusy(true);
        setError(false);
        try {
            const res = await apiFetch(`/api/admin/groups/${groupId}/access-requests/${id}/${action}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ role: 'co_teacher' }),
            });
            if (!res.ok) throw new Error('decision failed');
            await load();
            onChanged?.();
        } catch {
            setError(true);
        } finally {
            setBusy(false);
        }
    };

    return <div className="space-y-2 border-t border-line pt-4">
        <h4 className="text-sm font-semibold text-ink">{l('accessRequestsPendingTitle')}</h4>
        {requests.length === 0 ? <p className="text-xs text-ink-muted">{l('accessRequestsPendingEmpty')}</p> : (
            <ul className="divide-y divide-line border-y border-line">
                {requests.map(request => <li key={request.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                    <span className="min-w-0">
                        <span className="block truncate text-sm font-semibold text-ink">{request.requester_display_name || request.requester_username}</span>
                        <span className="block truncate font-mono text-xs text-ink-muted">@{request.requester_username}{request.requester_email ? ` · ${request.requester_email}` : ''}</span>
                    </span>
                    <span className="flex flex-wrap gap-2">
                        <Button type="button" variant="secondary" disabled={busy} onClick={() => void decide(request.id, 'approve')}>
                            <Check className="h-3.5 w-3.5" aria-hidden />
                            {l('accessApprove')}
                        </Button>
                        <Button type="button" variant="ghost" disabled={busy} onClick={() => void decide(request.id, 'reject')}>
                            <X className="h-3.5 w-3.5" aria-hidden />
                            {l('accessReject')}
                        </Button>
                    </span>
                </li>)}
            </ul>
        )}
        {error && <Callout variant="danger">{l('accessDecisionError')}</Callout>}
    </div>;
}
