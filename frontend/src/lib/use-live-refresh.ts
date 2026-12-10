'use client';

import { useEffect, useRef, useState } from 'react';

// Aggiornamento live delle pagine Ricerca (#1193): i dati della simulazione
// cambiano ogni blocco, quindi la pagina li rilegge da sola ogni 60 s, ma solo
// mentre la scheda è visibile e subito quando ci si torna. Un errore di rete in
// un aggiornamento non deve svuotare la pagina: si tengono i dati già mostrati.

export const LIVE_REFRESH_INTERVAL_MS = 60_000;

// `silent` distingue il primo caricamento (spinner e pagina di errore visibili)
// dagli aggiornamenti in sottofondo (nessuno spinner, dati vecchi se fallisce).
export type LiveRefreshFn = (silent: boolean) => void | boolean | Promise<void | boolean>;

export interface LiveRefreshController {
    start(): void;
    stop(): void;
    handleVisibility(): void;
}

interface LiveRefreshOptions {
    isVisible: () => boolean;
    refresh: LiveRefreshFn;
    onRefreshed?: (at: number) => void;
    intervalMs?: number;
    now?: () => number;
    setIntervalFn?: (handler: () => void, ms: number) => unknown;
    clearIntervalFn?: (id: unknown) => void;
}

// Motore senza React/DOM, così il comportamento è testabile con node:test.
export function createLiveRefresh({
    isVisible,
    refresh,
    onRefreshed = () => {},
    intervalMs = LIVE_REFRESH_INTERVAL_MS,
    now = Date.now,
    setIntervalFn = (handler, ms) => setInterval(handler, ms),
    clearIntervalFn = (id) => clearInterval(id as ReturnType<typeof setInterval>),
}: LiveRefreshOptions): LiveRefreshController {
    let started = false;
    let timer: unknown = null;
    let visible = false;
    let first = true;

    const disarm = () => {
        if (timer === null) return;
        clearIntervalFn(timer);
        timer = null;
    };

    const arm = () => {
        if (timer !== null) return;
        timer = setIntervalFn(() => void run(), intervalMs);
    };

    const run = async () => {
        if (!isVisible()) {
            disarm();
            return;
        }
        const silent = !first;
        first = false;
        try {
            const result = await refresh(silent);
            if (result !== false) onRefreshed(now());
        } catch {
            // Rete assente: si tengono i dati vecchi, nessuna pagina di errore.
        }
    };

    return {
        start() {
            if (started) return;
            started = true;
            visible = isVisible();
            if (!visible) return;
            void run();
            arm();
        },
        stop() {
            started = false;
            disarm();
        },
        handleVisibility() {
            if (!started) return;
            const next = isVisible();
            if (next === visible) return;
            visible = next;
            if (next) {
                void run();
                arm();
            } else {
                disarm();
            }
        },
    };
}

// Restituisce l'ora dell'ultimo aggiornamento riuscito (null prima del primo),
// da mostrare come «aggiornato alle HH:MM».
export function useLiveRefresh(refresh: LiveRefreshFn, intervalMs: number = LIVE_REFRESH_INTERVAL_MS): Date | null {
    const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
    const refreshRef = useRef(refresh);
    useEffect(() => {
        refreshRef.current = refresh;
    }, [refresh]);
    useEffect(() => {
        const controller = createLiveRefresh({
            isVisible: () => typeof document === 'undefined' || document.visibilityState === 'visible',
            refresh: (silent) => refreshRef.current(silent),
            onRefreshed: (at) => setLastUpdated(new Date(at)),
            intervalMs,
        });
        const onVisibility = () => controller.handleVisibility();
        document.addEventListener('visibilitychange', onVisibility);
        controller.start();
        return () => {
            document.removeEventListener('visibilitychange', onVisibility);
            controller.stop();
        };
    }, [intervalMs]);
    return lastUpdated;
}
