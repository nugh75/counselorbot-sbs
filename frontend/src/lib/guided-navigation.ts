export interface Exploration {
    id: string;
    title: string;
    origin_phase: string;
    origin_label?: string | null;
}

export interface ExplorationEvent extends Exploration {
    action: 'open' | 'stay' | 'return';
}

export interface GuidedCheckpoint {
    draft: string;
    scroll_top: number;
    user_messages: number;
    advance_suggestion: boolean;
}

export interface GuidedNavigation {
    visited: string[];
    completed: string[];
    agreement_accepted: boolean;
    active_exploration_id: string | null;
    explorations: (Exploration & { checkpoint: GuidedCheckpoint })[];
    checkpoints: Record<string, GuidedCheckpoint>;
}

export const emptyCheckpoint = (): GuidedCheckpoint => ({ draft: '', scroll_top: 0, user_messages: 0, advance_suggestion: false });
export const emptyNavigation = (): GuidedNavigation => ({ visited: [], completed: [], agreement_accepted: false, active_exploration_id: null, explorations: [], checkpoints: {} });

export function canSelectPhase(phases: readonly string[], target: string, agreement: string | undefined, accepted: boolean): boolean {
    return phases.includes(target) && (!agreement || accepted || phases.indexOf(target) <= phases.indexOf(agreement));
}

export interface NextTarget {
    mode: 'next' | 'choose' | 'synthesis';
    options: string[];
}

// Tappe a scelta (F4): che cosa succede premendo «avanti» da `current`.
// - percorso lineare o tappa fissa: si va alla fase successiva in ordine;
// - tappa libera con tappe mancanti: si scelgono solo le mancanti;
// - tutte le tappe libere fatte: si va alla sintesi (prima fase dopo il blocco).
// L'accordo non accettato non offre ancora alcuna scelta.
export function nextTargets(
    phases: readonly string[],
    freeIds: readonly string[],
    covered: readonly string[],
    current: string,
    accepted = true,
): NextTarget {
    const free = freeIds.filter(id => phases.includes(id));
    if (!free.length || !accepted || !free.includes(current)) return { mode: 'next', options: [] };
    const done = new Set(covered);
    const missing = free.filter(id => id !== current && !done.has(id));
    if (missing.length > 0) return { mode: 'choose', options: missing };
    const lastFreeIndex = Math.max(...free.map(id => phases.indexOf(id)));
    const synthesis = phases[lastFreeIndex + 1];
    return synthesis ? { mode: 'synthesis', options: [synthesis] } : { mode: 'next', options: [] };
}

export function explorationPayload(exploration?: Exploration): Exploration | undefined {
    return exploration ? { id: exploration.id, title: exploration.title, origin_phase: exploration.origin_phase, ...(exploration.origin_label ? { origin_label: exploration.origin_label } : {}) } : undefined;
}
