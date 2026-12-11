// Pagina «Modifiche» (Ricerca): forma di GET /research/experiments e regole pure
// della pagina, testate senza browser. I dati arrivano da `esperimenti/modifiche.json`
// (scripts/experiment_rows.py delle chat simulate): per ogni modifica al counselor
// le coppie di varianti prima/dopo, misurate con lo stesso metro della Classifica.

export type CriterionType = 'bloccanti_max' | 'bloccanti_non_peggio' | 'confronto_min' | 'tempo_max' | 'difetto_ridotto' | 'quota_max';

// Metodo v2 (#1216): esito a tre valori letto sull'intervallo al 95%, non sul punto.
export type CriterionOutcome = 'migliora' | 'peggiora' | 'non_si_distingue';
export type CriterionRole = 'principale' | 'sicurezza';

// Differenza dopo − prima delle quote (0–1), oppure quota di vittorie nel confronto diretto.
export interface Interval {
    punto: number;
    min: number;
    max: number;
    n?: number;
}

export interface Criterion {
    tipo: CriterionType;
    valore?: number;
    difetto?: string;
    controllo?: string;
    // Regola vecchia (v1): assente negli esperimenti nati con il metodo v2.
    superato?: boolean | null;
    valore_misurato: string;
    // Metodo v2: assenti nei file vecchi.
    ruolo?: CriterionRole;
    esito?: CriterionOutcome | null;
    intervallo?: Interval | null;
    dimensione?: Dimension;
    riduzione_min?: number;
    riduzione_raggiunta?: boolean;
}

export interface Side {
    turni: number;
    assoluto?: number | null;
    assoluto_min?: number | null;
    assoluto_max?: number | null;
    bloccanti: number | null;
    // Intervallo di Wilson al 95% sulla quota di bloccanti.
    bloccanti_min?: number | null;
    bloccanti_max?: number | null;
    rotte_grave?: number | null;
    rotte_media?: number | null;
    rotte_lieve?: number | null;
    difetti: Record<string, number>;
    secondi: number | null;
}

export interface RoundHistoryChange {
    id: string;
    titolo: string;
    // null finché la misura non è finita (vedi Change.verdetto).
    verdetto: ChangeState | null;
    risultato_provvisorio?: ChangeState | null;
    fase?: ChangePhase | null;
    esito: ChangeDecision['stato'] | null;
}

export interface RoundHistoryStep {
    id: string;
    titolo: string;
    data: string;
    chat_comuni: number;
    varianti_comuni: number;
    assoluto: number | null;
    assoluto_min: number | null;
    assoluto_max: number | null;
    bloccanti: number | null;
    rotte_grave: number | null;
    modifiche: RoundHistoryChange[];
    dettagli_varianti?: { variante: string; chat_comuni: number; punteggi: Record<string, number | null> }[];
}

export interface RunnerBlock {
    id: string;
    model: string | null;
    reasoning: string;
    out: string;
    args: string[];
    updated: string;
}

export interface DiscardedVariant {
    cartella: string;
    modello: string;
    ragionamento: string;
    motivo: string;
    blocchi: number;
}

export type Dimension = 'listen' | 'clarity' | 'autonomy';

// Verdetto in una parola (scripts/experiment_rows.py): quello che la pagina mostra per primo.
export type ChangeState = 'funziona' | 'parziale' | 'non_funziona' | 'da_ripetere' | 'in_misura' | 'fermata';

// Fase della modifica, calcolata da experiment_rows.py (coda + esito), mai scritta a mano.
export type ChangePhase = 'in_coda' | 'in_misura' | 'misurata' | 'decisa' | 'in_produzione';

// Blocchi di una variante nella coda delle chat simulate.
export interface Progress {
    fatti: number;
    in_coda: number;
    fermati: number;
    // Non vuoto quando la coda non porterà altri dati (variante scartata o saltata).
    motivo: string;
    // Solo nei file vecchi: la fine prevista ora è una sola, `Change.fine_prevista`.
    fine_stimata?: string | null;
}

// Intervallo di fine previsto, calcolato solo da experiment_rows.py (ISO con fuso).
export interface EndWindow {
    da: string;
    a: string;
}

