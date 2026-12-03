'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { ai4authLoginUrl, getIdentity, isInstituteAuth, isLocalAuth } from '@/lib/auth';
import { loginReturnPath } from '@/lib/auth-urls';
import { useI18n } from '@/lib/i18n-context';
import { instituteText, type InstituteTextKey } from '@/lib/i18n-institute-auth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Field, Input } from '@/components/ui/Field';

type LandingIdentity = {
    role?: string;
    is_admin?: boolean;
    must_change_password?: boolean;
    groups?: string[];
};

function landingFor(identity: LandingIdentity): string {
    if (identity.must_change_password) return '/cambia-password';
    if (identity.role === 'student' || identity.groups?.includes('studenti')) return '/profilo';
    if (identity.is_admin) return '/admin';
    return '/docente';
}

// Accesso all'app. In produzione resta il redirect ad ai4auth (comportamento
// invariato). Con il fornitore locale (guscio desktop) o d'istituto (server di
// scuola) non si esce mai da questo host.
export default function LoginPage() {
    const { t, lang } = useI18n();
    const l = (key: InstituteTextKey, vars?: Record<string, string | number>) => instituteText(lang, key, vars);
    const [localWithoutSession, setLocalWithoutSession] = useState(false);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        if (isInstituteAuth()) {
            let active = true;
            getIdentity()
                .then((identity) => {
                    if (active && identity?.authenticated) window.location.replace(landingFor(identity));
                })
                .catch(() => undefined);
            return () => { active = false; };
        }
        if (!isLocalAuth()) {
            window.location.replace(ai4authLoginUrl(loginReturnPath(window.location.search)));
            return;
        }
        let active = true;
        getIdentity()
            .then((identity) => {
                if (!active) return;
                if (identity?.authenticated) {
                    window.location.replace('/docente');
                    return;
                }
                setLocalWithoutSession(true);
            })
            .catch(() => { if (active) setLocalWithoutSession(true); });
        return () => { active = false; };
    }, []);

    const submit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        if (busy) return;
        setBusy(true);
        setError('');
        try {
            const response = await fetch('/api/institute-auth/login', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password }),
            });
            if (!response.ok) {
                if (response.status === 429) {
                    const seconds = Number(response.headers.get('Retry-After')) || 60;
                    setError(l('rateLimited', { seconds }));
                } else if (response.status === 401) {
                    setError(l('loginError'));
                } else {
                    setError(l('networkError'));
                }
                return;
            }
            const result = await response.json() as {
                role: string;
                is_admin: boolean;
                must_change_password: boolean;
            };
            setPassword('');
            window.location.replace(landingFor(result));
        } catch {
            setError(l('networkError'));
        } finally {
            setBusy(false);
        }
    };

    if (isInstituteAuth()) {
        return (
            <section className="page-narrow py-16">
                <Card className="p-8">
                    <h1 className="text-2xl font-semibold text-ink">{l('loginTitle')}</h1>
                    <p className="mt-2 text-sm leading-relaxed text-ink-muted">{l('loginSubtitle')}</p>
                    <form className="mt-6 space-y-4" onSubmit={submit}>
                        <Field label={l('usernameLabel')}>
                            <Input
                                autoComplete="username"
                                value={username}
                                onChange={(event) => setUsername(event.target.value)}
                                placeholder={l('usernamePlaceholder')}
                                required
                            />
                        </Field>
                        <Field label={l('passwordLabel')}>
                            <Input
                                type="password"
                                autoComplete="current-password"
                                value={password}
                                onChange={(event) => setPassword(event.target.value)}
                                required
                            />
                        </Field>
                        {error && <p className="text-sm text-danger" role="alert">{error}</p>}
                        <Button type="submit" disabled={busy} className="w-full">
                            {busy ? l('loginBusy') : l('loginSubmit')}
                        </Button>
                    </form>
                </Card>
            </section>
        );
    }

    if (!localWithoutSession) return null;

    return (
        <section className="page-narrow py-16">
            <Card className="p-8 text-center">
                <h1 className="text-2xl font-semibold text-ink">{t('localAuth.login.title')}</h1>
                <p className="mt-4 text-sm leading-relaxed text-ink-muted">{t('localAuth.login.body')}</p>
            </Card>
        </section>
    );
}
