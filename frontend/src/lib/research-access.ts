// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { apiFetch } from './auth.ts';

// Segno e configurazione della prova vivono in research-playground.ts (auth.ts
// li legge per l'header); qui restano esportati per chi li usava già.
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
export { PLAYGROUND_CHAT_PATHS, playgroundActive, setPlaygroundActive } from './research-playground.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { PLAYGROUND_CHAT_PATHS } from './research-playground.ts';

// Pagine «Ricerca» (#1140, #1141): esistono solo con RESEARCH_PAGES=true sul
// backend e per docenti, ricercatori e admin. GET /research elenca le sezioni
// visibili; un 404 (flag spento, ruolo non ammesso) le nasconde tutte. Il
// server resta il solo guardiano: questo stato decide solo il menu.
export type ResearchSection = 'home' | 'evaluations' | 'leaderboard' | 'experiments' | 'chats' | 'docs' | 'playground';

export interface ResearchAccess {
    sections: ResearchSection[];
    // RESEARCH_ONLY (istanza di test): solo le pagine «Ricerca», niente app.
    only?: boolean;
}

export const RESEARCH_HOME = '/ricerca';

export function isResearchPath(pathname: string): boolean {
    return pathname === RESEARCH_HOME || pathname.startsWith(`${RESEARCH_HOME}/`);
}

// «Prova chat» (#1232): sull'istanza solo ricerca apre la chat dell'app, che
// vive su `/` e passa da /counselor e /inizia per counselor e taccuino. Un
// segno nella sessione del browser, messo dal pulsante della pagina, lascia
// aperte solo quelle rotte; ogni altra uscita della chat (area studente,
// docente, filo...) torna alla pagina di prova invece che alla panoramica.
export const RESEARCH_PLAYGROUND = '/ricerca/prova';

// Dove portare chi, sull'istanza solo ricerca, apre `pathname`; `null` se resta.
export function researchOnlyTarget(pathname: string, playground: boolean): string | null {
    if (isResearchPath(pathname)) return null;
    if (!playground) return RESEARCH_HOME;
    return PLAYGROUND_CHAT_PATHS.includes(pathname) ? null : RESEARCH_PLAYGROUND;
}

export function hasResearchSection(access: ResearchAccess | null | undefined, section: ResearchSection): boolean {
    return Boolean(access?.sections.includes(section));
}

export async function fetchResearchAccess(): Promise<ResearchAccess | null> {
    try {
        const res = await apiFetch('/api/research');
        if (!res.ok) return null;
        const body = (await res.json()) as Partial<ResearchAccess>;
        return Array.isArray(body.sections) ? { sections: body.sections, only: body.only === true } : null;
    } catch {
        return null;
    }
}
