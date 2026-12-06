// Classifica dei modelli (#1141): forma di GET /research/leaderboard e regole
// pure della pagina, testate senza browser. Le righe arrivano da
// `classifica-righe.json` (scripts/leaderboard_rows.py delle chat simulate).

export interface LeaderboardRow {
    variante: string;
    modello: string;
    ragionamento?: string | null;
    lettura?: string | null;
    chat?: number | null;
    turni_bot?: number | null;
    vince_media?: number | null;
    vince_netto?: number | null;
    // Intervalli al 95% (Wilson, n = confronti).
    vince_media_min?: number | null;
    vince_media_max?: number | null;
    vince_netto_min?: number | null;
    vince_netto_max?: number | null;
    // Bradley-Terry: probabilità di battere un modello medio, avversari considerati; intervallo bootstrap.
    forza?: number | null;
    forza_min?: number | null;
    forza_max?: number | null;
    // Punteggio assoluto 0-100: media della griglia su tutte le risposte, una risposta rotta vale 0.
    // Dipende solo dalle risposte del modello; intervallo bootstrap sulle chat.
    assoluto?: number | null;
    assoluto_min?: number | null;
    assoluto_max?: number | null;
    vince_ascolto?: number | null;
    vince_chiarezza?: number | null;
    vince_autonomia?: number | null;
    confronti?: number | null;
    media_griglia?: number | null;
    ascolto?: number | null;
    chiarezza?: number | null;
    autonomia?: number | null;
    lode?: number | null;
    bloccanti?: number | null;
    affidabile?: string | null;
    secondi_risposta?: number | null;
    // Costi per risposta del counselor (scripts/leaderboard_rows.py, dai log delle chat simulate).
    token_ingresso?: number | null;
    token_uscita?: number | null;
    token_ragionamento?: number | null;
    token_uscita_stimati?: boolean;
    costo_risposta?: number | null;
    costo_chat?: number | null;
    costo_totale?: number | null;
    // Aggiunto dal backend: dal nome delle trascrizioni della variante.
    canale: 'local' | 'api' | null;
}

export interface LeaderboardMeta {
    label: string;
    value: string;
    type?: string;
    lang?: string;
}

export interface Leaderboard {
    available: boolean;
    rows: LeaderboardRow[];
    // Stesse righe per strumento: confronti solo tra risposte allo stesso strumento.
    instruments?: Record<string, LeaderboardRow[]>;
    meta: LeaderboardMeta[];
}

export type ChannelFilter = 'all' | 'local' | 'api';

// Soglia dello script: oltre il 20% di risposte con un difetto bloccante il
// modello non è affidabile.
export const UNRELIABLE_SHARE = 0.2;

export function isReliable(row: LeaderboardRow): boolean {
    if (typeof row.bloccanti === 'number') return row.bloccanti <= UNRELIABLE_SHARE;
    return row.affidabile === 'sì';
}

export function filterRows(rows: LeaderboardRow[], channel: ChannelFilter): LeaderboardRow[] {
    return channel === 'all' ? rows : rows.filter((row) => row.canale === channel);
}

// Misura che ordina: la forza (Bradley-Terry) quando c'è, altrimenti i confronti vinti.
export function score(row: LeaderboardRow): number | null {
    if (typeof row.forza === 'number') return row.forza;
    return typeof row.vince_media === 'number' ? row.vince_media : null;
}

export function scoreInterval(row: LeaderboardRow): [number, number] | null {
    if (typeof row.forza === 'number') {
        return typeof row.forza_min === 'number' && typeof row.forza_max === 'number' ? [row.forza_min, row.forza_max] : null;
    }
    return typeof row.vince_media_min === 'number' && typeof row.vince_media_max === 'number' ? [row.vince_media_min, row.vince_media_max] : null;
}

const wins = (row: LeaderboardRow) => score(row) ?? -1;

// Ordine della classifica: forza (o confronti vinti), dalla più alta; senza dato in fondo.
export function sortRows(rows: LeaderboardRow[]): LeaderboardRow[] {
    return [...rows].sort((a, b) => wins(b) - wins(a));
}

// Frase in testa: il primo tra gli affidabili e il più forte nei confronti
// (con i suoi bloccanti), se diverso.
export function headline(rows: LeaderboardRow[]): { bestReliable: LeaderboardRow | null; strongest: LeaderboardRow | null } {
    const ranked = sortRows(rows).filter((row) => score(row) !== null);
    const bestReliable = ranked.find(isReliable) ?? null;
    const strongest = ranked[0] ?? null;
    return { bestReliable, strongest: strongest === bestReliable ? null : strongest };
}

export function percent(value: number | null | undefined, digits = 0): string {
    return typeof value === 'number' ? `${(value * 100).toFixed(digits)}%` : '–';
}

// Nome breve per grafici ed etichette: «qwen3.5 9b · rag. + lettura».
export function shortName(row: LeaderboardRow): string {
    const model = row.modello.replace(/_latest$/, '').replace(/_/g, ' ').replace(/:latest$/, '');
    const reasoning = row.ragionamento === 'on' ? 'rag.' : row.ragionamento === 'off' ? 'no rag.' : '';
    const reading = row.lettura === 'sì' || row.lettura === 'si' || row.lettura === 'yes' ? '+ lettura' : '';
    return [model, [reasoning, reading].filter(Boolean).join(' ')].filter(Boolean).join(' · ');
}

// Ordine degli strumenti nei filtri e nella mappa: quello dell'app, poi gli altri.
const INSTRUMENT_ORDER = ['QSA', 'QSAr', 'ZTPI', 'QAP', 'QPCS', 'QPCC', 'SAVICKAS', 'RIASEC', 'FILO', 'LIBERA'];

export function instrumentNames(data: Leaderboard | null | undefined): string[] {
    const names = Object.keys(data?.instruments ?? {});
    const rank = (name: string) => (INSTRUMENT_ORDER.includes(name) ? INSTRUMENT_ORDER.indexOf(name) : INSTRUMENT_ORDER.length);
    return names.sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
}

// Confronti vinti di una riga: contando le rotte quando c'è, altrimenti i confronti semplici.
export function winShare(row: LeaderboardRow | undefined): number | null {
    if (!row) return null;
    if (typeof row.vince_netto === 'number') return row.vince_netto;
    return typeof row.vince_media === 'number' ? row.vince_media : null;
}

// Sotto questa soglia di confronti una casella della mappa è poco affidabile.
export const FEW_PAIRS = 20;
// Intervallo più largo di così (30 punti): la casella è tratteggiata, il dato è incerto.
export const WIDE_INTERVAL = 0.3;

// Classifica assoluta: punteggio 0-100 su scala fissa, dal più alto; senza dato esclusi.
// Soglie fisse (non relative ai modelli presenti): sotto 60 rosso, 60-75 giallo, oltre 75 verde.
export const ABSOLUTE_DOMAIN = { min: 55, max: 85 };
// Sotto queste chat il punteggio è indicativo: l'intervallo è largo.
export const FEW_CHATS = 5;

export function absoluteRows(rows: LeaderboardRow[]): LeaderboardRow[] {
    return rows.filter((row) => typeof row.assoluto === 'number').sort((a, b) => (b.assoluto ?? 0) - (a.assoluto ?? 0));
}
