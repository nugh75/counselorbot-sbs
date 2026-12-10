// Prove di valutazione (#1140): forma dei dati di /research/evaluations e
// regole pure della pagina, testate senza browser.

export interface EvaluationAction {
    key: string;
    label: string;
}

// Voto su una scala (es. 1–5) per ogni criterio: ascolto, chiarezza, autonomia, complessivo.
export interface EvaluationScale {
    key: string;
    points: number;
    labels: string[];
    criteria: { key: string; label: string; help: string }[];
}

export interface EvaluationNotebookField {
    label: string;
    value: string;
}

export interface EvaluationProfileFactor {
    code: string;
    name: string;
    score: number;
    max_score: number;
    band: string;
    inverted: boolean;
}

export interface EvaluationHistoryTurn {
    n: number;
    role: 'assistant' | 'user';
    step: string;
    text: string;
}

export interface EvaluationCase {
    id: string;
    meta: Record<string, string | number | boolean | null>;
    blocks: { label: string; text: string; markdown: boolean }[];
    items: string[];
    notebook?: EvaluationNotebookField[];
    profile?: EvaluationProfileFactor[];
    history?: EvaluationHistoryTurn[];
}

export function partitionCaseBlocks(blocks: EvaluationCase['blocks']): {
    profileBlocks: EvaluationCase['blocks'];
    contextBlocks: EvaluationCase['blocks'];
    exchangeBlocks: EvaluationCase['blocks'];
} {
    const profileBlocks: EvaluationCase['blocks'] = [];
    const contextBlocks: EvaluationCase['blocks'] = [];
    const exchangeBlocks: EvaluationCase['blocks'] = [];
    for (const block of blocks) {
        const lower = (block.label || '').toLowerCase();
        if (lower.startsWith('profilo ')) profileBlocks.push(block);
        else if (lower.includes('turno precedente') || lower.includes('(contesto)')) contextBlocks.push(block);
        else exchangeBlocks.push(block);
    }
    if (exchangeBlocks.length === 0 && contextBlocks.length > 0) {
        return { profileBlocks, contextBlocks: [], exchangeBlocks: contextBlocks };
    }
    return { profileBlocks, contextBlocks, exchangeBlocks };
}

export interface EvaluationTaskSummary {
    source?: 'simulated' | 'user';
    id: string;
    title: string;
    description: string;
    total: number;
    started: number;
    done: number;
}

// Payload salvato: le chiavi delle azioni della prova (es. `drop`, `best`, `voti`),
// più `note` e `done`.
export type EvaluationAnswer = Record<string, string[] | string | boolean | Record<string, number> | null | undefined>;

export interface EvaluationTask {
    source?: 'simulated' | 'user';
    id: string;
    title: string;
    description: string;
    cases: EvaluationCase[];
    actions: { multi: EvaluationAction | null; single: EvaluationAction | null; scale?: EvaluationScale | null };
    note: boolean;
    answers: Record<string, EvaluationAnswer>;
}

export const ABSTAIN_VOTE = 0;

export type CaseState = 'done' | 'draft' | 'todo';

export function isSkipped(answer: EvaluationAnswer | undefined): boolean {
    return answer?.skipped === true;
}

export function caseState(answer: EvaluationAnswer | undefined): CaseState {
    if (!answer) return 'todo';
    return answer.done === true ? 'done' : 'draft';
}

export function multiChoice(answer: EvaluationAnswer | undefined, action: EvaluationAction | null): string[] {
    const value = action ? answer?.[action.key] : undefined;
    return Array.isArray(value) ? value : [];
}

export function singleChoice(answer: EvaluationAnswer | undefined, action: EvaluationAction | null): string | null {
    const value = action ? answer?.[action.key] : undefined;
    return typeof value === 'string' ? value : null;
}

// Una voce non può essere tolta e messa in alto insieme: l'ultima scelta vince.
export function toggleMulti(task: EvaluationTask, answer: EvaluationAnswer | undefined, item: string): EvaluationAnswer {
    const { multi, single } = task.actions;
    if (!multi) return { ...answer };
    const chosen = multiChoice(answer, multi);
    const next: EvaluationAnswer = {
        ...answer,
        [multi.key]: chosen.includes(item) ? chosen.filter((value) => value !== item) : [...chosen, item],
    };
    delete next.skipped;
    if (single && singleChoice(answer, single) === item) next[single.key] = null;
    return next;
}

