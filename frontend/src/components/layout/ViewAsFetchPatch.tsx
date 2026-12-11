'use client';

// Quando l'admin e' in anteprima ruolo, ogni chiamata /api porta l'header
// X-View-As con l'account demo: cosi' il backend scopa i dati per-utente a
// quell'account fittizio (non all'admin). L'install avviene al caricamento del
// modulo (non in useEffect) per precedere i fetch nei componenti.
import { getViewAsAccount, withViewAsHeaders } from '@/lib/auth';
import { playgroundHeaderValue } from '@/lib/research-playground';

let installed = false;

function installFetchPatch() {
    if (installed || typeof window === 'undefined') return;
    installed = true;
    const originalFetch = window.fetch.bind(window);
    window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
        try {
            const url = typeof input === 'string'
                ? input
                : input instanceof URL
                    ? input.toString()
                    : input.url;
            if (url.startsWith('/api') || url.includes('/api/')) {
                // Anche la configurazione della «Prova chat» (#1234), col suo segno attivo.
                if (getViewAsAccount() || playgroundHeaderValue()) {
                    const headers = withViewAsHeaders(init?.headers ?? (input instanceof Request ? input.headers : undefined));
                    return originalFetch(input, { ...init, headers });
                }
            }
        } catch {
            /* fall through to the original fetch */
        }
        return originalFetch(input, init);
    };
}

installFetchPatch();

export function ViewAsFetchPatch() {
    return null;
}
