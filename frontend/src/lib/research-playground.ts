// «Prova chat» (#1232, #1234): il segno della sessione e la configurazione di
// prova scelta sulla pagina /ricerca/prova. Vivono solo nella sessione del
// browser; la configurazione arriva al backend in un solo header,
// `X-Research-Config`, aggiunto a ogni chiamata dell'app solo col segno attivo.
// Il backend la applica solo sull'istanza di test e per lo staff, e la ignora
// se non è una combinazione provata nei blocchi: nessuna scrittura nel DB.
// Nessun import: auth.ts lo legge e research-access.ts dipende da auth.ts.

export const PLAYGROUND_HEADER = 'X-Research-Config';
// Rotte della chat che il segno lascia aperte sull'istanza solo ricerca
// (research-access.ts) e dove compare la barra della prova.
export const PLAYGROUND_CHAT_PATHS: readonly string[] = ['/', '/counselor', '/inizia'];
const PLAYGROUND_FLAG = 'cb-research-playground';
const PLAYGROUND_CHOICE = 'cb-research-playground-config';

export type Reasoning = 'on' | 'off';

export interface TestedModel {
    provider: string;
    model: string;
    reasoning: Reasoning;
}

export interface PlaygroundChoice {
    // null = il modello del counselor.
    model: TestedModel | null;
    directives: string[];
    instrument?: string;
    counselorId?: number | null;
    counselorName?: string;
    // Scorciatoia da un esperimento: quale lato si sta provando.
    experiment?: { id: string; side: 'before' | 'after' } | null;
}

export type FlagStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;
const sessionStore = (): FlagStorage | null => (typeof window === 'undefined' ? null : window.sessionStorage);

export function playgroundActive(storage: FlagStorage | null = sessionStore()): boolean {
    try { return storage?.getItem(PLAYGROUND_FLAG) === '1'; } catch { return false; }
}

// Spento, il segno si porta via anche la configurazione: la chat torna normale.
export function setPlaygroundActive(active: boolean, storage: FlagStorage | null = sessionStore()): void {
    try {
        if (active) storage?.setItem(PLAYGROUND_FLAG, '1');
        else {
            storage?.removeItem(PLAYGROUND_FLAG);
            storage?.removeItem(PLAYGROUND_CHOICE);
        }
    } catch { /* storage non disponibile: il redirect resta quello di sempre */ }
}

function isTestedModel(value: unknown): value is TestedModel {
    if (!value || typeof value !== 'object') return false;
    const row = value as Record<string, unknown>;
    return typeof row.provider === 'string' && typeof row.model === 'string' && (row.reasoning === 'on' || row.reasoning === 'off');
}

export function playgroundChoiceRaw(storage: FlagStorage | null = sessionStore()): string | null {
    try { return storage?.getItem(PLAYGROUND_CHOICE) ?? null; } catch { return null; }
}

export function readPlaygroundChoice(storage: FlagStorage | null = sessionStore()): PlaygroundChoice | null {
    try {
        const raw = playgroundChoiceRaw(storage);
        if (!raw) return null;
        const data = JSON.parse(raw) as Partial<PlaygroundChoice>;
        const directives = Array.isArray(data.directives) ? data.directives.filter((key): key is string => typeof key === 'string') : [];
        return { ...data, model: isTestedModel(data.model) ? data.model : null, directives };
    } catch {
        return null;
    }
}

export function savePlaygroundChoice(choice: PlaygroundChoice, storage: FlagStorage | null = sessionStore()): void {
    try { storage?.setItem(PLAYGROUND_CHOICE, JSON.stringify(choice)); } catch { /* resta la chat normale */ }
}

// Valore dell'header, o null: solo col segno attivo e una scelta salvata.
export function playgroundHeaderValue(storage: FlagStorage | null = sessionStore()): string | null {
    if (!playgroundActive(storage)) return null;
    const choice = readPlaygroundChoice(storage);
    if (!choice) return null;
    const body: { model?: TestedModel; directives: string[] } = { directives: choice.directives };
    if (choice.model) body.model = { provider: choice.model.provider, model: choice.model.model, reasoning: choice.model.reasoning };
    return JSON.stringify(body);
}

export function applyPlaygroundHeader(headers: Headers, storage: FlagStorage | null = sessionStore()): Headers {
    const value = playgroundHeaderValue(storage);
    if (value) headers.set(PLAYGROUND_HEADER, value);
    return headers;
}

export function sameModel(a: TestedModel | null | undefined, b: TestedModel | null | undefined): boolean {
    return Boolean(a && b && a.provider === b.provider && a.model === b.model && a.reasoning === b.reasoning);
}

// `reasoning`: le parole per on/off nella lingua della pagina.
export function modelLabel(model: TestedModel, reasoning: Record<Reasoning, string>): string {
    const provider = model.provider === 'ollama' ? '' : ` (${model.provider})`;
    return `${model.model}${provider} · ${reasoning[model.reasoning]}`;
}

// --- Elenco dal backend (GET /api/research/playground) --------------------------

export interface PlaygroundExperimentRef {
    id: string;
    title: string;
    verdict: string | null;
    outcome: string | null;
}

export interface PlaygroundCatalog {
    models: (TestedModel & { blocks: number; last: string | null })[];
    directives: { key: string; experiments: PlaygroundExperimentRef[] }[];
    experiments: (PlaygroundExperimentRef & { key: string | null; models: TestedModel[] })[];
}

// Scorciatoia: un esperimento precompila modello e lato. «Prima» = chiave spenta,
// «dopo» = chiave accesa; senza chiave non c'è un interruttore da riprodurre.
export function choiceFromExperiment(
    experiment: PlaygroundCatalog['experiments'][number],
    side: 'before' | 'after',
    current: PlaygroundChoice,
): PlaygroundChoice {
    const others = current.directives.filter((key) => key !== experiment.key);
    const directives = experiment.key && side === 'after' ? [...others, experiment.key] : others;
    const keepModel = experiment.models.some((model) => sameModel(model, current.model));
    return {
        ...current,
        model: keepModel ? current.model : (experiment.models[0] ?? current.model),
        directives,
        experiment: { id: experiment.id, side },
    };
}

// --- Barra a chat aperta -------------------------------------------------------


export function showPlaygroundBar(pathname: string | null, storage: FlagStorage | null = sessionStore()): boolean {
    return Boolean(pathname && PLAYGROUND_CHAT_PATHS.includes(pathname) && playgroundActive(storage));
}

export interface PlaygroundBarLabels {
    counselorFallback: string;
    modelCounselor: string;
    reasoning: Record<Reasoning, string>;
}

// Le tre voci della barra: counselor, modello, istruzioni accese (vuoto = nessuna).
export function playgroundSummary(choice: PlaygroundChoice | null, labels: PlaygroundBarLabels) {
    return {
        counselor: choice?.counselorName || labels.counselorFallback,
        model: choice?.model ? modelLabel(choice.model, labels.reasoning) : labels.modelCounselor,
        directives: choice?.directives ?? [],
    };
}
