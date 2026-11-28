'use client';

import { useEffect } from 'react';
import { getAuthUrls, isInstituteAuth, isLocalAuth } from '@/lib/auth';

// Uscita dall'app. Con i fornitori interni revoca la sessione `cb_session` sul
// backend e torna alla home; in produzione resta il logout ai4auth, che
// distrugge il cookie di dominio.
export default function LogoutPage() {
    useEffect(() => {
        const endpoint = isInstituteAuth()
            ? '/api/institute-auth/logout'
            : isLocalAuth() ? '/api/local-auth/logout' : null;
        if (!endpoint) {
            window.location.replace(getAuthUrls().logoutUrl);
            return;
        }
        void fetch(endpoint, { method: 'POST', credentials: 'same-origin' })
            .catch(() => undefined)
            .finally(() => window.location.replace('/'));
    }, []);
    return null;
}
