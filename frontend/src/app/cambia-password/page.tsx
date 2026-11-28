'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { getIdentity, type Identity } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { instituteText, type InstituteTextKey } from '@/lib/i18n-institute-auth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Field, Input } from '@/components/ui/Field';

const MIN_PASSWORD = 8;

function destination(identity: Identity | null): string {
    if (identity?.is_admin) return '/admin';
    if (identity?.groups?.includes('studenti')) return '/profilo';
    return '/docente';
}

// Cambio password dell'account d'istituto: obbligatorio quando la password è
// temporanea (reset dell'admin), disponibile anche su iniziativa personale.
export default function ChangePasswordPage() {
    const { lang } = useI18n();
    const l = (key: InstituteTextKey, vars?: Record<string, string | number>) => instituteText(lang, key, vars);
    const [identity, setIdentity] = useState<Identity | null>(null);
    const [current, setCurrent] = useState('');
    const [next, setNext] = useState('');
    const [confirm, setConfirm] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        getIdentity().then((value) => {
            if (!value?.authenticated) {
                window.location.replace('/login');
                return;
            }
            setIdentity(value);
        }).catch(() => window.location.replace('/login'));
    }, []);

    const submit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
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
            const response = await fetch('/api/institute-auth/change-password', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ current_password: current, new_password: next }),
            });
            if (!response.ok) {
                setError(l('changeError'));
                return;
            }
            window.location.replace(destination(identity));
        } catch {
            setError(l('networkError'));
        } finally {
            setBusy(false);
        }
    };

    return (
        <section className="page-narrow py-16">
            <Card className="p-8">
                <h1 className="text-2xl font-semibold text-ink">{l('changeTitle')}</h1>
                <p className="mt-2 text-sm leading-relaxed text-ink-muted">{l('changeSubtitle')}</p>
                <form className="mt-6 space-y-4" onSubmit={submit}>
                    <Field label={l('currentPasswordLabel')}>
                        <Input type="password" autoComplete="current-password" value={current}
                            onChange={(event) => setCurrent(event.target.value)} required />
                    </Field>
                    <Field label={l('newPasswordLabel')}>
                        <Input type="password" autoComplete="new-password" value={next}
                            onChange={(event) => setNext(event.target.value)} required />
                    </Field>
                    <Field label={l('confirmPasswordLabel')}>
                        <Input type="password" autoComplete="new-password" value={confirm}
                            onChange={(event) => setConfirm(event.target.value)} required />
                    </Field>
                    {error && <p className="text-sm text-danger" role="alert">{error}</p>}
                    <Button type="submit" disabled={busy} className="w-full">
                        {busy ? l('changeBusy') : l('changeSubmit')}
                    </Button>
                </form>
            </Card>
        </section>
    );
}
