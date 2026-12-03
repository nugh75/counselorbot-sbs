'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { Check, Copy, KeyRound, LogIn, ShieldCheck, UserRoundCheck } from 'lucide-react';
import { Button, Spinner } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { Card } from '@/components/ui/Card';
import { Field, Input } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { apiFetch, getIdentity } from '@/lib/auth';
import { fetchAccountPreferences } from '@/lib/account-preferences';
import { saveClassView } from '@/lib/class-view';
import { isFirstAccess, resolveAccessDestination } from '@/lib/first-access';
import { useI18n } from '@/lib/i18n-context';
import { localPairingText, type LocalPairingTextKey } from '@/lib/i18n-local-pairing';
import { formatPersonalCode, type PairedStudent, type RecoveredStudent } from '@/lib/local-pairing';
import { useClientValue } from '@/lib/use-client-value';

type SessionResult = {
    pseudonym: string;
    status: 'active' | 'pending';
    personalCode?: string;
    groupId?: number;
};

export default function JoinPage() {
    const router = useRouter();
    const { lang } = useI18n();
    const l = (key: LocalPairingTextKey, vars?: Record<string, string | number>) => localPairingText(lang, key, vars);
    const [classKey, setClassKey] = useState('');
    const [keyFromLink, setKeyFromLink] = useState(false);
    const [pseudonym, setPseudonym] = useState('');
    const [deviceLabel, setDeviceLabel] = useState('');
    const [personalCode, setPersonalCode] = useState('');
    const [busy, setBusy] = useState<'pair' | 'recover' | null>(null);
    const [error, setError] = useState('');
    const [result, setResult] = useState<SessionResult | null>(null);
    const [codeSaved, setCodeSaved] = useState(false);
    const [copied, setCopied] = useState(false);

    const entryKey = useClientValue(() => new URLSearchParams(window.location.hash.slice(1)).get('k') ?? '', null);
    const [entryApplied, setEntryApplied] = useState(false);
    if (!entryApplied && entryKey !== null) {
        setEntryApplied(true);
        if (entryKey) {
            setClassKey(entryKey);
            setKeyFromLink(true);
        }
    }

    useEffect(() => {
        let current = true;
        if (new URLSearchParams(window.location.hash.slice(1)).get('k')) {
            // La chiave resta nel frammento e non deve finire nella cronologia del browser.
            window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`);
        }
        void apiFetch('/api/auth/me').then(async response => {
            if (!response.ok) return;
            const identity = await response.json() as {
                authenticated?: boolean;
                auth_provider?: string;
                groups?: string[];
                name?: string;
            };
            if (current && identity.authenticated && identity.auth_provider === 'local' && identity.groups?.includes('studenti')) {
                setResult({ pseudonym: identity.name || '', status: 'active' });
            }
        }).catch(() => {
            // L'accesso resta disponibile anche se il controllo della sessione fallisce.
        });
        return () => { current = false; };
    }, []);

    const responseError = async (response: Response, recovery: boolean) => {
        if (response.status === 429) {
            const seconds = Number(response.headers.get('Retry-After')) || 60;
            return l('rateLimited', { seconds });
        }
        if (response.status === 400) return l('invalidPayload');
        if (response.status === 401) return l(recovery ? 'invalidPersonalCode' : 'invalidClassCode');
        return l('networkError');
    };

    const handlePair = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
        setBusy('pair');
        setError('');
        try {
            const response = await apiFetch('/api/local-auth/pair', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    key: classKey,
                    pseudonym,
                    device_label: deviceLabel.trim() || undefined,
                }),
            });
            if (!response.ok) {
                setError(await responseError(response, false));
                return;
            }
            const student = await response.json() as PairedStudent;
            setResult({
                pseudonym: student.pseudonym,
                status: student.status,
                personalCode: student.personal_code,
                groupId: student.group_id,
            });
            setClassKey('');
            setPersonalCode('');
        } catch {
            setError(l('networkError'));
        } finally {
            setBusy(null);
        }
    };

    const handleRecover = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
        setBusy('recover');
        setError('');
        try {
            const response = await apiFetch('/api/local-auth/recover', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ personal_code: personalCode, device_label: deviceLabel.trim() || undefined }),
            });
            if (!response.ok) {
                setError(await responseError(response, true));
                return;
            }
            const student = await response.json() as RecoveredStudent;
            let status: SessionResult['status'] = 'active';
            const identityResponse = await apiFetch('/api/auth/me').catch(() => null);
            if (identityResponse?.ok) {
                const identity = await identityResponse.json() as { authenticated?: boolean };
                if (!identity.authenticated) status = 'pending';
            }
            setResult({ pseudonym: student.pseudonym, status });
            setPersonalCode('');
        } catch {
            setError(l('networkError'));
        } finally {
            setBusy(null);
        }
    };

    const copyCode = async () => {
        if (!result?.personalCode || !navigator.clipboard) return;
        try {
            await navigator.clipboard.writeText(formatPersonalCode(result.personalCode));
            setCopied(true);
            window.setTimeout(() => setCopied(false), 1500);
        } catch {
            // Il campo resta selezionabile anche senza permesso degli appunti.
        }
    };

    // Al primo accesso lo studente appena abbinato arriva alla vista della sua
    // classe (#1095); gli accessi successivi tornano all'area del ruolo.
    const continueToArea = async () => {
        if (!result) return;
        if (result.groupId != null) {
            try {
                const [prefs, identity] = await Promise.all([fetchAccountPreferences(), getIdentity()]);
                if (identity?.authenticated && isFirstAccess(prefs)) {
                    const destination = resolveAccessDestination(identity, {
                        firstAccess: true,
                        joinedClassId: result.groupId,
                    });
                    if (destination.classView != null) await saveClassView(destination.classView);
                    router.replace(destination.href);
                    return;
                }
            } catch {
                // Senza la vista di classe resta la destinazione per ruolo.
            }
        }
        router.replace('/');
    };

    if (result) {
        const active = result.status === 'active';
        return (
            <main id="contenuto" className="page-narrow space-y-6 py-8">
                <PageHeader
                    title={l(active ? 'activeTitle' : 'pendingTitle')}
                    icon={active
                        ? <UserRoundCheck className="h-7 w-7 text-link" aria-hidden />
                        : <ShieldCheck className="h-7 w-7 text-warning" aria-hidden />}
                />
                <Callout variant={active ? 'success' : 'warning'} title={l(active ? 'activeTitle' : 'pendingTitle')}>
                    {l(active ? 'activeBody' : 'pendingBody', { pseudonym: result.pseudonym })}
                </Callout>
                {result.personalCode && (
                    <Card>
                        <section aria-labelledby="personal-code-heading" className="space-y-4">
                            <div>
                                <h2 id="personal-code-heading" className="text-lg font-semibold text-ink">{l('personalCodeTitle')}</h2>
                                <p className="mt-1 text-sm text-ink-muted">{l('personalCodeHint')}</p>
                            </div>
                            <div className="flex flex-col gap-2 sm:flex-row">
                                <label htmlFor="paired-personal-code" className="sr-only">{l('personalCodeLabel')}</label>
                                <Input
                                    id="paired-personal-code"
                                    readOnly
                                    value={formatPersonalCode(result.personalCode)}
                                    onFocus={event => event.target.select()}
                                    className="min-w-0 flex-1 border-brand-line bg-brand-soft text-center font-mono text-xl font-semibold text-link"
                                />
                                <Button type="button" variant="secondary" onClick={() => void copyCode()}>
                                    {copied ? <Check className="h-4 w-4" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />}
                                    {l(copied ? 'copied' : 'copy')}
                                </Button>
                            </div>
                            <label className="flex min-h-control items-center gap-4 text-sm text-ink-body">
                                <input
                                    type="checkbox"
                                    checked={codeSaved}
                                    onChange={event => setCodeSaved(event.target.checked)}
                                    className="h-4 w-4 rounded-xs border-line-strong text-link"
                                />
                                {l('savedCode')}
                            </label>
                        </section>
                    </Card>
                )}
                <Button
                    type="button"
                    variant="accent"
                    disabled={Boolean(result.personalCode) && !codeSaved}
                    onClick={() => { if (active) void continueToArea(); else window.location.reload(); }}
                >
                    {l(active ? 'continue' : 'refresh')}
                </Button>
            </main>
        );
    }

    return (
        <main id="contenuto" className="page-narrow space-y-6 py-8">
            <PageHeader
                title={l('pageTitle')}
                subtitle={l('pageSubtitle')}
                icon={<KeyRound className="h-7 w-7 text-link" aria-hidden />}
            />
            {!keyFromLink && <Callout variant="info">{l('missingKey')}</Callout>}
            {error && <Callout variant="danger">{error}</Callout>}

            <Card>
                <form onSubmit={event => void handlePair(event)} className="space-y-4" aria-labelledby="pair-heading">
                    <div>
                        <h2 id="pair-heading" className="text-lg font-semibold text-ink">{l('pairTitle')}</h2>
                        <p className="mt-1 text-sm text-ink-muted">{l('pairHint')}</p>
                    </div>
                    <Field label={l('classKeyLabel')}>
                        <Input
                            id="class-pairing-key"
                            required
                            maxLength={128}
                            value={classKey}
                            onChange={event => setClassKey(event.target.value)}
                            placeholder={l('classKeyPlaceholder')}
                            autoComplete="off"
                            spellCheck={false}
                            aria-describedby={keyFromLink ? 'class-key-origin' : undefined}
                            className="font-mono"
                        />
                    </Field>
                    {keyFromLink && <p id="class-key-origin" className="text-xs text-ink-muted">{l('keyFromLink')}</p>}
                    <Field label={l('pseudonymLabel')}>
                        <Input
                            id="pair-pseudonym"
                            required
                            maxLength={40}
                            value={pseudonym}
                            onChange={event => setPseudonym(event.target.value)}
                            placeholder={l('pseudonymPlaceholder')}
                            autoComplete="off"
                            className="text-base"
                        />
                    </Field>
                    <Field label={l('deviceLabel')}>
                        <Input
                            id="pair-device-label"
                            maxLength={80}
                            value={deviceLabel}
                            onChange={event => setDeviceLabel(event.target.value)}
                            placeholder={l('devicePlaceholder')}
                            autoComplete="off"
                            className="text-base"
                        />
                    </Field>
                    <Button type="submit" variant="accent" disabled={busy !== null || !classKey.trim() || !pseudonym.trim()}>
                        {busy === 'pair' ? <Spinner className="h-4 w-4" aria-hidden /> : <LogIn className="h-4 w-4" aria-hidden />}
                        {l(busy === 'pair' ? 'pairBusy' : 'pairSubmit')}
                    </Button>
                </form>
            </Card>

            <Card>
                <form onSubmit={event => void handleRecover(event)} className="space-y-4" aria-labelledby="recover-heading">
                    <div>
                        <h2 id="recover-heading" className="text-lg font-semibold text-ink">{l('recoverTitle')}</h2>
                        <p className="mt-1 text-sm text-ink-muted">{l('recoverHint')}</p>
                    </div>
                    <Field label={l('personalCodeLabel')}>
                        <Input
                            id="recovery-personal-code"
                            required
                            maxLength={64}
                            value={personalCode}
                            onChange={event => setPersonalCode(event.target.value)}
                            placeholder={l('personalCodePlaceholder')}
                            autoComplete="off"
                            autoCapitalize="characters"
                            spellCheck={false}
                            className="font-mono text-lg"
                        />
                    </Field>
                    <Button type="submit" variant="secondary" disabled={busy !== null || !personalCode.trim()}>
                        {busy === 'recover' && <Spinner className="h-4 w-4" aria-hidden />}
                        {l(busy === 'recover' ? 'recoverBusy' : 'recoverSubmit')}
                    </Button>
                </form>
            </Card>
        </main>
    );
}
