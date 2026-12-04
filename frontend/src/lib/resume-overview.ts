'use client';

import { useEffect, useState } from 'react';
import { apiFetch } from './auth';

// Cards computed by the server for «Primi passi / Riprendi il filo». The same
// list decides the dynamic name: `started` is true once any tool has been used.
export interface ResumeOverviewItem {
    id: string;
    kind: string;
    title: string;
    status: string;
    due: string | null;
    href: string;
    detail?: string;
}

export interface ResumeOverview {
    started: boolean;
    items: ResumeOverviewItem[];
}

export async function fetchResumeOverview(): Promise<ResumeOverview> {
    const response = await apiFetch('/api/orientation/resume');
    if (!response.ok) throw new Error(`Resume API: ${response.status}`);
    const data: unknown = await response.json();
    const started = Boolean((data as ResumeOverview)?.started);
    const items = Array.isArray((data as ResumeOverview)?.items) ? (data as ResumeOverview).items : [];
    return { started, items };
}

export function useResumeOverview(enabled = true) {
    const [data, setData] = useState<ResumeOverview | null>(null);
    const [error, setError] = useState(false);
    useEffect(() => {
        if (!enabled) return;
        let active = true;
        fetchResumeOverview()
            .then((overview) => { if (active) { setData(overview); setError(false); } })
            .catch(() => { if (active) setError(true); });
        return () => { active = false; };
    }, [enabled]);
    return { data, loading: enabled && data === null && !error, error };
}

