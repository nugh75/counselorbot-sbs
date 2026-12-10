// Esploratore e confronto chat simulate: tipi e regole pure di filtro e allineamento.

export type DefectSeverity = 'grave' | 'media' | 'lieve';

export interface BrokenTurnRef {
    i: number | null;
    step: string | null;
    blockers: string[];
    severity: DefectSeverity | null;
}

export interface ChatIndexItem {
    cartella: string;
    giro: string | null;
    variante: string;
    modello: string;
    ragionamento: string;
    lettura: string;
    prova: string | null;
    file: string;
    strumento: string;
    studente: string;
    canale: string;
    profilo: string;
    turni_bot: number;
    assoluto: number | null;
    bloccanti: number;
    gravita_peggiore: DefectSeverity | null;
    difetti: string[];
    turni_rotti: BrokenTurnRef[];
    secondi_mediana: number | null;
    ttft_mediana: number | null;
    finito: string;
}

export interface ChatIndexResponse {
    available: boolean;
    generated?: string;
    chats: ChatIndexItem[];
}

export interface ChatTurn {
    i: number;
    role: 'assistant' | 'user';
    step: string | null;
    kind?: string | null;
    content: string;
    seconds?: number | null;
    first_token_seconds?: number | null;
    error?: string | null;
    signals?: string[] | null;
    step_closed_by_signal?: boolean;
    checks?: Record<string, unknown>;
    blockers?: string[];
    worst_severity?: DefectSeverity | null;
    grid?: Record<string, number>;
    step_kind?: string;
    v3_code?: Record<string, number>;
    log?: {
        provider?: string | null;
        model?: string | null;
        cost_usd?: number | null;
        attempts?: Record<string, unknown>[] | null;
        certified_strategy_ids?: string[] | null;
        recommended_strategy_ids?: string[] | null;
    } | null;
    reading?: Record<string, unknown> | null;
    route?: string | null;
    clarify?: boolean | null;
}

export interface ChatDetail {
    folder: string;
    file: string;
    instrument: string | null;
    persona: string | null;
    language: string | null;
    channel: string | null;
    reasoning: string;
    profile: string;
    scores: Record<string, number> | null;
    inverted_factors: string[];
    student_model?: string | null;
    expected?: string[] | null;
    finished?: string | null;
    cost_usd?: number | null;
    turns: ChatTurn[];
}

export interface ChatFilters {
    giro?: string;       // 'all' | 'v2' | 'v1' | 'twins'
    folder?: string;     // 'all' | folder
    instrument?: string; // 'all' | instrument
    persona?: string;    // 'all' | persona
    severity?: string;   // 'all' | 'any' | 'grave' | 'media' | 'lieve'
    defect?: string;     // 'all' | specific blocker label
}

// Giri presenti nell'indice, dal più recente: «v4», «v3-ripresa», … Il numero non è cablato, un v5 compare da solo.
export function chatRounds(chats: ChatIndexItem[]): string[] {
    const seen = new Set<string>();
    for (const chat of chats) if (chat.giro) seen.add(chat.giro);
    const version = (giro: string) => {
        const match = /^v(\d+)/.exec(giro);
        return match ? Number(match[1]) : 0;
    };
    return [...seen].sort((a, b) => version(b) - version(a) || b.localeCompare(a));
}

export function filterChats(chats: ChatIndexItem[], filters: ChatFilters): ChatIndexItem[] {
    return chats.filter((chat) => {
        if (filters.giro && filters.giro !== 'all') {
            if (filters.giro === 'twins') {
                if (chat.giro !== null) return false;
            } else if (chat.giro !== filters.giro) {
                return false;
            }
        }
        if (filters.folder && filters.folder !== 'all' && chat.cartella !== filters.folder) return false;
        if (filters.instrument && filters.instrument !== 'all' && chat.strumento !== filters.instrument) return false;
        if (filters.persona && filters.persona !== 'all' && chat.studente !== filters.persona) return false;
        if (filters.severity && filters.severity !== 'all') {
            if (filters.severity === 'any') {
                if (chat.turni_rotti.length === 0) return false;
            } else {
                const hasSev = chat.turni_rotti.some((t) => t.severity === filters.severity) || chat.gravita_peggiore === filters.severity;
                if (!hasSev) return false;
            }
        }
        if (filters.defect && filters.defect !== 'all' && !chat.difetti.includes(filters.defect)) return false;
        return true;
    });
}

export interface StepGroup {
    step: string;
    left: ChatTurn[];
    right: ChatTurn[];
}

// Allinea i turni di due conversazioni gemelle per passo (`step`), preservando l'ordine naturale.
export function pairSteps(left: ChatDetail, right: ChatDetail): StepGroup[] {
    const order: string[] = [];
    const mapL = new Map<string, ChatTurn[]>();
    const mapR = new Map<string, ChatTurn[]>();
    const push = (map: Map<string, ChatTurn[]>, turn: ChatTurn) => {
        const key = turn.step || 'chat';
        if (!order.includes(key)) order.push(key);
        const list = map.get(key) ?? [];
        list.push(turn);
        map.set(key, list);
    };
    for (const t of left.turns) push(mapL, t);
    for (const t of right.turns) push(mapR, t);
    return order.map((step) => ({
        step,
        left: mapL.get(step) ?? [],
        right: mapR.get(step) ?? [],
    }));
}
