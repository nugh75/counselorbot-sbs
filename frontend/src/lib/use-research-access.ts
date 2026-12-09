'use client';

import { useEffect, useState } from 'react';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { fetchResearchAccess, type ResearchAccess } from './research-access.ts';

// Sezioni «Ricerca» di chi è autenticato; `null` per ospiti, 404 ed errori.
export function useResearchAccess(authenticated: boolean): ResearchAccess | null {
    const [access, setAccess] = useState<ResearchAccess | null>(null);
    useEffect(() => {
        if (!authenticated) return;
        let active = true;
        fetchResearchAccess().then((result) => { if (active) setAccess(result); });
        return () => { active = false; };
    }, [authenticated]);
    return authenticated ? access : null;
}