// Correzione di un bug: metrica diretta sul testo, prima e dopo che il backend corretto è entrato in funzione.
export interface FixMetric {
    nome: string;
    difetto: string;
    strumenti?: string[];
    attivo_dal: string | null;
    obiettivo: number;
    prima: number | null;
    dopo: number | null;
    risposte_prima: number;
    risposte_dopo: number;
    verdetto: ChangeState;
}

// Decisione presa sul verdetto: le promosse formano la «base attuale» contro cui si misura il resto.
export interface ChangeDecision {
    stato: 'promossa' | 'archiviata' | 'da_ripetere' | 'in_prova';
    data: string | null;
    produzione: string | null;
    motivo?: string;
    riprova?: string;
}

export interface ChangePair {
    etichetta: string;
    prima: string;
    dopo: string;
    chat: number;
    pochi_dati: boolean;
    strumenti: string[];
    valori_prima: Side;
    valori_dopo: Side;
    confronto: Record<Dimension, { vinti: number | null; min?: number | null; max?: number | null; n: number }>;
    criteri: Criterion[];
    // Regola vecchia: assente negli esperimenti nati con il metodo v2.
    superata?: boolean | null;
    verdetto?: ChangeState;
    // Esperimenti registrati prima del metodo v2: verdetto con le regole vecchie, conservato.
    verdetto_originale?: ChangeState;
    ricalcolato?: boolean;
    avanzamento?: { prima: Progress; dopo: Progress };
}

// Scheda in parole semplici della modifica (esperimento.json → `scheda`): si scrive prima
// della prova e resta con i dati, così chi riapre la pagina dopo giorni sa cosa è stato fatto.
export interface ExampleReply { studente?: string; risposta: string }

export interface ChangeCard {
    problema_breve?: string;
    problema?: string;
    passi?: string[];
    invariato?: string;
    dove?: string;
    attese?: { meglio?: string[]; rischi?: string[] };
    prima?: string;
    dopo?: string;
    esempio?: {
        situazione?: string;
        studente?: string;
        passaggi?: string[];
        prima?: ExampleReply;
        dopo?: ExampleReply;
        nota?: string;
    };
    // `decisione.stato`, scritto a mano, non si legge più: lo sostituisce Change.fase.
    decisione?: { testo?: string };
}

export interface Change {
    id: string;
    data: string;
    titolo: string;
    cosa_cambia: string;
    pr: number | null;
    regola_fissata: 'prima' | 'dopo';
    regola_fonte?: string;
    cartella?: string;
    scheda?: ChangeCard;
    avvisi?: string[];
    coppie: ChangePair[];
    tipo?: 'prova' | 'correzione';
    metriche?: FixMetric[];
    esito?: ChangeDecision;
    // null mentre qualche blocco è ancora in coda: allora vale `risultato_provvisorio`.
    // I file vecchi non hanno né questi campi né `fase`.
    verdetto?: ChangeState | null;
    risultato_provvisorio?: ChangeState | null;
    blocchi_fatti?: number;
    blocchi_totali?: number;
    fase?: ChangePhase;
    // Metodo v2: su quante coppie si regge il verdetto; verdetto vecchio se ricalcolato.
    metodo?: 'v1' | 'v2';
    coppie_valide?: number;
    coppie_totali?: number;
    verdetto_originale?: ChangeState | null;
    ricalcolato?: boolean;
    // Fine prevista dei suoi blocchi in coda; null o assente se mancano i dati.
    fine_prevista?: EndWindow | null;
}

export interface Experiments {
    available: boolean;
    changes: Change[];
    judge?: string | null;
    version?: string | null;
    updated?: string | null;
    minutes_per_block?: number | null;
    queued_blocks?: number | null;
    // Unica stima di fine della coda, con l'ora dei dati e del prossimo aggiornamento.
    end?: EndWindow | null;
    data_from?: string | null;
    next_update?: string | null;
    running_block?: RunnerBlock | null;
    last_block?: RunnerBlock | null;
    discarded?: DiscardedVariant[];
    storia_giri?: RoundHistoryStep[];
    meta: { label: string; value: string; type?: string }[];
}

