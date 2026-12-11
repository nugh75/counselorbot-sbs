'use client';

import { useEffect, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { fetchResearchAccess, playgroundActive, RESEARCH_PLAYGROUND, isResearchPath, researchOnlyTarget, setPlaygroundActive } from '@/lib/research-access';

// Istanza solo ricerca (RESEARCH_ONLY, counselorbot-test): ogni pagina fuori da
// /ricerca porta all'ingresso della ricerca. Altrove GET /research risponde
// `only: false` o 404 e non succede nulla. Eccezione: la «Prova chat»
// (/ricerca/prova) lascia aperta la chat dell'app finché si resta nel suo giro.
export function ResearchOnlyRedirect() {
    const pathname = usePathname();
    const router = useRouter();
    const [only, setOnly] = useState(false);

    useEffect(() => {
        let active = true;
        fetchResearchAccess().then((access) => { if (active) setOnly(Boolean(access?.only)); });
        return () => { active = false; };
    }, []);

    useEffect(() => {
        if (!only || !pathname) return;
        // Tornare a un'altra pagina «Ricerca» chiude il giro della prova.
        if (isResearchPath(pathname) && pathname !== RESEARCH_PLAYGROUND) setPlaygroundActive(false);
        const target = researchOnlyTarget(pathname, playgroundActive());
        if (target) router.replace(target);
    }, [only, pathname, router]);

    return null;
}
