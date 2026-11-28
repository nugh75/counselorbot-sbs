'use client';

import { useState, type FormEvent } from 'react';
import Link from 'next/link';
import { useI18n } from '@/lib/i18n-context';
import { instituteText, type InstituteTextKey } from '@/lib/i18n-institute-auth';
import { useClientValue } from '@/lib/use-client-value';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Field, Input } from '@/components/ui/Field';

const MIN_PASSWORD = 8;

// Riscatto del link monouso generato dall'admin d'istituto. Il token viaggia
// nel frammento (#t=), quindi non arriva ai log del proxy né a quelli backend.
export default function ResetPasswordPage() {
    const { lang } = useI18n();
    const l = (key: InstituteTextKey, vars?: Record<string, string | number>) => instituteText(lang, key, vars);
    const token = useClientValue(() => new URLSearchParams(window.location.hash.slice(1)).get('t') ?? '', null);
    const [next, setNext] = useState('');
    const [confirm, setConfirm] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [done, setDone] = useState(false);

    const submit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
        if (!token) {
            setError(l('resetMissingToken'));
            return;
        }
        if (next !== confirm) {
            setError(l('passwordMismatch'));
            return;
        }
        if (next.length < MIN_PASSWORD) {
            setError(l('passwordTooShort', { min: MIN_PASSWORD }));
            return;
        }
        setBusy(true);
        setError('');
        try {
            const response = await fetch('/api/institute-auth/reset', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ token, new_password: next }),
            });
            if (!response.ok) {
                setError(l('resetInvalidToken'));
                return;
            }
            window.history.replaceState(null, '', window.location.pathname);
            setDone(true);
        } catch {
            setError(l('networkError'));
        } finally {
            setBusy(false);
        }
    };

    return (
        <section className="page-narrow py-16">
            <Card className="p-8">
                <h1 className="text-2xl font-semibold text-ink">{l('resetTitle')}</h1>
                <p className="mt-2 text-sm leading-relaxed text-ink-muted">{l('resetSubtitle')}</p>
                {done ? (
                    <div className="mt-6 space-y-4">
                        <p className="text-sm text-success">{l('resetSuccess')}</p>
                        <Link href="/login" className="text-sm font-semibold text-link">{l('backToLogin')}</Link>
                    </div>
                ) : (
                    <form className="mt-6 space-y-4" onSubmit={submit}>
                        <Field label={l('newPasswordLabel')}>
                            <Input type="password" autoComplete="new-password" value={next}
                                onChange={(event) => setNext(event.target.value)} required />
                        </Field>
                        <Field label={l('confirmPasswordLabel')}>
                            <Input type="password" autoComplete="new-password" value={confirm}
                                onChange={(event) => setConfirm(event.target.value)} required />
                        </Field>
                        {error && <p className="text-sm text-danger" role="alert">{error}</p>}
                        <Button type="submit" disabled={busy || !token} className="w-full">
                            {busy ? l('resetBusy') : l('resetSubmit')}
                        </Button>
                        <Link href="/login" className="block text-sm font-semibold text-link">{l('backToLogin')}</Link>
                    </form>
                )}
            </Card>
        </section>
    );
}
