// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { apiFetch } from './auth.ts';

// Pagine «Ricerca» (#1140, #1141): esistono solo con RESEARCH_PAGES=true sul
// backend e per docenti, ricercatori e admin. GET /research elenca le sezioni
// visibili; un 404 (flag spento, ruolo non ammesso) le nasconde tutte. Il
// server resta il solo guardiano: questo stato decide solo il menu.
export type ResearchSection = 'evaluations' | 'leaderboard' | 'docs';

export interface ResearchAccess {
    sections: ResearchSection[];
}

export function hasResearchSection(access: ResearchAccess | null | undefined, section: ResearchSection): boolean {
    return Boolean(access?.sections.includes(section));
}

export async function fetchResearchAccess(): Promise<ResearchAccess | null> {
    try {
        const res = await apiFetch('/api/research');
        if (!res.ok) return null;
        const body = (await res.json()) as Partial<ResearchAccess>;
        return Array.isArray(body.sections) ? { sections: body.sections } : null;
    } catch {
        return null;
    }
}
