// Classifica dei modelli (#1141): forma di GET /research/leaderboard e regole
// pure della pagina, testate senza browser. Le righe arrivano da
// `classifica-righe.json` (scripts/leaderboard_rows.py delle chat simulate).

export interface LeaderboardRow {
    variante: string;
    modello: string;
    // Cartella delle chat («<modello>[-off][-lettura][-x-<giro o prova>]») e giro a cui appartiene:
    // null per le chat gemelle di una prova (Ricerca → Modifiche).
    cartella?: string | null;
    giro?: string | null;
    // «gemella» di un esperimento (con il suo id) o «base» del giro; assente nei file vecchi.
    ruolo?: 'base' | 'gemella' | null;
    esperimento?: string | null;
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
    // Quota di risposte per il difetto più grave che hanno (sommano a «bloccanti»).
    rotte_grave?: number | null;
    rotte_media?: number | null;
    rotte_lieve?: number | null;
    difetti?: Record<string, number>;
    confronto_giro?: {
        giro_precedente: string;
        cartella_precedente: string;
        chat_comuni: number;
        assoluto_ora: number | null;
        assoluto_prima: number | null;
        delta_assoluto: number | null;
        delta_min: number | null;
        delta_max: number | null;
        bloccanti_ora?: number | null;
        bloccanti_prima?: number | null;
        delta_bloccanti: number | null;
        grave_ora?: number | null;
        grave_prima?: number | null;
        delta_grave: number | null;
    } | null;
    aree_v3?: V3Areas | null;
    affidabile?: string | null;
    secondi_risposta?: number | null;
    ttft_secondi?: number | null;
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

export interface V3Areas {
    A?: number | null;
    B?: number | null;
    C?: number | null;
    D?: number | null;
    E?: number | null;
    F?: number | null;
    totale?: number | null;
}

export interface V3Provisional {
    autore: string;
    data: string;
    strumento: string;
    giro: string;
    risposte: number;
    previste: number;
    metodo: string;
    varianti: Record<string, { n: number; aree: V3Areas; n_aree: Partial<Record<keyof V3Areas, number>> }>;
}

export interface V3Stato {
    tarata: boolean;
    pesi?: Record<string, number>;
}

export interface Leaderboard {
    available: boolean;
    rows: LeaderboardRow[];
    // Stesse righe per strumento: confronti solo tra risposte allo stesso strumento.
    instruments?: Record<string, LeaderboardRow[]>;
    meta: LeaderboardMeta[];
    giri?: Giro[];
    v3_stato?: V3Stato | null;
    v3_provvisoria?: V3Provisional;
}

// Giro: una versione di codice e prompt provata da ogni variante sulle stesse situazioni.
export interface GiroProgressCell {
    fatti: number;
    previsti: number;
    fermati?: number;
    motivo?: string;
}

export interface Giro {
    id: string;
    titolo: string;
    data?: string;
    comparabile?: boolean;
    descrizione?: string;
    // Per cartella: blocchi della coda fatti, previsti e fermati dallo scarto precoce.
    avanzamento?: Record<string, GiroProgressCell>;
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

// --- Giri ------------------------------------------------------------------

export const ALL_GIRI = 'all';
export const EXPERIMENTS_GIRO = 'prove';

export function isExperimentRow(row: Pick<LeaderboardRow, 'giro'>): boolean {
    return !row.giro;
}

export function countExperimentRows(rows: LeaderboardRow[]): number {
    return rows.some((row) => Boolean(row.giro)) ? rows.filter(isExperimentRow).length : 0;
}

// Giro mostrato all'apertura: il più recente che ha righe o chat in coda.
export function defaultGiro(data: Leaderboard | null | undefined): string {
    const giri = data?.giri ?? [];
    const used = giri.find((giro) => data?.rows.some((row) => row.giro === giro.id) || Object.keys(giro.avanzamento ?? {}).length > 0);
    return used?.id ?? ALL_GIRI;
}

export function giroRows(rows: LeaderboardRow[], giro: string): LeaderboardRow[] {
    if (!rows.some((row) => Boolean(row.giro))) {
        return giro === ALL_GIRI ? rows : [];
    }
    if (giro === EXPERIMENTS_GIRO) return rows.filter(isExperimentRow);
    if (giro === ALL_GIRI) return rows.filter((row) => !isExperimentRow(row));
    return rows.filter((row) => row.giro === giro);
}

export function giroProgress(giro: Giro | undefined): { done: number; planned: number } {
    const cells = Object.values(giro?.avanzamento ?? {});
    return { done: cells.reduce((sum, cell) => sum + cell.fatti, 0), planned: cells.reduce((sum, cell) => sum + cell.previsti, 0) };
}

// Impostazione di una variante: ragionamento e lettura (decision model in generazione).
export type Setting = 'off' | 'on' | 'off-lettura' | 'on-lettura';
export const SETTINGS: Setting[] = ['off', 'on', 'off-lettura', 'on-lettura'];

const isYes = (value: string | null | undefined) => value === 'sì' || value === 'si' || value === 'yes';

export function settingOf(row: Pick<LeaderboardRow, 'ragionamento' | 'lettura'>): Setting {
    return `${row.ragionamento === 'off' ? 'off' : 'on'}${isYes(row.lettura) ? '-lettura' : ''}` as Setting;
}

// Cartella → modello, impostazione e prova, come label_decisions.leaderboard_rows.
export function parseFolder(folder: string): { modello: string; setting: Setting; prova: string | null } {
    const [base, prova = null] = folder.split('-x-');
    const lettura = base.endsWith('-lettura');
    const plain = base.replace(/-lettura$/, '');
    const off = plain.endsWith('-off');
    return { modello: plain.replace(/-off$/, ''), setting: `${off ? 'off' : 'on'}${lettura ? '-lettura' : ''}` as Setting, prova };
}

export interface MatrixCell {
    row?: LeaderboardRow;
    progress?: GiroProgressCell;
}

export interface MatrixRow {
    id: string;
    modello: string;
    prova: string | null;
    cells: Partial<Record<Setting, MatrixCell>>;
    best: number | null;
}

// Matrice modello × impostazione: una casella per variante, con le righe della classifica e
// l'avanzamento del giro (le varianti ancora senza chat compaiono vuote). Modelli dal migliore.
export function settingMatrix(rows: LeaderboardRow[], giro?: Giro): { settings: Setting[]; rows: MatrixRow[] } {
    const byId = new Map<string, MatrixRow>();
    const slot = (modello: string, prova: string | null) => {
        const id = prova ? `${modello}-x-${prova}` : modello;
        if (!byId.has(id)) byId.set(id, { id, modello, prova, cells: {}, best: null });
        return byId.get(id)!;
    };
    const giroId = giro?.id ?? null;
    // The round's own folders share the model row; a named trial (v4-tappe…) gets its own row, queued or not.
    const trial = (prova: string | null) => (prova && prova !== giroId ? prova : null);
    for (const row of rows) {
        const parsed = row.cartella ? parseFolder(row.cartella) : null;
        const setting = settingOf(row);
        const entry = slot(row.modello, trial(parsed?.prova ?? null));
        entry.cells[setting] = { ...entry.cells[setting], row };
        if (typeof row.assoluto === 'number') entry.best = Math.max(entry.best ?? -1, row.assoluto);
    }
    for (const [folder, progress] of Object.entries(giro?.avanzamento ?? {})) {
        const parsed = parseFolder(folder);
        const entry = slot(parsed.modello, trial(parsed.prova));
        entry.cells[parsed.setting] = { ...entry.cells[parsed.setting], progress };
    }
    const used = SETTINGS.filter((setting) => [...byId.values()].some((entry) => entry.cells[setting]));
    const sorted = [...byId.values()].sort((a, b) => (b.best ?? -1) - (a.best ?? -1) || a.id.localeCompare(b.id));
    return { settings: used, rows: sorted };
}

// Migliore del giro: punteggio assoluto più alto tra le varianti affidabili con abbastanza chat.
export function bestAbsolute(rows: LeaderboardRow[]): LeaderboardRow | null {
    return absoluteRows(rows).find((row) => isReliable(row) && (row.chat ?? 0) >= FEW_CHATS) ?? null;
}

// Due varianti hanno intervalli al 95% sovrapposti sul punteggio assoluto (non distinguibili).
export function intervalsOverlap(a: LeaderboardRow, b: LeaderboardRow): boolean {
    if (
        typeof a.assoluto_min === 'number' && typeof a.assoluto_max === 'number'
        && typeof b.assoluto_min === 'number' && typeof b.assoluto_max === 'number'
    ) {
        return a.assoluto_max >= b.assoluto_min && b.assoluto_max >= a.assoluto_min;
    }
    return false;
}

// Restituisce i leader statistici (tutte le varianti affidabili con intervallo sovrapposto al 1°);
// se nessuna variante ha ancora almeno FEW_CHATS chat, restituisce la miglior provvisoria con provisional=true.
export function tiedLeaders(rows: LeaderboardRow[]): { leaders: LeaderboardRow[]; provisional: boolean } {
    const reliable = absoluteRows(rows).filter(isReliable);
    const ready = reliable.filter((row) => (row.chat ?? 0) >= FEW_CHATS);
    if (ready.length > 0) {
        const top = ready[0];
        const leaders = ready.filter((row) => row === top || intervalsOverlap(top, row));
        return { leaders, provisional: false };
    }
    if (reliable.length > 0) {
        const top = reliable[0];
        const leaders = reliable.filter((row) => row === top || intervalsOverlap(top, row));
        return { leaders, provisional: true };
    }
    return { leaders: [], provisional: false };
}

// «Si distinguono davvero?» sugli intervalli al 95% del punteggio assoluto già calcolati:
// «yes» se il primo non si sovrappone a nessuno, «no» se si sovrappone a tutti, altrimenti «partly».
// Stesse varianti di tiedLeaders (affidabili, con abbastanza chat se ce ne sono), così la risposta
// concorda con il modello indicato in testa. Servono almeno due righe con intervallo; senza
// (file dati vecchi) nessuna risposta.
export function modelsDistinct(rows: LeaderboardRow[]): {
    kind: 'yes' | 'no' | 'partly';
    top: LeaderboardRow;
    tied: LeaderboardRow[];
    below: LeaderboardRow[];
} | null {
    const reliable = absoluteRows(rows).filter(isReliable);
    const ready = reliable.filter((row) => (row.chat ?? 0) >= FEW_CHATS);
    const ranked = (ready.length > 0 ? ready : reliable)
        .filter((row) => typeof row.assoluto_min === 'number' && typeof row.assoluto_max === 'number');
    if (ranked.length < 2) return null;
    const [top, ...others] = ranked;
    const tied = others.filter((row) => intervalsOverlap(top, row));
    const below = others.filter((row) => !intervalsOverlap(top, row));
    return { kind: tied.length === 0 ? 'yes' : below.length === 0 ? 'no' : 'partly', top, tied, below };
}

export function discardedInGiro(giro: Giro | undefined): { folder: string; fermati: number; motivo: string }[] {
    return Object.entries(giro?.avanzamento ?? {})
        .filter(([, cell]) => (cell.fermati ?? 0) > 0 && Boolean(cell.motivo))
        .map(([folder, cell]) => ({ folder, fermati: cell.fermati ?? 0, motivo: cell.motivo ?? '' }))
        .sort((a, b) => a.folder.localeCompare(b.folder));
}
