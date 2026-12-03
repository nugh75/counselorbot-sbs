import qpccFactors from './qpcc-schema.json' with { type: 'json' };
// Questionnaire Configuration
// This file defines all available questionnaires and their configurations

import type { InstrumentSummary } from './instruments-api';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { instrumentName, instrumentDescription } from './instruments-api.ts';

export type QuestionnaireType =
    | 'QSA'
    | 'QSAr'
    | 'QPCS'
    | 'QPCC'
    | 'ZTPI'
    | 'QAP'
    | 'SAVICKAS'
    | 'EVENTO_STUDIO'
    | 'EVENTO_PROFESSIONALE'
    | 'FUTURO'
    | 'OBIETTIVO_STUDIO'
    | 'OBIETTIVO_DOCENZA'
    | 'IDEA'
    | (string & {});

export type QuestionnaireIcon = 'chart' | 'clipboard' | 'target' | 'lightbulb' | 'clock' | 'compass' | 'briefcase';

export interface QuestionnaireConfig {
    id: QuestionnaireType;
    name: string;
    fullName: string;
    description: string;
    factorPrefix: string[];  // e.g., ['C', 'A'] for cognitive and affective
    factors: FactorDefinition[];
    invertedFactors: string[];
    color: string;
    icon: QuestionnaireIcon;
    // Agent-only questionnaires are conducted entirely by the AI in chat:
    // no score-input form, no numeric factors (factors/factorPrefix empty).
    agentOnly?: boolean;
}

export interface FactorDefinition {
    code: string;
    name: string;
    description: string;
    lowLabel: string;
    midLabel: string;
    highLabel: string;
}

// Factor definitions for QSA (already implemented)
const QSA_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'C1', name: 'Strategie elaborative', description: 'Capacità di elaborare le informazioni', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C2', name: 'Autoregolazione', description: 'Capacità di regolare il proprio studio', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C3', name: 'Disorientamento', description: 'Senso di confusione nello studio', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'C4', name: 'Disponibilità alla collaborazione', description: 'Propensione al lavoro di gruppo', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C5', name: 'Uso di organizzatori semantici', description: 'Uso di mappe e schemi', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C6', name: 'Difficoltà di concentrazione', description: 'Problemi di attenzione', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'C7', name: 'Autointerrogazione', description: 'Farsi domande durante lo studio', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'A1', name: 'Ansietà di base', description: 'Ansia generale verso lo studio', lowLabel: 'Forza', midLabel: 'Moderata', highLabel: 'Area di crescita' },
    { code: 'A2', name: 'Volizione', description: 'Forza di volontà', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'A3', name: 'Attribuzione a cause controllabili', description: 'Attribuire successi a sé stessi', lowLabel: 'Area di crescita', midLabel: 'Equilibrata', highLabel: 'Forza' },
    { code: 'A4', name: 'Attribuzione a cause incontrollabili', description: 'Attribuire a fortuna/caso', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'A5', name: 'Mancanza di perseveranza', description: 'Tendenza a mollare', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'A6', name: 'Percezione di competenza', description: 'Sentirsi capaci', lowLabel: 'Area di crescita', midLabel: 'Adeguata', highLabel: 'Forza' },
    { code: 'A7', name: 'Interferenze emotive', description: 'Emozioni che disturbano', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
];

// QSAr codes carry an "r" suffix to avoid collisions with QSA factors
// that use the same base code with a different construct or direction.
const QSAR_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'C1r', name: 'Strategie elaborative per comprendere e ricordare', description: 'Elaborazione e collegamento delle informazioni', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C2r', name: 'Strategie autoregolative', description: 'Organizzazione e controllo del proprio studio', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C3r', name: 'Strategie grafiche e organizzatori semantici', description: 'Uso di schemi, mappe, grafici e sintesi visive', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'C4r', name: 'Carenza nel controllo dell\'attenzione', description: 'Distrazione e difficoltà a mantenere il focus', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'A1r', name: 'Ansietà e controllo delle emozioni', description: 'Interferenza dell\'ansia nelle prove scolastiche', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'A2r', name: 'Volizione', description: 'Impegno e perseveranza nello studio', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'A3r', name: 'Attribuzioni causali', description: 'Lettura delle cause di successo e insuccesso', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'A4r', name: 'Percezione di competenza', description: 'Fiducia nelle proprie capacità di riuscire', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
];

