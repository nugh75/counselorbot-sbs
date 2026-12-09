// Pagine «Ricerca» (#1140): italiano e inglese. Le altre lingue leggono
// l'inglese, come il resto dell'interfaccia quando manca una traduzione.
type Localized = readonly [string, string];

const texts = {
    'evaluations.title': ['Valutazioni', 'Evaluations'],
    'evaluations.subtitle': [
        'Il tuo giudizio su casi presi dalle chat simulate. Ognuno vede solo le proprie risposte; l’esportazione è anonima.',
        'Your judgement on cases taken from simulated chats. Everyone sees only their own answers; the export is anonymous.',
    ],
    'evaluations.empty': ['Nessuna prova da valutare per ora.', 'No task to evaluate for now.'],
    'evaluations.unavailable': ['Pagina non disponibile.', 'Page not available.'],
    'evaluations.loadError': ['Caricamento non riuscito. Riprova.', 'Loading failed. Try again.'],
    'evaluations.retry': ['Riprova', 'Try again'],
    'evaluations.progress': ['{done} segnati su {total}', '{done} marked out of {total}'],
    'evaluations.open': ['Apri', 'Open'],
    'evaluations.resume': ['Riprendi', 'Resume'],
    'evaluations.back': ['Tutte le prove', 'All tasks'],
    'evaluations.case': ['Caso {n} di {total}', 'Case {n} of {total}'],
    'evaluations.cases': ['Casi', 'Cases'],
    'evaluations.caseDot': ['Caso {n}: {state}', 'Case {n}: {state}'],
    'evaluations.state.done': ['segnato', 'marked'],
    'evaluations.state.draft': ['iniziato', 'started'],
    'evaluations.state.todo': ['da fare', 'to do'],
    'evaluations.previous': ['Caso precedente', 'Previous case'],
    'evaluations.next': ['Caso successivo', 'Next case'],
    'evaluations.context': ['Contesto', 'Context'],
    'evaluations.items': ['Voci', 'Items'],
    'evaluations.note': ['Nota (facoltativa)', 'Note (optional)'],
    'evaluations.markNext': ['Segnato · avanti', 'Marked · next'],
    'evaluations.saving': ['Salvataggio…', 'Saving…'],
    'evaluations.saved': ['Salvato', 'Saved'],
    'evaluations.saveError': ['Salvataggio non riuscito: riprova con un altro clic.', 'Save failed: click again to retry.'],
    'evaluations.allDone': ['Hai segnato tutti i casi di questa prova. Grazie!', 'You have marked every case of this task. Thank you!'],
} as const satisfies Record<string, Localized>;

export type ResearchTextKey = keyof typeof texts;

export function researchText(lang: string, key: ResearchTextKey, values: Record<string, string | number> = {}): string {
    const text = texts[key][lang === 'it' ? 0 : 1];
    return Object.entries(values).reduce<string>((result, [name, value]) => result.replaceAll(`{${name}}`, String(value)), text);
}