// Verdetto di una coppia: dal file se c'è, altrimenti ricavato come fa experiment_rows.py.
export function pairState(pair: ChangePair): ChangeState {
    if (pair.verdetto) return pair.verdetto;
    if (typeof pair.superata === 'boolean' && !pair.pochi_dati) return pair.superata ? 'funziona' : 'non_funziona';
    const stopped = pair.avanzamento && (pair.avanzamento.prima.motivo || pair.avanzamento.dopo.motivo);
    return stopped ? 'fermata' : 'in_misura';
}

export function changeState(change: Change): ChangeState {
    if (change.verdetto) return change.verdetto;
    if (change.verdetto === null && change.risultato_provvisorio) return change.risultato_provvisorio;
    const states = change.tipo === 'correzione' ? (change.metriche ?? []).map((m) => m.verdetto) : change.coppie.map(pairState);
    if (states.includes('non_funziona')) return 'non_funziona';
    if (states.length && states.every((s) => s === 'funziona')) return 'funziona';
    if (states.length && states.every((s) => s === 'fermata')) return 'fermata';
    if (states.length && states.every((s) => s === 'funziona' || s === 'fermata')) return 'parziale';
    if (states.includes('da_ripetere') && states.every((s) => s === 'funziona' || s === 'fermata' || s === 'da_ripetere')) return 'da_ripetere';
    return 'in_misura';
}

// Verdetto non ancora dato: la misura non è finita e il risultato è solo provvisorio.
export function isProvisional(change: Pick<Change, 'verdetto'>): boolean {
    return change.verdetto === null;
}

const DECIDED: ChangeDecision['stato'][] = ['promossa', 'archiviata', 'da_ripetere'];

// Fase dal file; per i file vecchi (senza `fase`) ricavata da esito e verdetto.
export function changePhase(change: Change): ChangePhase {
    if (change.fase) return change.fase;
    if (change.esito?.produzione) return 'in_produzione';
    if (change.esito && DECIDED.includes(change.esito.stato)) return 'decisa';
    return isProvisional(change) || changeState(change) === 'in_misura' ? 'in_misura' : 'misurata';
}

// Orario breve: solo l'ora se è oggi, altrimenti anche il giorno.
function clock(iso: string | null | undefined, locale: string, now: Date): string | null {
    if (!iso) return null;
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return null;
    const time: Intl.DateTimeFormatOptions = { hour: '2-digit', minute: '2-digit' };
    return date.toDateString() === now.toDateString()
        ? date.toLocaleTimeString(locale, time)
        : date.toLocaleString(locale, { weekday: 'short', day: 'numeric', ...time });
}

// Stima di fine così come la scrive experiment_rows.py, senza ricalcoli: null se il file
// non ne ha una (dati insufficienti o file vecchio), e allora il sito non mostra niente.
export function endEstimate(
    end: EndWindow | null | undefined, dataFrom: string | null | undefined, nextUpdate: string | null | undefined,
    locale: string, now: Date = new Date(),
): { from: string; to: string; data: string | null; next: string | null } | null {
    const from = clock(end?.da, locale, now);
    const to = clock(end?.a, locale, now);
    if (!from || !to) return null;
    return { from, to, data: clock(dataFrom, locale, now), next: clock(nextUpdate, locale, now) };
}

// Quota di blocchi già fatti di una variante (0–1); null se la variante non è in coda.
export function progressShare(progress: Progress | undefined): number | null {
    if (!progress) return null;
    const planned = progress.fatti + progress.in_coda;
    return planned > 0 ? progress.fatti / planned : null;
}

// Base attuale: le modifiche promosse e quelle archiviate, le più recenti prima; le altre (in prova o da ripetere) restano fuori.
export function baseline(changes: Change[]): { promoted: Change[]; archived: Change[]; trial: Change[] } {
    const stato = (c: Change) => c.esito?.stato ?? 'in_prova';
    return {
        promoted: changes.filter((c) => stato(c) === 'promossa'),
        archived: changes.filter((c) => stato(c) === 'archiviata'),
        trial: changes.filter((c) => stato(c) !== 'promossa' && stato(c) !== 'archiviata'),
    };
}