// QPCS factor definitions — aree di competenza strategica (scala 1-9, dirette)
const QPCS_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'S1', name: 'Gestione delle emozioni', description: 'Gestire ansia e tensione nello studio', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'S2', name: 'Competenza comunicativa', description: 'Comunicare e relazionarsi con gli altri', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'S3', name: 'Volontà e perseveranza', description: 'Portare a termine con impegno', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'S4', name: 'Strategie e collaborazione', description: 'Strategie di apprendimento e lavoro con altri', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'S5', name: 'Fiducia e progetto di vita', description: 'Fiducia nelle competenze e senso di progetto', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
];

// QPCC codes overlap QSA: all translations are instrument-scoped.
const QPCC_FACTOR_DEFINITIONS: FactorDefinition[] = qpccFactors.map(factor => ({
    code: factor.code, name: factor.labels.it, description: factor.labels.it,
    lowLabel: factor.orientation === 'neutral' ? factor.labels.it : factor.orientation === 'difficulty' ? 'Forza' : 'Area di crescita',
    midLabel: factor.orientation === 'neutral' ? factor.labels.it : 'Adeguato', highLabel: factor.orientation === 'neutral' ? factor.labels.it : factor.orientation === 'difficulty' ? 'Area di crescita' : 'Forza',
}));

// QAP factor definitions — 4 risorse dell'adattabilità professionale (CAAS, scala 1-9, dirette)
const QAP_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'AD1', name: 'Orientamento al futuro', description: 'Pensare e prepararsi al proprio futuro', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'AD2', name: 'Controllo e autonomia', description: 'Decidere e assumersi la responsabilità delle scelte', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'AD3', name: 'Curiosità ed esplorazione', description: 'Esplorare opzioni e opportunità', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'AD4', name: 'Fiducia e problem solving', description: 'Affrontare e risolvere i problemi', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
];

// RIASEC interest areas (O*NET Interest Profiler Short Form). Each area is a
// single factor, scored 0-40; see backend/riasec.py for the licensed item text.
const RIASEC_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'R', name: 'Realistico', description: 'Attività pratiche, manuali e concrete', lowLabel: '', midLabel: '', highLabel: '' },
    { code: 'I', name: 'Investigativo', description: 'Analisi, ricerca e comprensione', lowLabel: '', midLabel: '', highLabel: '' },
    { code: 'A', name: 'Artistico', description: 'Creatività ed espressione', lowLabel: '', midLabel: '', highLabel: '' },
    { code: 'S', name: 'Sociale', description: 'Relazione, insegnamento e aiuto', lowLabel: '', midLabel: '', highLabel: '' },
    { code: 'E', name: 'Imprenditoriale', description: 'Iniziativa, guida e negoziazione', lowLabel: '', midLabel: '', highLabel: '' },
    { code: 'C', name: 'Convenzionale', description: 'Organizzazione, dati e precisione', lowLabel: '', midLabel: '', highLabel: '' },
];

