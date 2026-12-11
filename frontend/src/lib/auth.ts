// Identità utente da ai4auth (forward-auth). Il backend legge gli header
// Remote-* iniettati da nginx ed espone /api/auth/me.
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { createAuthUrls } from './auth-urls.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { getRuntimeConfig } from './runtime-config.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { applyPlaygroundHeader } from './research-playground.ts';

export interface Identity {
    email: string;
    username: string;
    name: string;
    groups: string[];
    is_admin: boolean;
    is_researcher?: boolean;
    authenticated: boolean;
    auth_provider?: string;
    must_change_password?: boolean;
}

// --- Anteprima ruoli / profili di prova (view as): l'admin puo' usare uno dei
// profili di prova per vedere l'interfaccia degli altri ruoli e fare prove di
// interazione. L'override e' client-side (localStorage) e si applica solo se
// l'identita' reale e' admin; il backend accetta gli stessi username (allowlist)
// e attribuisce i dati/le interazioni al profilo di prova, che restano in DB.
// L'admin reale resta raggiungibile via getRealIdentity (gate /admin). ---
export type ViewAsRole = 'studente' | 'ricercatore' | 'docente';
const VIEW_AS_KEY = 'cb_view_as_user';

export interface ViewAsAccount {
    username: string;
    name: string;
    role: ViewAsRole;
    is_researcher: boolean;
    groups: string[];
}

// Profili di prova. Gli username devono combaciare con VIEW_AS_DEMO_ACCOUNTS
// nel backend (backend/auth.py).
export const VIEW_AS_ACCOUNTS: ViewAsAccount[] = [
    { username: 'studente.demo', name: 'Alice Bianchi', role: 'studente', is_researcher: false, groups: ['studenti'] },
    { username: 'studente.demo2', name: 'Marco Verdi', role: 'studente', is_researcher: false, groups: ['studenti'] },
    { username: 'studente.demo3', name: 'Sofia Romano', role: 'studente', is_researcher: false, groups: ['studenti'] },
    { username: 'ricercatore.demo', name: 'Dott. Ferrari', role: 'ricercatore', is_researcher: true, groups: ['researchers'] },
    { username: 'docente.demo', name: 'Prof.ssa Neri', role: 'docente', is_researcher: false, groups: ['docenti'] },
];

export function getViewAsAccount(): ViewAsAccount | null {
    if (typeof window === 'undefined') return null;
    let username = window.sessionStorage.getItem(VIEW_AS_KEY);

    if (!username) {
        const urlParams = new URLSearchParams(window.location.search);
        const viewAsParam = urlParams.get('view_as');
        if (viewAsParam && VIEW_AS_ACCOUNTS.some((account) => account.username === viewAsParam)) {
            window.sessionStorage.setItem(VIEW_AS_KEY, viewAsParam);
            username = viewAsParam;

            try {
                const newUrl = window.location.pathname + window.location.search.replace(/[?&]view_as=[^&]+/, '').replace(/^&/, '?').replace(/\?$/, '');
                window.history.replaceState({}, '', newUrl);
            } catch (e) {
                console.error('Failed to clean view_as query parameter', e);
            }
        }
    }

    return VIEW_AS_ACCOUNTS.find((account) => account.username === username) ?? null;
}

export function setViewAsUsername(username: string): void {
    if (typeof window !== 'undefined') window.sessionStorage.setItem(VIEW_AS_KEY, username);
}

export function clearViewAs(): void {
    if (typeof window !== 'undefined') window.sessionStorage.removeItem(VIEW_AS_KEY);
}

// Header della sessione di questa scheda: anteprima ruoli e, col segno della
// «Prova chat» attivo, la sua configurazione di prova (#1234). Ci passano
// apiFetch e la chat in streaming.
export function withViewAsHeaders(headers?: HeadersInit): Headers {
    const next = new Headers(headers);
    const account = getViewAsAccount();
    if (account) next.set('X-View-As', account.username);
    return applyPlaygroundHeader(next);
}