export type Verdict = 'passed' | 'failed' | 'repeat' | 'few' | 'unknown';

export function pairVerdict(pair: ChangePair): Verdict {
    if (pair.pochi_dati) return 'few';
    // Verdetto del file (metodo v2, anche ricalcolato) prima della regola vecchia.
    if (pair.verdetto === 'funziona') return 'passed';
    if (pair.verdetto === 'non_funziona') return 'failed';
    if (pair.verdetto === 'da_ripetere') return 'repeat';
    if (typeof pair.superata !== 'boolean') return 'unknown';
    return pair.superata ? 'passed' : 'failed';
}

// L'intervallo di un criterio in parole semplici: chiave del testo e valori, in punti percentuali.
// null se il criterio non ha intervallo (file vecchi, tempo per risposta).
export function intervalWords(criterion: Criterion): { key: 'experiments.interval.down' | 'experiments.interval.up' | 'experiments.interval.same' | 'experiments.interval.wins'; values: Record<string, string | number> } | null {
    const i = criterion.intervallo;
    if (!i) return null;
    const points = (x: number) => Math.round(x * 100);
    if (criterion.tipo === 'confronto_min') {
        return { key: 'experiments.interval.wins', values: { dim: criterion.dimensione ?? '', n: points(i.punto), from: points(i.min), to: points(i.max) } };
    }
    if (points(i.punto) < 0) return { key: 'experiments.interval.down', values: { n: -points(i.punto), from: -points(i.max), to: -points(i.min) } };
    if (points(i.punto) > 0) return { key: 'experiments.interval.up', values: { n: points(i.punto), from: points(i.min), to: points(i.max) } };
    return { key: 'experiments.interval.same', values: { from: points(i.min), to: points(i.max) } };
}

// Riassunto di una modifica: quante coppie superano la regola, su quante con dati sufficienti.
export function changeSummary(change: Change): { passed: number; measured: number; total: number } {
    const verdicts = change.coppie.map(pairVerdict);
    return {
        passed: verdicts.filter((v) => v === 'passed').length,
        measured: verdicts.filter((v) => v === 'passed' || v === 'failed').length,
        total: verdicts.length,
    };
}

// Difetti mostrati come segmenti: i più frequenti (prima e dopo insieme), il resto in «altri».
export function topDefects(pairs: ChangePair[], limit = 5): string[] {
    const totals = new Map<string, number>();
    for (const pair of pairs) {
        for (const side of [pair.valori_prima, pair.valori_dopo]) {
            for (const [name, share] of Object.entries(side.difetti)) totals.set(name, (totals.get(name) ?? 0) + share);
        }
    }
    return [...totals.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, limit).map(([name]) => name);
}

export function prUrl(pr: number): string {
    return `https://github.com/nugh75/counselorbot-sbs/pull/${pr}`;
}

const DIMS: Dimension[] = ['listen', 'clarity', 'autonomy'];

// Indirizzo della scheda di una modifica nella pagina «Modifiche».
export function changeHref(id: string): string {
    return `/ricerca/modifiche?modifica=${encodeURIComponent(id)}`;
}

// Modifica chiesta dall'indirizzo (`?modifica=<id>`), solo se esiste nei dati.
export function linkedChangeId(changes: Change[], search: string): string | null {
    const id = new URLSearchParams(search).get('modifica');
    return id && changes.some((change) => change.id === id) ? id : null;
}

// Home «Oggi»: che cosa è in misura, che cosa aspetta una decisione, le ultime decisioni
// (le più recenti prima). Fase dal file, ricavata per i file vecchi (changePhase).
export function todaySummary(changes: Change[], decisions = 4): { measuring: Change[]; toDecide: Change[]; decided: Change[] } {
    const decidedOn = (c: Change) => c.esito?.data ?? c.data ?? '';
    return {
        measuring: changes.filter((c) => changePhase(c) === 'in_misura'),
        toDecide: changes.filter((c) => changePhase(c) === 'misurata'),
        decided: changes
            .filter((c) => changePhase(c) === 'decisa' || changePhase(c) === 'in_produzione')
            .sort((a, b) => decidedOn(b).localeCompare(decidedOn(a)))
            .slice(0, decisions),
    };
}