export function toggleSingle(task: EvaluationTask, answer: EvaluationAnswer | undefined, item: string): EvaluationAnswer {
    const { multi, single } = task.actions;
    if (!single) return { ...answer };
    const next: EvaluationAnswer = { ...answer, [single.key]: singleChoice(answer, single) === item ? null : item };
    delete next.skipped;
    if (multi) next[multi.key] = multiChoice(answer, multi).filter((value) => value !== item);
    return next;
}

// Dopo «Segnato · avanti»: il primo caso non segnato dopo l'attuale, poi
// dall'inizio; se sono tutti segnati, il successivo (o l'ultimo).
export function nextCaseIndex(task: EvaluationTask, current: number): number {
    const count = task.cases.length;
    for (let step = 1; step < count; step += 1) {
        const index = (current + step) % count;
        if (caseState(task.answers[task.cases[index].id]) !== 'done') return index;
    }
    return Math.min(current + 1, count - 1);
}

// Dove riaprire una prova: il primo caso non segnato.
export function firstOpenCase(task: EvaluationTask): number {
    const index = task.cases.findIndex((item) => caseState(task.answers[item.id]) !== 'done');
    return index < 0 ? 0 : index;
}

export function scaleVotes(answer: EvaluationAnswer | undefined, scale: EvaluationScale | null | undefined): Record<string, number> {
    const value = scale ? answer?.[scale.key] : undefined;
    return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
}

// Un clic sul voto già dato lo toglie; 0 indica «Non rispondo»; voti fuori scala o criteri sconosciuti non cambiano nulla.
export function setVote(task: EvaluationTask, answer: EvaluationAnswer | undefined, criterion: string, vote: number): EvaluationAnswer {
    const scale = task.actions.scale;
    if (!scale || !scale.criteria.some((c) => c.key === criterion) || vote < ABSTAIN_VOTE || vote > scale.points) return { ...answer };
    const votes = { ...scaleVotes(answer, scale) };
    if (votes[criterion] === vote) delete votes[criterion];
    else votes[criterion] = vote;
    const next: EvaluationAnswer = { ...answer, [scale.key]: votes };
    delete next.skipped;
    return next;
}

// Segna l'intero caso come «Non rispondo» (completato senza giudizi, escluso dal calcolo di accordo).
export function abstainCase(task: EvaluationTask, answer: EvaluationAnswer | undefined): EvaluationAnswer {
    const next: EvaluationAnswer = { skipped: true, done: true };
    if (typeof answer?.note === 'string' && answer.note.trim()) next.note = answer.note;
    if (task.actions.multi) next[task.actions.multi.key] = [];
    if (task.actions.single) next[task.actions.single.key] = null;
    if (task.actions.scale) next[task.actions.scale.key] = {};
    return next;
}

// Un caso con la scala si segna quando ha tutti i voti (o 0 = non rispondo), oppure se l'intero caso è skipped.
export function canMark(task: EvaluationTask, answer: EvaluationAnswer | undefined): boolean {
    if (isSkipped(answer)) return true;
    const scale = task.actions.scale;
    if (!scale) return true;
    const votes = scaleVotes(answer, scale);
    return scale.criteria.every((c) => typeof votes[c.key] === 'number');
}

export interface CalibrationCriterion {
    key: string;
    label: string;
    distribution: Record<string, number>;
    abstained?: number;
    inter_rater_pairs: number;
    inter_rater_exact: number | null;
    inter_rater_close: number | null;
    judge_cases: number;
    judge_agreement: number | null;
    judge_exact: number | null;
}

export interface CalibrationDisagreement {
    case_id: string;
    criterion: string;
    criterion_label: string;
    human_label: string;
    judge_label: string;
    folder?: string | null;
    file?: string | null;
    turn?: number | null;
    instrument?: string | null;
    step?: string | null;
}

export interface CalibrationSummary {
    available: boolean;
    reason?: 'complete_first' | 'no_scale';
    done?: number;
    total?: number;
    task_id?: string;
    evaluators?: number;
    cases_total?: number;
    judge_model?: string | null;
    criteria?: CalibrationCriterion[];
    disagreements?: CalibrationDisagreement[];
}
