'use client';

import { useEffect, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { fetchResearchAccess, isResearchPath, RESEARCH_HOME } from '@/lib/research-access';

// Istanza solo ricerca (RESEARCH_ONLY, counselorbot-test): ogni pagina fuori da
// /ricerca porta all'ingresso della ricerca. Altrove GET /research risponde
// `only: false` o 404 e non succede nulla.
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
        if (only && pathname && !isResearchPath(pathname)) router.replace(RESEARCH_HOME);
    }, [only, pathname, router]);

    return null;
}