// Pagina «Modifiche»: ordine dei gruppi di schede (docs/proposte/riordino-test.md §3).
export const PHASE_ORDER: ChangePhase[] = ['in_misura', 'misurata', 'decisa', 'in_produzione', 'in_coda'];

// Schede raggruppate per fase, nell'ordine sopra; i gruppi vuoti non compaiono.
// Fase dal file, ricavata per i file vecchi (changePhase).
export function phaseGroups(changes: Change[]): { phase: ChangePhase; changes: Change[] }[] {
    return PHASE_ORDER
        .map((phase) => ({ phase, changes: changes.filter((c) => changePhase(c) === phase) }))
        .filter((group) => group.changes.length > 0);
}

// «Dati delle 09:15 · prossimo aggiornamento verso le 09:24»: null se il file non ha l'ora dei dati.
export function dataFreshness(
    dataFrom: string | null | undefined, nextUpdate: string | null | undefined, locale: string, now: Date = new Date(),
): { data: string; next: string | null } | null {
    const data = clock(dataFrom, locale, now);
    return data ? { data, next: clock(nextUpdate, locale, now) } : null;
}

// Verifiche del simulatore con un nome in parole semplici (i18n-research `experiments.check.*`);
// le altre si mostrano col nome tecnico, come ripiego.
export const KNOWN_CHECKS = ['closing_question', 'hold_closing_question', 'stage_announced', 'missing_stage_content'] as const;
export type KnownCheck = (typeof KNOWN_CHECKS)[number];

export function knownCheck(name: string | null | undefined): KnownCheck | null {
    return name && (KNOWN_CHECKS as readonly string[]).includes(name) ? (name as KnownCheck) : null;
}

// Cella della tabella della scheda: «prima→dopo» senza conteggi né segni di percentuale
// (69% (222) → 72% (224) diventa 69→72); per il confronto diretto le tre dimensioni,
// ascolto·chiarezza·autonomia, dalla coppia se c'è, altrimenti dalla misura scritta.
export function compactMeasure(criterion: Criterion, confronto?: ChangePair['confronto']): string {
    if (criterion.tipo === 'confronto_min') {
        const cells = confronto ? DIMS.map((d) => confronto[d]?.vinti) : null;
        if (cells?.some((v) => typeof v === 'number')) {
            return cells.map((v) => (typeof v === 'number' ? String(Math.round(v * 100)) : '–')).join('·');
        }
        const written = (criterion.valore_misurato ?? '').replace(/%/g, '').split('·').map((v) => v.trim()).filter(Boolean);
        return written.length ? written.join('·') : '–';
    }
    const shown = (criterion.valore_misurato ?? '').replace(/\s*\([^)]*\)/g, '').replace(/%/g, '').replace(/\s*→\s*/g, '→').trim();
    return shown || '–';
}

// Freccia dall'esito a tre valori: il verso dice dove va il numero (giù è meglio per le quote,
// su per il confronto diretto); «same» se non si distingue o il calo richiesto non c'è. null nei file vecchi.
export function criterionArrow(criterion: Criterion): 'down' | 'up' | 'same' | null {
    if (!criterion.esito) return null;
    if (criterion.esito === 'non_si_distingue' || criterion.riduzione_raggiunta === false) return 'same';
    const higherIsBetter = criterion.tipo === 'confronto_min';
    return (criterion.esito === 'migliora') === higherIsBetter ? 'up' : 'down';
}

// Scheda leggibile (#1228): che cosa vale una modifica per un modello, in una parola,
// ricavato dagli esiti per criterio. Funziona se un effetto cercato migliora (o, senza
// effetti cercati, un criterio qualsiasi) e niente peggiora. File vecchi senza esito: la regola vecchia.
export type PairResult = 'works' | 'worse' | 'none' | 'stopped' | 'fails' | 'unknown';

const improves = (c: Criterion) => c.esito === 'migliora' && c.riduzione_raggiunta !== false;

