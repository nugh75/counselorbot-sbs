'use client';

import { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '@/lib/auth';
import { fallbackClassShareLink, resolveClassShareLink } from './class-share-link';

export interface ClassShareLinkState {
    loading: boolean;
    origin: string;
    tunnelRequired: boolean;
    webLink: string;
    missingTunnel: boolean;
    error: boolean;
    reload: () => void;
}

export function useClassShareLink(groupId: number, code: string): ClassShareLinkState {
    const [attempt, setAttempt] = useState(0);
    const [state, setState] = useState<Omit<ClassShareLinkState, 'reload'>>({
        loading: true, origin: '', tunnelRequired: false, webLink: '', missingTunnel: false, error: false,
    });
    const reload = useCallback(() => {
        setState((previous) => ({ ...previous, loading: true, error: false }));
        setAttempt((value) => value + 1);
    }, []);

    useEffect(() => {
        let active = true;
        apiFetch(`/api/admin/groups/${groupId}/share-link`)
            .then(async res => {
                if (!res.ok) throw new Error('share link unavailable');
                return resolveClassShareLink(await res.json(), code, window.location.origin);
            })
            .then(values => {
                if (active) setState({ loading: false, error: false, ...values });
            })
            .catch(() => {
                if (active) {
                    setState({
                        loading: false,
                        error: true,
                        ...fallbackClassShareLink(code, window.location.origin),
                    });
                }
            });
        return () => { active = false; };
    }, [groupId, code, attempt]);

    return { ...state, reload };
}