export function apiFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
    const headers = withViewAsHeaders(init.headers);
    if (typeof window !== 'undefined') {
        try { headers.set('X-CounselorBot-Language', window.localStorage?.getItem('cb_lang') || 'it'); }
        catch { headers.set('X-CounselorBot-Language', 'it'); }
    }
    return fetch(input, {
        ...init,
        headers,
    });
}

function applyViewAs(real: Identity, account: ViewAsAccount): Identity {
    return {
        ...real,
        username: account.username,
        name: account.name,
        email: `${account.username}@anteprima.local`,
        groups: [...account.groups],
        is_admin: false,
        is_researcher: account.is_researcher,
        authenticated: true,
    };
}

// Una sola richiesta a /auth/me per caricamento di pagina. La home ne aveva tre
// contemporanee — header, cancello della Bussola e pagina — e la barra in alto
// mostrava i suoi segnaposto a ogni cambio rotta. L'anteprima ruoli si applica
// sopra questo risultato e cambia pagina ricaricandola, quindi non la riguarda.
let identityRequest: Promise<Identity | null> | null = null;

// Identita' reale dal backend, senza applicare l'anteprima.
export async function getRealIdentity(): Promise<Identity | null> {
    if (identityRequest) return identityRequest;
    identityRequest = (async () => {
        const res = await fetch('/api/auth/me');
        if (!res.ok) return null;
        return await res.json() as Identity;
    })().catch(() => {
        // Un errore di rete non si tiene in cache: il tentativo dopo riprova.
        identityRequest = null;
        return null;
    });
    return identityRequest;
}

// Identita' effettiva usata dalla UI: applica il profilo di prova se l'utente
// reale e' admin. Un override residuo su un non-admin viene ignorato e pulito.
export async function getIdentity(): Promise<Identity | null> {
    const real = await getRealIdentity();
    if (!real) return null;
    const account = getViewAsAccount();
    if (!account) return real;
    if (real.is_admin) return applyViewAs(real, account);
    clearViewAs();
    return real;
}

// URL ai4auth e Console ai4educ (portale per tutti, manager per gli admin; il
// logout distrugge la sessione e il cookie di dominio). Calcolati a ogni uso
// dalla configurazione di avvio del server (F1-03), non fissati nel bundle.
export function getAuthUrls() {
    return createAuthUrls(getRuntimeConfig());
}

// Login ai4auth con ritorno alla pagina corrente (?rd=)
export function ai4authLoginUrl(returnPath: string = '/admin'): string {
    return getAuthUrls().login(returnPath, typeof window !== 'undefined' ? window.location.origin : undefined);
}

// Fornitore di identita' dell'installazione (F1-06): il guscio desktop passa
// COUNSELORBOT_AUTH_PROVIDER=local a Next, che lo pubblica in
// /runtime-config.js. Senza configurazione resta ai4auth, come in produzione.
export function isLocalAuth(): boolean {
    return getRuntimeConfig().authProvider === 'local';
}

// Fornitore d'istituto (#209): login con account e password sul server di scuola.
export function isInstituteAuth(): boolean {
    return getRuntimeConfig().authProvider === 'institute';
}

function usesInternalAuth(): boolean {
    return isLocalAuth() || isInstituteAuth();
}

// Destinazione del pulsante Accedi/Login. Con i fornitori interni non si esce
// mai da questo host: /login usa la sessione `cb_session`.
export function loginHref(returnPath: string = '/admin'): string {
    return usesInternalAuth() ? '/login' : ai4authLoginUrl(returnPath);
}

// Uscita: con i fornitori interni revoca la sessione sul backend e torna alla
// home; in produzione resta il logout ai4auth che distrugge il cookie di dominio.
export function logoutHref(): string {
    return usesInternalAuth() ? '/logout' : getAuthUrls().logoutUrl;
}