// ZTPI factor definitions (T1-T5, scala 1-9)
// T1 e T4 sono fattori INVERTITI (punteggio basso = Forza)
const ZTPI_FACTOR_DEFINITIONS: FactorDefinition[] = [
    { code: 'T1', name: 'Passato Negativo', description: 'Ricordi negativi e rimpianti legati al passato', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'T2', name: 'Passato Positivo', description: 'Visione calda e nostalgica del passato', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'T3', name: 'Presente Edonistico', description: "Capacità di vivere l'attimo (carpe diem), orientamento al piacere nel presente", lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
    { code: 'T4', name: 'Presente Fatalistico', description: 'Senso di impotenza e rassegnazione verso la vita', lowLabel: 'Forza', midLabel: 'Normale', highLabel: 'Area di crescita' },
    { code: 'T5', name: 'Futuro', description: 'Orientamento verso obiettivi, pianificazione e carriera', lowLabel: 'Area di crescita', midLabel: 'Adeguato', highLabel: 'Forza' },
];

export const QUESTIONNAIRES: Record<QuestionnaireType, QuestionnaireConfig> = {
    QSA: {
        id: 'QSA',
        name: 'QSA',
        fullName: 'Questionario sulle Strategie di Apprendimento',
        description: 'Analisi delle strategie cognitive e affettive di apprendimento',
        factorPrefix: ['C', 'A'],
        factors: QSA_FACTOR_DEFINITIONS,
        invertedFactors: ['C3', 'C6', 'A1', 'A4', 'A5', 'A7'],
        color: 'bg-chart-1',
        icon: 'chart',
    },
    QSAr: {
        id: 'QSAr',
        name: 'QSAr',
        fullName: 'Questionario sulle Strategie di Apprendimento - Ridotto',
        description: 'Versione ridotta del QSA per valutazioni rapide',
        factorPrefix: ['C', 'A'],
        factors: QSAR_FACTOR_DEFINITIONS,
        invertedFactors: ['C4r', 'A1r'],
        color: 'bg-chart-1',
        icon: 'clipboard',
    },
    QPCS: {
        id: 'QPCS',
        name: 'QPCS',
        fullName: 'Questionario sulla Percezione delle proprie Competenze Strategiche',
        description: 'Inserisci i valori dei fattori e ottieni un’analisi guidata delle competenze strategiche',
        factorPrefix: ['S'],
        factors: QPCS_FACTOR_DEFINITIONS,
        invertedFactors: [],
        color: 'bg-chart-2',
        icon: 'target',
    },
    QPCC: {
        id: 'QPCC',
        name: 'QPCC',
        fullName: 'Questionario di Percezione delle proprie Competenze e Convinzioni',
        description: 'Inserisci i valori dei fattori e ottieni un’analisi guidata di competenze e convinzioni',
        factorPrefix: ['A', 'V', 'C', 'M'],
        factors: QPCC_FACTOR_DEFINITIONS,
        invertedFactors: ['A1', 'A2', 'A3'],
        color: 'bg-chart-1',
        icon: 'lightbulb',
    },
    ZTPI: {
        id: 'ZTPI',
        name: 'ZTPI',
        fullName: 'Zimbardo Time Perspective Inventory',
        description: 'Valutazione della prospettiva temporale secondo Zimbardo',
        factorPrefix: ['T'],
        factors: ZTPI_FACTOR_DEFINITIONS,
        invertedFactors: ['T1', 'T4'],
        color: 'bg-chart-accent',
        icon: 'clock',
    },
    SAVICKAS: {
        id: 'SAVICKAS',
        name: 'SAVICKAS',
        fullName: 'Intervista Savickas di Career Counseling',
        description: 'Percorso narrativo guidato con le 5 domande della Career Construction Interview',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-3',
        icon: 'compass',
        agentOnly: true,
    },
    EVENTO_STUDIO: {
        id: 'EVENTO_STUDIO',
        name: 'Evento significativo di studio',
        fullName: 'Evento significativo di studio',
        description: 'Percorso guidato che rilegge un solo episodio della tua esperienza di studio: i fatti, cosa ha funzionato, cosa no, e cosa provare la prossima volta',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-2',
        icon: 'clipboard',
        agentOnly: true,
    },
    EVENTO_PROFESSIONALE: {
        id: 'EVENTO_PROFESSIONALE',
        name: 'Evento significativo professionale',
        fullName: 'Evento significativo professionale',
        description: 'Percorso guidato che rilegge un solo episodio della tua esperienza di lavoro o di tirocinio: i fatti, cosa ha funzionato, cosa no, e cosa provare la prossima volta',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-2',
        icon: 'briefcase',
        agentOnly: true,
    },
    FUTURO: {
        id: 'FUTURO',
        name: 'Pensare al futuro',
        fullName: 'Pensare al futuro',
        description: 'Percorso guidato per riflettere su come guardi il futuro: ciò che ti accende, il tuo sguardo, i punti di forza, il mondo che vorresti, tre possibili visioni e un primo passo',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-accent',
        icon: 'compass',
        agentOnly: true,
    },
    OBIETTIVO_STUDIO: {
        id: 'OBIETTIVO_STUDIO',
        name: 'Il mio obiettivo di apprendimento',
        fullName: 'Il mio obiettivo di apprendimento',
        description: 'Percorso guidato che trasforma un desiderio vago in un obiettivo di apprendimento specifico e sfidante: livello con la tassonomia di Bloom, prova SMART, piano e prova di successo',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-1',
        icon: 'target',
        agentOnly: true,
    },
    OBIETTIVO_DOCENZA: {
        id: 'OBIETTIVO_DOCENZA',
        name: 'Obiettivi per la mia classe',
        fullName: 'Obiettivi per la mia classe',
        description: 'Percorso guidato per docenti che imposta un obiettivo didattico per la classe e lo allinea ad attività e valutazione (allineamento costruttivo)',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-1',
        icon: 'target',
        agentOnly: true,
    },
    IDEA: {
        id: 'IDEA',
        name: 'Idea',
        fullName: 'Idea',
        description: 'Chat libera che mette a fuoco un’idea ancora informe, costruendo una mappa che cresce con la conversazione',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-2',
        icon: 'lightbulb',
        agentOnly: true,
    },
    QAP: {
        id: 'QAP',
        name: 'QAP',
        fullName: 'Questionario sull’Adattabilità Professionale',
        description: 'Inserisci i valori delle 4 risorse e ottieni un’analisi guidata dell’adattabilità professionale',
        factorPrefix: ['AD'],
        factors: QAP_FACTOR_DEFINITIONS,
        invertedFactors: [],
        color: 'bg-chart-3',
        icon: 'briefcase',
    },
    RIASEC: {
        id: 'RIASEC',
        name: 'RIASEC',
        fullName: 'O*NET Interest Profiler Short Form',
        description: 'Sessanta attività lavorative per esplorare i tuoi interessi più forti',
        factorPrefix: ['R', 'I', 'A', 'S', 'E', 'C'],
        factors: RIASEC_FACTOR_DEFINITIONS,
        invertedFactors: [],
        color: 'bg-chart-accent',
        icon: 'compass',
    },
};

export const QUESTIONNAIRE_LIST = Object.values(QUESTIONNAIRES);

const ALLOWED_ICONS = new Set<QuestionnaireIcon>([
    'chart',
    'clipboard',
    'target',
    'lightbulb',
    'clock',
    'compass',
    'briefcase',
]);

export function tailwindColorFromTheme(colorTheme?: string): string {
    if (!colorTheme) return 'bg-chart-1';
    if (colorTheme.startsWith('bg-')) return colorTheme;
    const map: Record<string, string> = {
        blue: 'bg-chart-1',
        indigo: 'bg-chart-1',
        sky: 'bg-chart-2',
        teal: 'bg-chart-2',
        cyan: 'bg-chart-2',
        purple: 'bg-chart-3',
        emerald: 'bg-chart-3',
        green: 'bg-chart-3',
        rose: 'bg-chart-4',
        amber: 'bg-chart-accent',
    };
    return map[colorTheme] ?? 'bg-chart-1';
}

export function sanitizeQuestionnaireIcon(icon?: string): QuestionnaireIcon {
    if (icon && ALLOWED_ICONS.has(icon as QuestionnaireIcon)) {
        return icon as QuestionnaireIcon;
    }
    return 'compass';
}

export function buildDynamicQuestionnaireConfig(
    summary: InstrumentSummary,
    lang = 'it',
): QuestionnaireConfig {
    const isGuided = summary.tool_category === 'guided' || summary.item_count === 0 || summary.tool_category !== 'assessment';
    return {
        id: summary.code as QuestionnaireType,
        name: instrumentName(summary, lang),
        fullName: summary.name_i18n?.[lang] || summary.name_i18n?.it || summary.name_i18n?.en || summary.code,
        description: instrumentDescription(summary, lang),
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: tailwindColorFromTheme(summary.color_theme),
        icon: sanitizeQuestionnaireIcon(summary.icon),
        agentOnly: isGuided,
    };
}

export function buildFallbackQuestionnaireConfig(id: string): QuestionnaireConfig {
    return {
        id: id as QuestionnaireType,
        name: id,
        fullName: id,
        description: '',
        factorPrefix: [],
        factors: [],
        invertedFactors: [],
        color: 'bg-chart-1',
        icon: 'compass',
        agentOnly: true,
    };
}

// Helper to get questionnaire by ID with fallback support
export function getQuestionnaire(id: QuestionnaireType): QuestionnaireConfig {
    return QUESTIONNAIRES[id as keyof typeof QUESTIONNAIRES] ?? buildFallbackQuestionnaireConfig(id);
}

// Instruments whose site profile can be uploaded as PDF instead of typing the scores.
const PROFILE_UPLOAD_QUESTIONNAIRES: QuestionnaireType[] = ['QSA', 'QSAr', 'QPCS', 'QPCC', 'QAP'];

export function supportsProfileUpload(id: QuestionnaireType): boolean {
    return PROFILE_UPLOAD_QUESTIONNAIRES.includes(id);
}

export function factorTranslationKey(questionnaireId: string, code: string, field = 'name'): string {
    return `factor.${questionnaireId === 'QPCC' && !code.startsWith('K') ? 'QPCC.' : ''}${code}.${field}`;
}

export function isReusableProfile(questionnaireId: string, scores: Record<string, number> | null | undefined): boolean {
    if (questionnaireId !== 'QPCC') return true;
    return !!scores && Object.keys(scores).length === 10 && qpccFactors.every(f =>
        Number.isInteger(scores[f.code]) && scores[f.code] >= 1 && scores[f.code] <= 9);
}
