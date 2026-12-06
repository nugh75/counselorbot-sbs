// Pagina «Modifiche» (Ricerca): forma di GET /research/experiments e regole pure
// della pagina, testate senza browser. I dati arrivano da `esperimenti/modifiche.json`
// (scripts/experiment_rows.py delle chat simulate): per ogni modifica al counselor
// le coppie di varianti prima/dopo, misurate con lo stesso metro della Classifica.

export type CriterionType = 'bloccanti_max' | 'bloccanti_non_peggio' | 'confronto_min' | 'tempo_max' | 'difetto_ridotto';

export interface Criterion {
    tipo: CriterionType;
    valore?: number;
    difetto?: string;
    superato: boolean | null;
    valore_misurato: string;
}

export interface Side {
    turni: number;
    bloccanti: number | null;
    // Intervallo di Wilson al 95% sulla quota di bloccanti.
    bloccanti_min?: number | null;
    bloccanti_max?: number | null;
    difetti: Record<string, number>;
    secondi: number | null;
}

export type Dimension = 'listen' | 'clarity' | 'autonomy';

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
    superata: boolean | null;
}

export interface Change {
    id: string;
    data: string;
    titolo: string;
    cosa_cambia: string;
    pr: number | null;
    stato?: string;
    regola_fissata: 'prima' | 'dopo';
    regola_fonte?: string;
    cartella?: string;
    coppie: ChangePair[];
}

export interface Experiments {
    available: boolean;
    changes: Change[];
    judge?: string | null;
    version?: string | null;
    meta: { label: string; value: string; type?: string }[];
}

export type Verdict = 'passed' | 'failed' | 'few' | 'unknown';

export function pairVerdict(pair: ChangePair): Verdict {
    if (pair.pochi_dati) return 'few';
    if (pair.superata === null) return 'unknown';
    return pair.superata ? 'passed' : 'failed';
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
