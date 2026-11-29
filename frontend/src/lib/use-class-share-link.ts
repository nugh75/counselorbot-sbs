'use client';

import { useEffect, useState } from 'react';
import { apiFetch } from '@/lib/auth';
import { resolveClassShareLink } from './class-share-link';

export interface ClassShareLinkState {
    loading: boolean;
    origin: string;
    tunnelRequired: boolean;
    webLink: string;
    missingTunnel: boolean;
}

export function useClassShareLink(groupId: number, code: string): ClassShareLinkState {
    const [state, setState] = useState<ClassShareLinkState>({
        loading: true, origin: '', tunnelRequired: false, webLink: '', missingTunnel: false,
    });

    useEffect(() => {
        let active = true;
        apiFetch(`/api/admin/groups/${groupId}/share-link`)
            .then(async res => {
                if (!res.ok) throw new Error('share link unavailable');
                return resolveClassShareLink(await res.json(), code, window.location.origin);
            })
            .then(values => {
                if (active) setState({ loading: false, ...values });
            })
            .catch(() => {
                if (active) {
                    setState({ loading: false, origin: '', tunnelRequired: false, webLink: '', missingTunnel: false });
                }
            });
        return () => { active = false; };
    }, [groupId, code]);

    return state;
}
