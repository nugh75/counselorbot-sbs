import type { Lang } from './i18n';

type Localized = readonly [string, string, string, string, string, string];
const languages: readonly Lang[] = ['it', 'en', 'es', 'fr', 'de', 'sv'];

const texts = {
    title: ['Strumenti', 'Tools', 'Herramientas', 'Outils', 'Werkzeuge', 'Verktyg'],
    preview: [
        'Anteprima degli strumenti attivi per questa classe.',
        'Preview of the tools active for this class.',
        'Vista previa de las herramientas activas para esta clase.',
        'Aperçu des outils actifs pour cette classe.',
        'Vorschau der für diese Klasse aktiven Werkzeuge.',
        'Förhandsvisning av de verktyg som är aktiva för den här klassen.',
    ],
    empty: [
        'Nessuno strumento attivo per questa classe.',
        'No tools are active for this class.',
        'No hay herramientas activas para esta clase.',
        'Aucun outil n’est actif pour cette classe.',
        'Für diese Klasse ist kein Werkzeug aktiv.',
        'Inga verktyg är aktiva för den här klassen.',
    ],
} satisfies Record<string, Localized>;

const languageIndex = (lang: Lang) => Math.max(0, languages.indexOf(lang));
export const classToolsTexts = texts;
export type ClassToolsTextKey = keyof typeof texts;
export const classToolsText = (lang: Lang, key: ClassToolsTextKey) => texts[key][languageIndex(lang)];