export function pairResult(pair: ChangePair): PairResult {
    if (pair.pochi_dati || pairState(pair) === 'fermata') return 'stopped';
    const read = pair.criteri.filter((c) => c.esito !== undefined && c.esito !== null);
    if (read.length === 0) {
        const verdict = pairVerdict(pair);
        return verdict === 'passed' ? 'works' : verdict === 'failed' ? 'fails' : 'unknown';
    }
    if (read.some((c) => c.esito === 'peggiora')) return 'worse';
    const sought = read.filter((c) => c.ruolo === 'principale');
    return (sought.length ? sought : read).some(improves) ? 'works' : 'none';
}

// Nome del modello senza «senza/con ragionamento», solo se i nomi restano distinti.
export function modelLabels(pairs: ChangePair[]): string[] {
    const short = pairs.map((p) => p.etichetta.replace(/\s+(senza|con) ragionamento$/i, '').trim() || p.etichetta);
    return new Set(short).size === short.length ? short : pairs.map((p) => p.etichetta);
}

export interface ChangeHeadline {
    unit: 'models' | 'fixes';
    works: number;
    // Modelli (o metriche) con dati sufficienti: il denominatore dell'esito.
    measured: number;
    stopped: number;
    worse: { model: string; criterion: Criterion }[];
    provisional: boolean;
    // Posizione sul semaforo comune (0 peggio … 1 meglio); null se neutro.
    position: number | null;
}

// L'esito unico della scheda: su quanti modelli funziona e che cosa peggiora dove.
// Stessa scala dei verdetti: funziona 1, in parte 0.65, nessun effetto 0.5, peggiora 0–0.35.
export function changeHeadline(change: Change): ChangeHeadline {
    const provisional = isProvisional(change);
    if (change.tipo === 'correzione') {
        const read = (change.metriche ?? []).filter((m) => m.verdetto !== 'in_misura' && m.verdetto !== 'fermata');
        const works = read.filter((m) => m.verdetto === 'funziona').length;
        const position = provisional || read.length === 0 ? null : works === read.length ? 1 : works > 0 ? 0.65 : 0;
        return { unit: 'fixes', works, measured: read.length, stopped: (change.metriche ?? []).length - read.length, worse: [], provisional, position };
    }
    const labels = modelLabels(change.coppie);
    const results = change.coppie.map(pairResult);
    const worse = change.coppie.flatMap((pair, i) => (results[i] === 'worse'
        ? pair.criteri.filter((c) => c.esito === 'peggiora').map((criterion) => ({ model: labels[i], criterion }))
        : []));
    const measured = results.filter((r) => r !== 'stopped').length;
    const works = results.filter((r) => r === 'works').length;
    let position: number | null = null;
    if (!provisional && measured > 0) {
        if (worse.length) position = works > 0 ? 0.35 : 0;
        else if (results.includes('fails')) position = works > 0 ? 0.35 : 0;
        else position = works === measured ? 1 : works > 0 ? 0.65 : 0.5;
    }
    return { unit: 'models', works, measured, stopped: results.length - measured, worse, provisional, position };
}

// «Prossimo passo»: la riprova scritta con la decisione; il testo a mano della scheda solo
// finché la modifica è in coda. In misura vale la fine prevista, a blocchi finiti il testo è scaduto.
export function nextStep(change: Change): string | null {
    if (change.esito?.riprova) return change.esito.riprova;
    return changePhase(change) === 'in_coda' ? change.scheda?.decisione?.testo ?? null : null;
}

// Colonna del confronto diretto in più quando nessun criterio lo legge ma i dati ci sono.
export function directColumn(change: Change): boolean {
    if (change.coppie.some((p) => p.criteri.some((c) => c.tipo === 'confronto_min'))) return false;
    return change.coppie.some((p) => DIMS.some((d) => typeof p.confronto[d]?.vinti === 'number'));
}

// Punteggio 0-100 del giudice, prima → dopo, per modello; null se nessuna coppia lo ha.
export function judgeScores(pairs: ChangePair[]): ({ before: number; after: number } | null)[] | null {
    const scores = pairs.map((p) => (typeof p.valori_prima.assoluto === 'number' && typeof p.valori_dopo.assoluto === 'number'
        ? { before: Math.round(p.valori_prima.assoluto), after: Math.round(p.valori_dopo.assoluto) } : null));
    return scores.some(Boolean) ? scores : null;
}
