// Prove di valutazione (#1140): forma dei dati di /research/evaluations e
// regole pure della pagina, testate senza browser.

export interface EvaluationAction {
    key: string;
    label: string;
}

export interface EvaluationCase {
    id: string;
    meta: Record<string, string | number | boolean | null>;
    blocks: { label: string; text: string; markdown: boolean }[];
    items: string[];
}

export interface EvaluationTaskSummary {
    id: string;
    title: string;
    description: string;
    total: number;
    started: number;
    done: number;
}

// Payload salvato: le chiavi delle azioni della prova (es. `drop`, `best`),
// più `note` e `done`.
export type EvaluationAnswer = Record<string, string[] | string | boolean | null | undefined>;

export interface EvaluationTask {
    id: string;
    title: string;
    description: string;
    cases: EvaluationCase[];
    actions: { multi: EvaluationAction | null; single: EvaluationAction | null };
    note: boolean;
    answers: Record<string, EvaluationAnswer>;
}

export type CaseState = 'done' | 'draft' | 'todo';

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
    if (single && singleChoice(answer, single) === item) next[single.key] = null;
    return next;
}

export function toggleSingle(task: EvaluationTask, answer: EvaluationAnswer | undefined, item: string): EvaluationAnswer {
    const { multi, single } = task.actions;
    if (!single) return { ...answer };
    const next: EvaluationAnswer = { ...answer, [single.key]: singleChoice(answer, single) === item ? null : item };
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
