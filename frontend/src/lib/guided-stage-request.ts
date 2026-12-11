// Tappe a scelta (#1230): lo studente nomina la tappa a cui vuole passare
// («passiamo alla dimensione sociale») e il percorso ci va direttamente,
// invece di prendere la tappa successiva in ordine. Il riconoscimento è
// deterministico (nessuna decisione del modello): parole chiave per tappa in
// tutte le lingue dell'interfaccia, più l'etichetta mostrata allo studente.
// Le parole chiave coprono le etichette `label_i18n` di ogni lingua: lo
// verifica il test leggendo le etichette del backend.

// Radici normalizzate (minuscole, senza accenti), confrontate con l'inizio di
// una parola del messaggio: «emozion» riconosce «emozioni» ed «emozionale».
const ELABORATION = ['elabora', 'organizzazion', 'organisation', 'organization', 'organizacion', 'organisering', 'verarbeit', 'bearbet', 'processing'];
const SELF_CONTROL = [
    'autocontrol', 'self control', 'selfcontrol', 'selbstkontroll', 'sjalvkontroll',
    'autoregola', 'autoregula', 'autorregula', 'self regula', 'selfregula', 'selbstregul', 'sjalvregler',
    'attenzion', 'attention', 'atencion', 'aufmerksam', 'uppmarksam',
    'concentrazion', 'concentration', 'concentracion', 'konzentration', 'koncentration',
];
const MOTIVATION = ['motivaz', 'motivation', 'motivacion', 'motivat', 'motivier', 'motivera'];
const COMPETENCE = ['competenz', 'competence', 'competencia', 'kompetenz', 'kompetens'];
const EMOTIONS = ['emozion', 'emotiv', 'emotion', 'emocion', 'gefuhl', 'gefuehl', 'kansl', 'ansia', 'ansiet', 'ansied', 'anxiet', 'angst', 'angest'];
const ATTRIBUTION = ['attribu', 'atribu', 'causal', 'kausal'];
const SOCIAL = ['social', 'sozial', 'interpersonal', 'relazion', 'relacion'];

export const STAGE_KEYWORDS: Record<string, readonly string[]> = {
    'sl-elaboration': ELABORATION,
    'sl-selfcontrol': SELF_CONTROL,
    'sl-motivation': MOTIVATION,
    'sl-emotions': EMOTIONS,
    'sl-attribution': ATTRIBUTION,
    'sl-social': SOCIAL,
    'qsar-processing': ELABORATION,
    'qsar-selfcontrol': SELF_CONTROL,
    'qsar-motivation': [...MOTIVATION, ...COMPETENCE],
    'qsar-emotions': EMOTIONS,
    'qsar-attributions': ATTRIBUTION,
};

// Richiesta di cambiare tappa. Una voce che finisce con lo spazio vale solo
// come parola intera («passa», non «passato»).
const CHANGE_WORDS = [
    // it
    'passiamo', 'passare', 'passerei', 'passa ', 'passi ', 'andiamo', 'andare a', 'vai a', 'vai su', 'spostiamo', 'spostarci',
    'cambiamo', 'cambiare tappa', 'cambiare argomento', 'cambia tappa', 'parliamo', 'parlare d', 'affrontiamo',
    'saltiamo', 'saltare', 'torniamo', 'tornare a', 'tappa',
    // en
    'move on', 'move to', 'lets move', 'let s move', 'go to', 'go on to', 'lets go', 'let s go', 'switch', 'skip',
    'talk about', 'discuss', 'jump', 'focus on', 'go back', 'stage', 'step',
    // es
    'pasemos', 'pasar a', 'vamos a', 'ir a ', 'ir al ', 'cambiemos', 'cambiar de', 'hablemos', 'hablar de', 'saltemos', 'volvamos', 'etapa',
    // fr
    'passons', 'passer a', 'passer au', 'allons', 'aller a', 'aller au', 'changeons', 'parlons', 'parler d', 'sautons', 'revenons', 'etape',
    // de
    'gehen wir', 'lass uns', 'lasst uns', 'wechseln', 'wechsle', 'sprechen wir', 'sprechen uber', 'reden wir', 'reden uber', 'springen', 'machen wir', 'etappe',
    // sv
    'ga till', 'ga vidare', 'lat oss', 'byta till', 'byt till', 'prata om', 'hoppa', 'vi tar', 'steg',
];

// «Avanti» senza nome di tappa resta il passo in ordine di oggi.
const GENERIC_NEXT = ['avanti', 'prossim', 'successiv', 'next', 'siguiente', 'proxim', 'suivant', 'prochain', 'weiter', 'nachst', 'naechst', 'nasta', 'vidare', 'continu'];

export function normalizeStageText(text: string): string {
    return ` ${text
        .toLowerCase()
        .normalize('NFD')
        .replace(/\p{M}/gu, '')
        .replace(/ß/g, 'ss')
        .replace(/[^a-z0-9]+/g, ' ')
        .trim()} `;
}

const hasAny = (normalized: string, words: readonly string[]) => words.some(word => normalized.includes(` ${word}`));

// L'etichetta mostrata («3.6 Dimensione Sociale») senza numero d'ordine.
const labelPhrase = (label: string | undefined) => (label ? normalizeStageText(label).replace(/^(?: \d+)+/, '').trim() : '');

export function stageMentioned(normalized: string, stageId: string, label?: string): boolean {
    const phrase = labelPhrase(label);
    if (phrase && normalized.includes(` ${phrase} `)) return true;
    return hasAny(normalized, STAGE_KEYWORDS[stageId] ?? []);
}

export type StageRequest = { mode: 'jump'; target: string } | { mode: 'choose'; options: string[] } | null;

export interface StageRequestInput {
    phases: readonly string[];
    freeIds: readonly string[];
    covered: readonly string[];
    current: string;
    message: string;
    accepted?: boolean;
    labels?: Record<string, string | undefined>;
}

// Dove porta il messaggio dello studente quando la tappa si chiude.
// - Vale da una tappa libera o da una tappa di apertura quando l'apertura è
//   tutta svolta (le letture del profilo restano fisse).
// - Una sola tappa libera riconosciuta (diversa dalla corrente) e richiesta di
//   cambiare tappa, o messaggio brevissimo: si va lì.
// - Richiesta di cambiare tappa con nome ambiguo o non riconosciuto: si
//   scelgono le tappe rimaste.
// - Altrimenti null: resta il comportamento di `nextTargets`.
// Le tappe saltate non diventano fatte: restano mancanti.
export function stageRequest({ phases, freeIds, covered, current, message, accepted = true, labels = {} }: StageRequestInput): StageRequest {
    const free = freeIds.filter(id => phases.includes(id));
    if (!free.length || !accepted || !message.trim()) return null;
    const done = new Set(covered);
    if (!free.includes(current)) {
        const firstFree = Math.min(...free.map(id => phases.indexOf(id)));
        const index = phases.indexOf(current);
        if (index < 0 || index >= firstFree || !phases.slice(0, firstFree).every(id => id === current || done.has(id))) return null;
    }
    const text = normalizeStageText(message);
    const named = free.filter(id => id !== current && stageMentioned(text, id, labels[id]));
    const asks = hasAny(text, CHANGE_WORDS);
    const short = text.trim().split(' ').length <= 4;
    if (named.length === 1 && (asks || short)) return { mode: 'jump', target: named[0] };
    if (!asks || (named.length === 0 && hasAny(text, GENERIC_NEXT))) return null;
    const options = free.filter(id => id !== current && !done.has(id));
    return options.length ? { mode: 'choose', options } : null;
}
