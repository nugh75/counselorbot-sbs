'use client';

import { factorTranslationKey } from '@/lib/questionnaires';
import { ChatGPTUsageBadge } from '@/components/profile/ChatGPTUsageBadge';
import { useUserAccess } from '@/lib/use-user-access';

import { ListenButton } from '@/components/voice-reader/VoiceReader';

import { ChevronRight, ChevronLeft, CheckCircle2, BarChart3, ThumbsUp, ThumbsDown, Snowflake, FileText, Paperclip, X, RotateCcw, GitBranch, PanelLeft, BookOpen, Mic, NotebookPen, ArrowRight } from 'lucide-react';
import { AudioInput } from '@/components/ui/AudioInput';
import { AudioSendOption } from '@/components/ui/AudioSendOption';
import { AudioLanguageOption } from '@/components/ui/AudioLanguageOption';
import { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import { cn } from '@/lib/utils';
import { ZTPIFactorCode, ZTPI_FACTORS } from '@/lib/ztpi-model';
import { QUESTIONNAIRES } from '@/lib/questionnaires';
import { ChatContinuation, useChatContinuation } from '@/components/ui/ChatContinuation';
import { ChatProviderError } from '@/lib/chat-stream';
import { createStreamedMessage, type StreamedMessage } from '@/lib/streamed-message';
import { canSelectPhase, emptyCheckpoint, emptyNavigation, explorationPayload, nextTargets, type ExplorationEvent, type GuidedCheckpoint } from '@/lib/guided-navigation';
import { navigationCopy } from '@/lib/guided-navigation-copy';
import { stageRequest } from '@/lib/guided-stage-request';
import { chatErrorText } from '@/lib/i18n-personal-api';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { GuideHelpLink } from '@/components/guide/GuideHelpLink';
import { isNearBottom } from '@/lib/chat-scroll';
import { stepLabel, stripStepOrdinal } from '@/lib/i18n-steps';
import type { Lang } from '@/lib/i18n';
import { acceptsAgreement, advanceLabelKey, advancesOnSignal, autoAdvancesOnGenerate, currentGoalPhase, interviewQuickReplies, isAgreementStep, stepInstructionsMessage, userDecidesAdvance } from '@/lib/interview-path';
import type { ResponseLength } from '@/components/ui/ResponseLengthSelector';
import { NotebookContextSelector } from '@/components/qsa/NotebookContextSelector';
import { PracticeNotebookPicker } from '@/components/qsa/PracticeNotebookPicker';
import { notebookContextPayload, readStoredNotebookContext, readStoredPracticeNotebookId, storeNotebookContext, storePracticeNotebookId, type NotebookContextChoice } from '@/lib/notebook-context';
import { canUseTeacherAssistant } from '@/lib/roles';
import { getIdentity } from '@/lib/auth';
import type { ReasoningEffort } from '@/components/ui/ReasoningSelector';
import { toast } from '@/components/ui/Toast';
import { ChatBubble, ChatPending, ChatPendingIndicator } from '@/components/ui/ChatBubble';
import { ChatComposerInput, ChatMessageActions, ChatRow, ChatSendButton, ChatSuggestions, ChatTranscript } from '@/components/ui/ChatShell';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { Tooltip } from '@/components/ui/Tooltip';
import { ChatActionsPopover } from '@/components/ui/ChatActionsPopover';
import { ChatMenuSection, ChatMenuSetting } from '@/components/ui/ChatOptionsMenu';
import { MessageDiagramButton, openMessageDiagram, type SavedMessageDiagram } from '@/components/ui/MessageDiagramButton';
import { addMessageDiagrams, messageDiagramList } from '@/lib/diagram-request';
import { IdeaBranchBar } from '@/components/qsa/IdeaBranchBar';
import { IdeaBranchIntro } from '@/components/qsa/IdeaBranchIntro';
import { GuidedChatIntro } from '@/components/qsa/GuidedChatIntro';
import { IdeaPanel } from '@/components/qsa/IdeaPanel';
import { IdeaSourcesPanel } from '@/components/qsa/IdeaSourcesPanel';
import { IdeaTabs } from '@/components/qsa/IdeaTabs';
import { IdeaBranchTree } from '@/components/qsa/IdeaBranchTree';
import { useIsDesktop } from '@/lib/use-desktop';
import { RecommendationsPanel } from '@/components/qsa/RecommendationsPanel';
import { ProfileScoresPanel, useScoreGroups } from '@/components/qsa/ProfileScoresPanel';
import { ChatWorkspace } from '@/components/qsa/ChatWorkspace';
import { chatLayoutLabel } from '@/lib/i18n-chat-layout';
import { EventMilestoneCard } from '@/components/qsa/EventMilestoneCard';
import { isEventInstrument, type EventBookletDraft } from '@/lib/event-booklet';
import { Button, Spinner } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Field';
import {
    deleteIdeaReference,
    fetchIdeaNextStep,
    fetchIdeaReference,
    IDEA_PACE_DEFAULT,
    uploadIdeaReference,
    type IdeaNextStep,
    type IdeaReference,
    type IdeaVariant,
} from '@/lib/idea-map';
import { freezeSession, type FrozenSessionDetail, type FrozenSessionSnapshot } from '@/lib/frozen-session';
import { AUTO_FREEZE_DELAY_MS, autoFreezeSignature, phasesAlreadyOpened, shouldAutoFreeze } from '@/lib/auto-freeze';
import { diagramContentForSpeech } from '@/lib/diagram-content';
import { EMPTY_RECOMMENDATIONS, normalizeRecommendationCatalog, type RecommendationCatalog, type StudentRequest } from '@/lib/recommendations';
import { RevisitRequestsBar } from './RevisitRequestsBar';

import { ChatResponseSettings } from '@/components/ui/ChatResponseSettings';
import { ADVANCE_STEP, stripControlMarkers, stripControlMarkersForDisplay } from '@/lib/control-markers';
import { chatPreferenceLabel, essentialSteps, essentialReplyPhase, essentialAdvancesOnSignal, essentialSignalAdvances, essentialPhasesFor, isEssentialInstrument, isEssentialSummaryPhase, type ResponseFormat, type GuidedPath } from '@/lib/chat-preferences';
import { isGoalInstrument, type GoalDraft } from '@/lib/goal-draft';
import { GoalDraftCard } from '@/components/qsa/GoalDraftCard';
import { FuturoCards } from '@/components/qsa/FuturoCards';
import { FuturoScenarios } from '@/components/qsa/FuturoScenarios';
import { parseFuturoCards, parseFuturoScenarios, type FuturoCard, type FuturoScenario } from '@/lib/futuro-blocks';
import { DocenzaClassBar, readStoredDocenzaGroupIds } from '@/components/qsa/DocenzaClassBar';
import { initialDocenzaGroupIds, initialDocenzaTargets } from '@/lib/docenza-groups';
import { readStoredDocenzaTargets } from '@/components/qsa/DocenzaTargetPicker';
import { Skeleton } from '@/components/ui/Skeleton';
import { TypingDots } from '@/components/ui/TypingDots';

// --- Types ---

interface StepDef {
    id: string;
    sort_order: number;
    label: string;
    system_prompt_mode: string;
    color_theme: string;
    prompt?: string;
    suggested_questions?: string[];
    free_order?: boolean;
}

interface GuidedChatInterfaceProps {
    counselorId: number | null;
    scores: Record<string, number>;
    questionnaireType: string;
    onComplete: () => void;
    sessionId: string;
    locale?: string;
    scoresContextOverride?: string;
    onFrozen?: (practice: boolean) => void;
    studentFlow?: boolean;
    onBack?: () => void;
    frozenSnapshot?: FrozenSessionDetail | null;
    planOrigin?: { pathId: number; stepId: number } | null;
    registerAttemptSave?: (save: (() => Promise<void>) | null) => void;
    onSaveState?: (state: 'saving' | 'saved' | 'error') => void;
    initialResponseLength?: ResponseLength;
    initialReasoningEffort?: ReasoningEffort;
    // Formato scelto nella pagina Impostazioni: lo porta la chat come valore di
    // partenza, al posto del default fisso.
    initialResponseFormat?: ResponseFormat;
    // Falso solo quando il modello del counselor e' noto come non-reasoning:
    // il selettore non avrebbe effetto e non va mostrato.
    reasoningCapable?: boolean;
    // Il modello non permette di spegnere il reasoning (es. o-series su OpenRouter).
    reasoningMandatory?: boolean;
    // Modalità sandbox / collaudo admin (sessione effimera, nessun log salvato)
    preview?: boolean;
}

interface ChatMessage {
    explorationId?: string;
    phaseId?: string;
    role: string;
    content: string;
    reasoning?: string;
    strategyIds?: string[];
    responseId?: string;
    feedbackPhase?: string;
    feedback?: boolean;
}

type QuickReply = {
    label: string;
    action: 'send' | 'advance';
    emphasis?: boolean;
};

const ZTPI_REQUIRED_STEP_IDS = ['ztpi-t1', 'ztpi-t2', 'ztpi-t3', 'ztpi-t4', 'ztpi-t5', 'ztpi-btp'];
const SAVICKAS_REQUIRED_STEP_IDS = ['savickas-patto', 'savickas-q1', 'savickas-q2', 'savickas-q3', 'savickas-q4', 'savickas-q5', 'savickas-final'];
// Chat docenza: nessuno studente di prova come taccuino (#903), i destinatari si scelgono prima.
const DOCENZA_NOTEBOOK_OPTIONS: NotebookContextChoice[] = ['default', 'student', 'teacher', 'none'];
const SUPPORTED_LOCALES = new Set<Lang>(['it', 'en', 'es', 'fr', 'de', 'sv']);

function normalizeLocale(value?: string): Lang {
    const primary = (value || 'it').toLowerCase().replace('_', '-').split('-')[0] as Lang;
    return SUPPORTED_LOCALES.has(primary) ? primary : 'it';
}

const ZTPI_FALLBACK_STEPS: StepDef[] = [
    {
        id: 'ztpi-t1',
        sort_order: 1,
        label: '1. Passato Negativo',
        system_prompt_mode: 'ztpi-factor',
        color_theme: 'rose',
        prompt: 'Analizza il fattore Passato Negativo del mio profilo temporale. Nel testo finale evita sigle tecniche.',
    },
    {
        id: 'ztpi-t2',
        sort_order: 2,
        label: '2. Passato Positivo',
        system_prompt_mode: 'ztpi-factor',
        color_theme: 'amber',
        prompt: 'Analizza il fattore Passato Positivo del mio profilo temporale. Nel testo finale evita sigle tecniche.',
    },
    {
        id: 'ztpi-t3',
        sort_order: 3,
        label: '3. Presente Edonistico',
        system_prompt_mode: 'ztpi-factor',
        color_theme: 'orange',
        prompt: "Analizza il fattore Presente Edonistico del mio profilo temporale. Spiega in modo semplice che 'edonistico' significa anche vivere il presente e cogliere l'attimo (carpe diem), con equilibrio e responsabilità. Nel testo finale evita sigle tecniche.",
    },
    {
        id: 'ztpi-t4',
        sort_order: 4,
        label: '4. Presente Fatalistico',
        system_prompt_mode: 'ztpi-factor',
        color_theme: 'red',
        prompt: "Analizza il fattore Presente Fatalistico del mio profilo temporale. Spiega in modo semplice che 'fatalistico' significa percepire poco controllo personale e tendere alla rassegnazione. Nel testo finale evita sigle tecniche.",
    },
    {
        id: 'ztpi-t5',
        sort_order: 5,
        label: '5. Futuro',
        system_prompt_mode: 'ztpi-factor',
        color_theme: 'teal',
        prompt: 'Analizza il fattore Futuro del mio profilo temporale. Nel testo finale evita sigle tecniche.',
    },
    {
        id: 'ztpi-btp',
        sort_order: 6,
        label: '6. Profilo Temporale Equilibrato',
        system_prompt_mode: 'ztpi-btp',
        color_theme: 'purple',
        prompt: "Analisi finale del profilo temporale: confronta il mio profilo complessivo con il profilo temporale equilibrato. Spiega sempre in modo semplice cosa significano 'presente edonistico' (anche vivere il presente e cogliere l'attimo) e 'presente fatalistico'. Nel testo finale evita sigle tecniche.",
    },
];

const SAVICKAS_FALLBACK_STEPS: StepDef[] = [
    {
        id: 'savickas-patto',
        sort_order: 0,
        label: '0. Patto di Collaborazione',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'cyan',
        prompt: "Apri l'intervista Savickas creando un patto con lo studente: obiettivo, metodo, ruoli, riservatezza e conferma esplicita prima di iniziare.",
    },
    {
        id: 'savickas-q1',
        sort_order: 1,
        label: '1. Modelli di Ruolo',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'blue',
        prompt: 'Poni la domanda 1/5 dell’intervista Savickas sui modelli di ruolo (tre figure e qualità ammirate).',
    },
    {
        id: 'savickas-q2',
        sort_order: 2,
        label: '2. Media Preferiti',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'indigo',
        prompt: 'Poni la domanda 2/5 dell’intervista Savickas su riviste/siti/contenuti preferiti e su cosa attira.',
    },
    {
        id: 'savickas-q3',
        sort_order: 3,
        label: '3. Storia Preferita',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'amber',
        prompt: 'Poni la domanda 3/5 dell’intervista Savickas sulla storia preferita (libro/film/serie) e significato personale.',
    },
    {
        id: 'savickas-q4',
        sort_order: 4,
        label: '4. Motto Personale',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'teal',
        prompt: 'Poni la domanda 4/5 dell’intervista Savickas sul motto personale e su come guida le scelte.',
    },
    {
        id: 'savickas-q5',
        sort_order: 5,
        label: '5. Ricordi Precoci',
        system_prompt_mode: 'savickas-interview',
        color_theme: 'rose',
        prompt: 'Poni la domanda 5/5 dell’intervista Savickas su tre ricordi precoci con un titolo breve per ciascuno.',
    },
    {
        id: 'savickas-final',
        sort_order: 6,
        label: "6. Sintesi Narrativa e Piano d'Azione",
        system_prompt_mode: 'savickas-summary',
        color_theme: 'purple',
        prompt: 'Produci la sintesi finale: tema centrale, risorse, ostacoli, ipotesi di direzione, azioni e scadenze solo se concordate dallo studente.',
    },
];

function normalizeLoadedSteps(questionnaireType: string, loadedSteps: StepDef[]): { steps: StepDef[]; usedFallback: boolean } {
    const ordered = [...loadedSteps].sort((a, b) => a.sort_order - b.sort_order);
    if (questionnaireType === 'ZTPI') {
        const ids = ordered.map((s) => s.id);
        const hasAllRequired = ZTPI_REQUIRED_STEP_IDS.every((id) => ids.includes(id));
        return { steps: hasAllRequired ? ordered : ZTPI_FALLBACK_STEPS, usedFallback: !hasAllRequired };
    }
    if (questionnaireType === 'SAVICKAS') {
        const ids = ordered.map((s) => s.id);
        const hasAllRequired = SAVICKAS_REQUIRED_STEP_IDS.every((id) => ids.includes(id));
        return { steps: hasAllRequired ? ordered : SAVICKAS_FALLBACK_STEPS, usedFallback: !hasAllRequired };
    }
    return { steps: ordered, usedFallback: false };
}

// --- Fixed phases ---

const FIXED_QUESTIONS_ID = 'questions';
const FIXED_CONCLUSION_ID = 'conclusion';

type OpeningVoice = { onPartial: (text: string) => void; resolve: (text?: string) => void };

// --- Score formatters per questionnaire type ---

export function buildScoresFormatter(
    questionnaireType: string,
    factorName: (code: string, fallback: string) => string,
): (scores: Record<string, number>) => string {
    if (questionnaireType === 'SAVICKAS') {
        return (): string => {
            return 'CONTESTO INTERVISTA SAVICKAS: percorso narrativo qualitativo senza punteggi numerici.';
        };
    }

    // Idea non ha punteggi da contestualizzare, e una riga di servizio nel
    // messaggio diventa un nodo della mappa: il modello ha gia' disegnato
    // "Percorso riflessivo guidato dall'AI" come se fosse l'idea della persona.
    if (questionnaireType === 'IDEA') {
        return (): string => '';
    }

    // Agent-led questionnaires (QPCS, QPCC, QAP): qualitative, no numeric factors.
    const cfg = QUESTIONNAIRES[questionnaireType as keyof typeof QUESTIONNAIRES];
    if (!cfg || cfg.factorPrefix.length === 0) {
        return (): string => {
            return 'CONTESTO: percorso riflessivo guidato dall’AI, qualitativo, senza punteggi numerici.';
        };
    }

    if (questionnaireType === 'ZTPI') {
        return (scores: Record<string, number>): string => {
            const parts = Object.entries(scores)
                .filter(([k]) => k.startsWith('T'))
                .sort(([a], [b]) => a.localeCompare(b))
                .map(([code, value]) => `${code} (${factorName(code, ZTPI_FACTORS[code as ZTPIFactorCode]?.name || code)}): ${value}/9`)
                .join(' ');
            return `PROFILO TEMPORALE DELLO STUDENTE:\n${parts}`;
        };
    }

    // RIASEC: totali grezzi 0-40 per area, nessuno stanine.
    if (questionnaireType === 'RIASEC') {
        return (scores: Record<string, number>): string => {
            const parts = cfg.factors
                .filter((factor) => factor.code in scores)
                .map((factor) => `- ${factor.code} (${factorName(factor.code, factor.name)}): ${scores[factor.code]}/40`)
                .join('\n');
            return `PROFILO RIASEC DELLO STUDENTE:\n${parts}`;
        };
    }

    // Questionari basati su punteggi (QSA, QSAr, QPCS, QPCC, QAP): elenca i fattori
    // raggruppati per prefisso, ciascuno con il nome localizzato.
    return (scores: Record<string, number>): string => {
        const fallbackName = (code: string) => cfg?.factors.find((factor) => factor.code === code)?.name || code;
        const blocks = cfg.factorPrefix
            .map((prefix) =>
                Object.entries(scores)
                    .filter(([k]) => k.startsWith(prefix))
                    .sort(([a], [b]) => a.localeCompare(b))
                    .map(([code, value]) => `- ${code} (${factorName(code, fallbackName(code))}): ${value}/9`)
                    .join('\n'),
            )
            .filter(Boolean)
            .join('\n');
        return `PROFILO ${questionnaireType} DELLO STUDENTE:\n${blocks}`;
    };
}

// --- Main Component ---

// Una mappa in 480 px non si legge: il pannello di Idea e' piu' largo di
// quello fatto per un elenco di consigli, e ricorda la sua misura per conto
// suo per non portarsela dietro negli altri strumenti.
const IDEA_PANEL_BOUNDS = { min: 360, max: 720, initial: 480 };

export function GuidedChatInterface({ counselorId, scores, questionnaireType, onComplete, sessionId, locale, scoresContextOverride, onFrozen, onBack, frozenSnapshot, planOrigin, registerAttemptSave, onSaveState, initialResponseLength, initialReasoningEffort, initialResponseFormat, reasoningCapable = true, reasoningMandatory = false, studentFlow = false, preview = false }: GuidedChatInterfaceProps) {
    const { access } = useUserAccess();
    const { t, tf, lang: contextLang } = useI18n();
    const activeLocale = normalizeLocale(locale || contextLang);
    const { streamChat, ...continuation } = useChatContinuation();
    const pathChoiceAvailable = isEssentialInstrument(questionnaireType);
    const [guidedPath, setGuidedPath] = useState<GuidedPath>(() => pathChoiceAvailable
        ? frozenSnapshot?.guided_path ?? (planOrigin && typeof window !== 'undefined'
            && new URLSearchParams(window.location.search).get('guided_path') === 'essential' ? 'essential' : 'complete') : 'complete');
    const [pathStarted, setPathStarted] = useState(!pathChoiceAvailable || Boolean(planOrigin) || Boolean(frozenSnapshot?.session_id === sessionId));
    const essential = pathChoiceAvailable && guidedPath === 'essential';
    const [responseFormat, setResponseFormat] = useState<ResponseFormat>(frozenSnapshot?.response_format ?? initialResponseFormat ?? 'standard');
    const [classAllowsFormat, setClassAllowsFormat] = useState(true);
    const [classAllowsLength, setClassAllowsLength] = useState(true);
    const [classAllowsReasoning, setClassAllowsReasoning] = useState(true);
    const [steps, setSteps] = useState<StepDef[]>([]);
    const [phases, setPhases] = useState<string[]>([]);
    // Strumento Idea: la variante decide di che materia si parla, la versione
    // dice al pannello che la mappa e' cambiata.
    const isIdea = questionnaireType === 'IDEA';
    // Chat docenza: classi scelte per la conversazione. Viaggiano a ogni turno
    // e nello snapshot della sessione; la ripresa usa quelle salvate, mai la
    // preferenza del browser. Il server le riverifica sempre.
    const isDocenza = questionnaireType === 'OBIETTIVO_DOCENZA';
    const [docenzaGroupIds, setDocenzaGroupIds] = useState<number[]>(() => initialDocenzaGroupIds(frozenSnapshot, sessionId, readStoredDocenzaGroupIds));
    // Studenti e studenti di prova scelti prima della chat (#903): fissi per la sessione, solo nello snapshot.
    const [docenzaTargets, setDocenzaTargets] = useState(() => initialDocenzaTargets(frozenSnapshot, sessionId, readStoredDocenzaTargets));
    // Taccuino nel contesto: il docente lo sceglie dal popover Opzioni e la
    // scelta vive nel browser (stessa filosofia di docenzaGroupIds); il
    // server riverifica il ruolo a ogni turno. 'default' non viaggia mai.
    const [notebookContext, setNotebookContext] = useState<NotebookContextChoice>(() => studentFlow ? 'student' : frozenSnapshot?.notebook_context ?? (isDocenza && readStoredNotebookContext() === 'practice' ? 'default' : readStoredNotebookContext()));
    // Docenti, ricercatori e admin (plan managers): come il guard del taccuino docente.
    const [isStaff, setIsStaff] = useState(false);
    const isTeacherUser = isStaff && !studentFlow;
    useEffect(() => {
        let active = true;
        getIdentity().then((id) => { if (active) setIsStaff(Boolean(id?.authenticated && canUseTeacherAssistant(id))); });
        return () => { active = false; };
    }, []);
    const changeNotebookContext = (value: NotebookContextChoice) => {
        setNotebookContext(value);
        storeNotebookContext(value);
    };
    // Taccuino studente di prova (solo con "practice"): id del docente, il
    // server ne verifica proprietà e ruolo a ogni turno.
    const [practiceNotebookId, setPracticeNotebookId] = useState<number | null>(() => studentFlow ? null : frozenSnapshot?.practice_notebook_id ?? readStoredPracticeNotebookId());
    const changePracticeNotebookId = useCallback((id: number | null) => {
        setPracticeNotebookId(id);
        storePracticeNotebookId(id);
    }, []);
    const notebookPayload = studentFlow ? {} : notebookContextPayload(isTeacherUser, notebookContext, practiceNotebookId);
    const notebookSignature = notebookContext === 'practice' ? `practice:${practiceNotebookId ?? ''}` : notebookContext;
    const desktop = useIsDesktop();
    // Se l'ultimo turno ha disegnato. Null prima del primo: una mappa che non
    // c'e' ancora non e' una mappa rimasta ferma.
    const [ideaDrew, setIdeaDrew] = useState<boolean | null>(null);
    const [ideaVariant, setIdeaVariant] = useState<IdeaVariant>('student-path');
    const [ideaMapVersion, setIdeaMapVersion] = useState(0);
    const [ideaMove, setIdeaMove] = useState<IdeaNextStep | null>(null);
    const [ideaReference, setIdeaReference] = useState<IdeaReference | null>(null);
    const [isIdeaReferenceUploading, setIsIdeaReferenceUploading] = useState(false);
    // Quanti scambi si vuole che duri. 0 = finche' serve.
    const [ideaBudget, setIdeaBudget] = useState<number>(IDEA_PACE_DEFAULT);
    // Dove comincia ciascun ramo dentro la trascrizione. La chat resta una
    // lista sola: qui si segna da quale messaggio in poi si stava lavorando su
    // un certo ramo, cosi' tornarci mostra la sua sequenza e non tutto il resto.
    const [ideaSegments, setIdeaSegments] = useState<{ branchId: string; start: number }[]>([]);
    const messageCountRef = useRef(0);

    const refreshIdeaWorkspace = (revisionId?: number) => {
        if (!isIdea) return;
        setIdeaMapVersion((value) => Math.max(value + 1, revisionId ?? 0));
    };
    const [currentPhase, setCurrentPhase] = useState<string>('');
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [navigation, setNavigation] = useState(emptyNavigation);
    // Tappe a scelta (F4): interruttore, tappe libere, coperte lato server e
    // selettore aperto. Spento = interfaccia di oggi.
    const [stageChoiceOn, setStageChoiceOn] = useState(false);
    // F2 (#1160): interruttore `no_follow_up`, spento di default. Acceso, le
    // tappe di QSA/QSAr/ZTPI/QPCS offrono le risposte rapide anche senza essere
    // percorsi a intervista.
    const [noFollowUpOn, setNoFollowUpOn] = useState(false);
    const [stageCovered, setStageCovered] = useState<string[]>([]);
    const [stageChoices, setStageChoices] = useState<string[] | null>(null);
    const [confirmSynthesis, setConfirmSynthesis] = useState(false);
    const [explorationTitle, setExplorationTitle] = useState('');
    const [showExplorationForm, setShowExplorationForm] = useState(false);
    const activeExploration = navigation.explorations.find(row => row.id === navigation.active_exploration_id);
    const navCopy = navigationCopy(activeLocale);
    const agreementPhase = phases.find(phase => isAgreementStep(questionnaireType, phase));
    const agreementLocked = !!agreementPhase && !navigation.agreement_accepted;
    const canNavigate = (phase: string) => canSelectPhase(phases, phase, agreementPhase, navigation.agreement_accepted);


    const ideaFocus = isIdea ? ideaMove?.focus ?? null : null;

    // Il conteggio serve all'effetto sotto senza mettere i messaggi in
    // dipendenza: cambiano a ogni token dello streaming. Dichiarato prima, cosi'
    // e' aggiornato quando il fuoco viene letto.
    useEffect(() => {
        messageCountRef.current = messages.length;
    }, [messages.length]);

    useEffect(() => {
        if (!isIdea || !ideaFocus) return;
        setIdeaSegments((rows) => (
            rows.length > 0 && rows[rows.length - 1].branchId === ideaFocus
                ? rows
                : [...rows, { branchId: ideaFocus, start: messageCountRef.current }]
        ));
    }, [isIdea, ideaFocus]);

    useEffect(() => {
        setIdeaSegments([]);
    }, [sessionId]);

    // Cosa si vede: solo i tratti del ramo attivo. L'apertura - quel che si e'
    // detto prima che esistesse un ramo - resta al primo ramo, che e' dove e'
    // stata detta: entrando in un ramo nuovo la chat parte vuota, e a spiegare
    // dove si e' finiti ci pensa la scheda del ramo. Niente viene cancellato,
    // solo tenuto fuori dagli occhi.
    // I segnali di controllo non si vedono mai, nemmeno nei testi ripresi da
    // uno snapshot o arrivati a meta': una bolla fatta del solo segnale sparisce.
    const displayedMessages = messages
        .map((message, index) => ({
            message: message.role === 'assistant' ? { ...message, content: stripControlMarkersForDisplay(message.content) } : message,
            index,
        }))
        .filter(({ message }) => (message.explorationId ?? null) === (activeExploration?.id ?? null))
        .filter(({ message, index }) => message.content.trim() || !messages[index].content.trim() || message.reasoning);
    const visibleMessages = (() => {
        if (activeExploration || !isIdea || !ideaFocus || ideaSegments.length === 0) {
            return displayedMessages;
        }
        const opening = ideaSegments[0];
        return displayedMessages
            .filter(({ index }) => {
                if (index < opening.start) return opening.branchId === ideaFocus;
                const segment = ideaSegments.filter((row) => row.start <= index).pop();
                return segment?.branchId === ideaFocus;
            });
    })();

    const hiddenMessages = messages.length - visibleMessages.length;
    const [responseLength, setResponseLength] = useState<ResponseLength>(initialResponseLength ?? 'medium');
    const [reasoningEffort, setReasoningEffort] = useState<ReasoningEffort>(initialReasoningEffort ?? 'standard');
    useEffect(() => {
        let cancelled = false;
        apiFetch('/api/student/class-chat-settings').then(async (res) => {
            if (!res.ok || cancelled) return;
            const data = await res.json();
            if (cancelled) return;
            setClassAllowsFormat(data.allow_student_response_format !== false);
            setClassAllowsLength(data.allow_student_response_length !== false);
            setClassAllowsReasoning(data.allow_student_response_reasoning !== false);
            if (!frozenSnapshot) {
                if (data.response_format) setResponseFormat(data.response_format);
                if (data.response_length) setResponseLength(data.response_length);
                if (data.response_reasoning) setReasoningEffort(data.response_reasoning);
            }
        }).catch(() => {});
        return () => { cancelled = true; };
    }, [access?.view, frozenSnapshot]);
    useEffect(() => {
        if (reasoningMandatory && reasoningEffort === 'off') setReasoningEffort('standard');
    }, [reasoningMandatory, reasoningEffort]);
    const [input, setInput] = useState('');
    const inputRef = useRef(input);
    inputRef.current = input;
    const [audioBusy, setAudioBusy] = useState(false);
    const [voiceMode, setVoiceMode] = useState(false);
    const [voiceOptionsContainer, setVoiceOptionsContainer] = useState<HTMLDivElement | null>(null);
    const [conversationId, setConversationId] = useState<string | undefined>(undefined);
    const [isLoading, setIsLoading] = useState(false);
    const [initialLoading, setInitialLoading] = useState(true);
    const [pathLoadFailed, setPathLoadFailed] = useState(false);
    const [pathLoadAttempt, setPathLoadAttempt] = useState(0);
    const [showAdvanceSuggestion, setShowAdvanceSuggestion] = useState(false);
    // Bozza del libretto dalla sintesi dell'Evento significativo.
    const [eventBookletDraft, setEventBookletDraft] = useState<EventBookletDraft | null>(null);
    const [goalDraftValue, setGoalDraftValue] = useState<GoalDraft | null>(null);
    const [futuroCards, setFuturoCards] = useState<FuturoCard[]>([]);
    const [futuroScenarios, setFuturoScenarios] = useState<FuturoScenario[]>([]);
    const [userMessagesInPhase, setUserMessagesInPhase] = useState(0);
    const [recommendations, setRecommendations] = useState<RecommendationCatalog>(EMPTY_RECOMMENDATIONS);
    // In ordine di disegno: la barra laterale li elenca cosi', i messaggi li raggruppano.
    const [savedDiagrams, setSavedDiagrams] = useState<SavedMessageDiagram[]>([]);
    const diagramsByMessage = useMemo(() => addMessageDiagrams({}, savedDiagrams), [savedDiagrams]);
    // Indici dei messaggi con il box "Ragionamento" collassato (toggle per nasconderlo).
    const [hiddenReasoning, setHiddenReasoning] = useState<Set<number>>(new Set());
    const toggleReasoning = (idx: number) => setHiddenReasoning(prev => {
        const next = new Set(prev);
        if (next.has(idx)) next.delete(idx); else next.add(idx);
        return next;
    });

    // Fixed-phase configurable texts (default tradotti via i18n; override da DB solo in italiano)
    const [questionsLabel, setQuestionsLabel] = useState(() => t('guided.questionsLabel'));
    const [conclusionLabel, setConclusionLabel] = useState(() => t('guided.conclusionLabel'));
    const [questionsBanner, setQuestionsBanner] = useState(() => t('guided.questionsBanner'));
    const [questionsIntro, setQuestionsIntro] = useState(() => t('guided.questionsIntro'));
    const [conclusionText, setConclusionText] = useState(() => t('guided.conclusionText'));

    const requestRef = useRef<AbortController | null>(null);
    const messagesRef = useRef<HTMLDivElement>(null);
    // Finche' il lettore e' in fondo lo streaming ce lo tiene; appena risale a
    // rileggere, smette di riportarlo giu'.
    const stickToBottom = useRef(true);
    const ideaReferenceInputRef = useRef<HTMLInputElement>(null);
    const processedPhases = useRef<Set<string>>(new Set());
    // Voce: un avanzamento apre lo step successivo con un turno a parte. Chi
    // parla deve sentire anche quello, non solo la breve risposta che chiude.
    const openingVoiceRef = useRef<OpeningVoice | null>(null);
    const turnCheckpointRef = useRef<GuidedCheckpoint | null>(null);
    const navigationScopeRef = useRef('');
    useEffect(() => {
        const scope = `${questionnaireType}:${sessionId}`;
        if (navigationScopeRef.current === scope) return;
        navigationScopeRef.current = scope;
        processedPhases.current.clear();
        setNavigation(emptyNavigation());
    }, [sessionId, questionnaireType]);
    const loadedSessionScopeRef = useRef('');
    // Autosalvataggio: snapshot in attesa di essere scritto, firma dell'ultimo
    // scritto, e il percorso concluso (che non va più congelato).
    const pendingSnapshotRef = useRef<{ snapshot: FrozenSessionSnapshot; signature: string } | null>(null);
    const savedSignatureRef = useRef('');
    const completedRef = useRef(false);

    // Derived from questionnaire config
    const formatScoresForPrompt = useMemo(
        () => buildScoresFormatter(questionnaireType, (code, fallback) => tf(factorTranslationKey(questionnaireType, code, 'name'), fallback)),
        [questionnaireType, tf],
    );

    // Score groups for sidebar
    const scoreGroups = useScoreGroups(questionnaireType, scores);

    useEffect(() => {
        const el = messagesRef.current;
        if (!el || !stickToBottom.current) return;
        // scrollTop sul contenitore: scrollIntoView scrolla ogni antenato fino al
        // viewport, e con un aggiornamento di stato per token trascinava l'intera
        // pagina, rendendo impossibile muoversi mentre la risposta arrivava.
        el.scrollTop = el.scrollHeight;
    }, [messages]);

    useEffect(() => {
        setConversationId(undefined);
    }, [questionnaireType, sessionId]);

    useEffect(() => {
        let active = true;
        setRecommendations({ reading: [], strategy: [], advice: [], request: [] });
        if (!sessionId) return () => { active = false; };

        void apiFetch(`/api/session/${encodeURIComponent(sessionId)}/recommendations?lang=${activeLocale}`)
            .then(async (response) => response.ok ? response.json() : null)
            .then((payload) => {
                if (active && payload) setRecommendations(normalizeRecommendationCatalog(payload));
            })
            .catch(() => undefined);

        return () => { active = false; };
    }, [sessionId, activeLocale]);

    useEffect(() => {
        let active = true;
        setSavedDiagrams([]);
        if (sessionId) void apiFetch(`/api/session/${encodeURIComponent(sessionId)}/diagrams`)
            .then(response => response.ok ? response.json() : [])
            .then((items: SavedMessageDiagram[]) => {
                if (active && Array.isArray(items)) setSavedDiagrams(previous => [...items, ...previous]);
            }).catch(() => undefined);
        return () => { active = false; };
    }, [sessionId]);

    const adoptRecommendations = (catalog: RecommendationCatalog | undefined) => {
        if (catalog) setRecommendations(normalizeRecommendationCatalog(catalog));
    };

    // The thread guard adds and closes requests a few seconds after the reply.
    useEffect(() => {
        if (isLoading || !sessionId || preview) return;
        const timer = window.setTimeout(() => {
            void apiFetch(`/api/session/${encodeURIComponent(sessionId)}/recommendations?lang=${activeLocale}`)
                .then(async (response) => response.ok ? response.json() : null)
                .then((payload) => { if (payload) setRecommendations(normalizeRecommendationCatalog(payload)); })
                .catch(() => undefined);
        }, 8000);
        return () => window.clearTimeout(timer);
    }, [isLoading, sessionId, preview, activeLocale]);

    const [revisitItems, setRevisitItems] = useState<StudentRequest[]>([]);
    const revisitSlugRef = useRef<string | null>(null);
    useEffect(() => {
        let active = true;
        if (!sessionId || preview || essential || activeExploration || !currentPhase) {
            setRevisitItems([]);
            return () => { active = false; };
        }
        void apiFetch(`/api/session/${encodeURIComponent(sessionId)}/requests/revisit?phase=${encodeURIComponent(currentPhase)}`)
            .then(async (response) => response.ok ? response.json() : null)
            .then((payload) => { if (active) setRevisitItems(Array.isArray(payload?.request) ? payload.request : []); })
            .catch(() => undefined);
        return () => { active = false; };
    }, [sessionId, preview, essential, activeExploration, currentPhase, recommendations]);

    useEffect(() => {
        if (!isIdea || !sessionId) {
            setIdeaReference(null);
            return;
        }
        void fetchIdeaReference(sessionId).then(setIdeaReference);
    }, [isIdea, sessionId]);

    useEffect(() => {
        return () => {
            requestRef.current?.abort();
        };
    }, []);

    const beginRequest = () => {
        requestRef.current?.abort();
        const controller = new AbortController();
        requestRef.current = controller;
        return controller;
    };

    // Ferma la risposta in corso. Il testo già arrivato resta nel messaggio:
    // interrompere non è annullare, e quel che si è letto vale. Il `finally`
    // della richiesta rimette isLoading a false.
    const stopGeneration = () => {
        requestRef.current?.abort();
    };

    const setLastFeedbackTargets = (strategyIds?: string[], responseId?: string) => {
        if (!strategyIds?.length && !responseId) return;
        setMessages(prev => {
            const copy = [...prev];
            copy[copy.length - 1] = {
                ...copy[copy.length - 1],
                strategyIds,
                responseId,
                feedbackPhase: currentPhase,
            };
            return copy;
        });
    };

    const submitStrategyFeedback = async (messageIndex: number, helpful: boolean) => {
        const message = messages[messageIndex];
        if ((!message?.strategyIds?.length && !message?.responseId) || message.feedback !== undefined) return;
        if (preview) {
            setMessages(prev => prev.map((item, idx) => (
                idx === messageIndex ? { ...item, feedback: helpful } : item
            )));
            return;
        }
        const response = await fetch('/api/strategy-feedback', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                strategy_ids: message.strategyIds || [],
                response_id: message.responseId,
                questionnaire_type: questionnaireType,
                phase: message.feedbackPhase || currentPhase,
                language: activeLocale,
                helpful,
            }),
        });
        if (!response.ok) return;
        setMessages(prev => prev.map((item, idx) => (
            idx === messageIndex ? { ...item, feedback: helpful } : item
        )));
    };

    // Load step definitions and config texts from backend
    useEffect(() => {
        let isMounted = true;

        if (!pathStarted) { setInitialLoading(false); return; }
        const loadData = async () => {
            setInitialLoading(true);
            setPathLoadFailed(false);
            try {
                const res = essential ? null : await fetch(`/api/qsa/guided-ui-texts?questionnaire_type=${questionnaireType}&lang=${activeLocale}`);
                if (res && !res.ok) throw new Error("Unable to load guided steps");

                const data = res ? await res.json() : { guided_steps: essentialSteps(questionnaireType, activeLocale) };
                if (!isMounted) return;

                // The API label is already localized. Static translations are used only
                // for the offline fallback paths.
                const loadedSteps: StepDef[] = essential ? essentialSteps(questionnaireType, activeLocale) : data.guided_steps || [];
                const normalized = normalizeLoadedSteps(questionnaireType, loadedSteps);
                const normalizedSteps = normalized.steps.map((s) => ({
                    ...s,
                    label: normalized.usedFallback
                        ? stepLabel(activeLocale, s.id, s.label)
                        : stripStepOrdinal(s.label),
                }));
                setSteps(normalizedSteps);

                // Obiettivi: niente domande finali né congedo, la sintesi è l'ultima
                // fase e porta la scelta di salvataggio.
                const phaseOrder = [
                    ...normalizedSteps.map((s: StepDef) => s.id),
                    ...(essential || isGoalInstrument(questionnaireType) ? [] : [FIXED_QUESTIONS_ID, FIXED_CONCLUSION_ID]),
                ];
                setPhases(phaseOrder);
                setStageChoiceOn(Boolean(data.stage_choice_ui));
                setNoFollowUpOn(Boolean(data.no_follow_up));
                const sessionScope = `${questionnaireType}:${sessionId}`;
                const shouldRestoreSession = loadedSessionScopeRef.current !== sessionScope;

                // Una fase del percorso Obiettivo precedente riprende nella fase che l'ha assorbita.
                const frozenPhase = frozenSnapshot ? currentGoalPhase(questionnaireType, frozenSnapshot.current_phase, phaseOrder) : '';
                if (frozenSnapshot && frozenSnapshot.session_id === sessionId && shouldRestoreSession && phaseOrder.includes(frozenPhase)) {
                    // Ripristino da snapshot congelato: ha precedenza sulla memoria di sessione.
                    const restoredMessages = frozenSnapshot.messages as ChatMessage[];
                    setCurrentPhase(frozenPhase);
                    setMessages(restoredMessages);
                    const restoredNav = frozenSnapshot.guided_navigation;
                    if (restoredNav) {
                        const validBranches = restoredNav.explorations.filter(row => phaseOrder.includes(row.origin_phase));
                        setNavigation({ ...restoredNav, explorations: validBranches,
                            active_exploration_id: validBranches.some(row => row.id === restoredNav.active_exploration_id) ? restoredNav.active_exploration_id : null });
                        restoredNav.visited.forEach(phase => processedPhases.current.add(phase));
                        const checkpoint = validBranches.find(row => row.id === restoredNav.active_exploration_id)?.checkpoint ?? restoredNav.checkpoints[frozenPhase];
                        if (checkpoint) restoreCheckpoint(checkpoint);
                    } else {
                        // Existing sessions past the agreement have already crossed it.
                        setNavigation({ ...emptyNavigation(), agreement_accepted: !phaseOrder.some(phase => isAgreementStep(questionnaireType, phase)) || !isAgreementStep(questionnaireType, frozenPhase) });
                    }
                    setResponseFormat(frozenSnapshot.response_format ?? "standard");
                    setConversationId(frozenSnapshot.conversation_id ?? undefined);
                    // Negli Obiettivi le etichette sono cambiate: il separatore salvato
                    // non basta a dire che la fase ripresa era gia' aperta.
                    if (essential || (isGoalInstrument(questionnaireType) && restoredMessages.length > 0)) processedPhases.current.add(frozenPhase);
                    if (frozenSnapshot.response_length) {
                        setResponseLength(frozenSnapshot.response_length);
                    }
                    if (frozenSnapshot.reasoning_effort) {
                        setReasoningEffort(frozenSnapshot.reasoning_effort);
                    }
                    if (frozenSnapshot.notebook_context) {
                        setNotebookContext(frozenSnapshot.notebook_context);
                    }
                    if (frozenSnapshot.practice_notebook_id) {
                        setPracticeNotebookId(frozenSnapshot.practice_notebook_id);
                    }
                    setDocenzaGroupIds(frozenSnapshot.group_ids ?? []);
                    setDocenzaTargets({ students: frozenSnapshot.target_students ?? [], practiceIds: frozenSnapshot.target_practice_notebook_ids ?? [] });
                    // Le fasi già aperte restano tali: altrimenti l'effetto di cambio
                    // fase rigenera l'intro della fase ripresa e lo studente si
                    // rilegge la presentazione sotto alla conversazione di prima.
                    const markers: Record<string, string> = {
                        [FIXED_QUESTIONS_ID]: data.text_guided_questions_phase_banner || t('guided.questionsBanner'),
                        [FIXED_CONCLUSION_ID]: data.text_guided_conclusion || t('guided.conclusionText'),
                    };
                    for (const step of normalizedSteps) {
                        markers[step.id] = `--- ${step.label} ---`;
                    }
                    for (const phase of phasesAlreadyOpened(markers, restoredMessages)) {
                        processedPhases.current.add(phase);
                    }
                } else {
                    // Check if we can resume the session state from backend memory
                    try {
                        const memRes = await fetch(`/api/memory/user/${sessionId}`);
                        if (memRes.ok) {
                            const memData = await memRes.json();
                            const restoredPhase = memData.current_phase
                                ? currentGoalPhase(questionnaireType, memData.current_phase as string, phaseOrder)
                                : undefined;
                            if (restoredPhase && phaseOrder.includes(restoredPhase) && shouldRestoreSession) {
                                const restoredQuestionsLabel = data.label_guided_questions || t('guided.questionsLabel');
                                const restoredConclusionLabel = data.label_guided_conclusion || t('guided.conclusionLabel');
                                setCurrentPhase(restoredPhase);
                                setNavigation(prev => ({ ...prev, agreement_accepted: !isAgreementStep(questionnaireType, restoredPhase) }));
                                setMessages([
                                    {
                                        role: 'system',
                                        content: t('guided.resumed', { step:
                                            restoredPhase === FIXED_QUESTIONS_ID
                                                ? restoredQuestionsLabel
                                                : restoredPhase === FIXED_CONCLUSION_ID
                                                ? restoredConclusionLabel
                                                : normalizedSteps.find((s: StepDef) => s.id === restoredPhase)?.label || restoredPhase
                                        })
                                    }
                                ]);
                            } else if (phaseOrder.length > 0 && shouldRestoreSession) {
                                setCurrentPhase(phaseOrder[0]);
                            }
                        } else if (phaseOrder.length > 0 && shouldRestoreSession) {
                            setCurrentPhase(phaseOrder[0]);
                        }
                    } catch {
                        if (phaseOrder.length > 0 && shouldRestoreSession) {
                            setCurrentPhase(phaseOrder[0]);
                        }
                    }
                }
                loadedSessionScopeRef.current = sessionScope;

                // Testi/etichette ora localizzati lato backend per la lingua richiesta
                // (chiave per-lingua con fallback all'italiano): si applicano per ogni lingua.
                setQuestionsLabel(stripStepOrdinal(data.label_guided_questions || t('guided.questionsLabel')));
                setConclusionLabel(stripStepOrdinal(data.label_guided_conclusion || t('guided.conclusionLabel')));
                setQuestionsBanner(data.text_guided_questions_phase_banner || t('guided.questionsBanner'));
                setQuestionsIntro(data.text_guided_questions_intro || t('guided.questionsIntro'));
                setConclusionText(data.text_guided_conclusion || t('guided.conclusionText'));
            } catch {
                if (!isMounted) return;
                if (questionnaireType === 'QSA' && !essential) {
                    // A transport error must not replace the configured path or
                    // start the final questions. Retry the same session instead.
                    setPathLoadFailed(true);
                } else if (essential) {
                    const phases = essentialPhasesFor(questionnaireType);
                    setSteps(essentialSteps(questionnaireType, activeLocale));
                    setPhases([...phases]);
                    setCurrentPhase(phases[0]);
                } else if (questionnaireType === 'SAVICKAS') {
                    setSteps(SAVICKAS_FALLBACK_STEPS.map((s) => ({ ...s, label: stepLabel(activeLocale, s.id, s.label) })));
                    const fallbackOrder = [...SAVICKAS_FALLBACK_STEPS.map((s) => s.id), FIXED_CONCLUSION_ID];
                    setPhases(fallbackOrder);
                    setCurrentPhase(fallbackOrder[0]);
                } else {
                    // Fallback: empty steps, just questions + conclusion
                    setPhases([FIXED_QUESTIONS_ID, FIXED_CONCLUSION_ID]);
                    setCurrentPhase(FIXED_QUESTIONS_ID);
                }
            } finally {
                if (isMounted) setInitialLoading(false);
            }
        };

        loadData();
        return () => { isMounted = false; };
    }, [questionnaireType, sessionId, activeLocale, t, frozenSnapshot, pathStarted, essential, pathLoadAttempt]);

    // Tappe a scelte (F4): senza snapshot il progresso arriva dal server, così
    // le spunte coincidono dopo una ricarica nella stessa sessione.
    useEffect(() => {
        if (!stageChoiceOn || essential || !sessionId || frozenSnapshot) return;
        let active = true;
        fetch(`/api/guided/progress?session_id=${encodeURIComponent(sessionId)}&questionnaire_type=${encodeURIComponent(questionnaireType)}`)
            .then(res => (res.ok ? res.json() : null))
            .then(data => { if (active && data && Array.isArray(data.covered)) setStageCovered(data.covered); })
            .catch(() => {});
        return () => { active = false; };
    }, [stageChoiceOn, essential, sessionId, questionnaireType, frozenSnapshot]);

    // Helpers for current phase
    const getStepDef = (phaseId: string): StepDef | undefined => steps.find(s => s.id === phaseId);

    const getPhaseLabel = (phaseId: string): string => {
        if (phaseId === FIXED_QUESTIONS_ID) return questionsLabel;
        if (phaseId === FIXED_CONCLUSION_ID) return conclusionLabel;
        return getStepDef(phaseId)?.label || phaseId;
    };

    // Tappe libere e stato (fatte/mancanti) per il selettore e il pannello.
    const stageFreeIds = useMemo(() => steps.filter(step => step.free_order).map(step => step.id), [steps]);
    const stageIsFreeOrder = stageChoiceOn && stageFreeIds.length > 0;
    const stageDone = useMemo(() => {
        const done = new Set([...navigation.completed, ...stageCovered]);
        return stageFreeIds.filter(id => done.has(id));
    }, [navigation.completed, stageCovered, stageFreeIds]);
    const stageMissing = stageFreeIds.filter(id => !stageDone.includes(id));
    const stageSynthesisTarget = useMemo(() => {
        if (!stageFreeIds.length) return undefined;
        const last = Math.max(...stageFreeIds.map(id => phases.indexOf(id)));
        return phases[last + 1];
    }, [phases, stageFreeIds]);

    const recordMemoryEvent = async (phaseId: string, completedStep: boolean, userMessage = '') => {
        if (!sessionId || !phaseId) return;
        try {
            await apiFetch('/api/memory/event', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    questionnaire_type: questionnaireType,
                    language: activeLocale,
                    phase: phaseId,
                    step_label: getPhaseLabel(phaseId),
                    completed_step: completedStep,
                    user_message: userMessage,
                }),
            });
        } catch {
            // A memory update must not block the counseling workflow.
        }
    };

    const isAnalysisStep = (phaseId: string): boolean => {
        return phaseId !== FIXED_QUESTIONS_ID && phaseId !== FIXED_CONCLUSION_ID;
    };

    // Somministrazione degli item e congedo: si recita un testo, non si
    // analizza. Sono le due fasi senza riga in `guided_steps`, quindi il server
    // non le riconosce come fa con presentazione e patto: la scelta la annulla
    // qui il client.
    const effortForPhase = (phaseId: string): ReasoningEffort => (
        isAnalysisStep(phaseId) ? reasoningEffort : 'off'
    );

    // Idea: dopo ogni turno il server dice quale passo ripara cio' che manca,
    // e quel passo diventa il contesto del turno seguente. Nessun avanzamento,
    // nessun ordine: si torna indietro quando serve.
    useEffect(() => {
        if (!isIdea || !sessionId || activeExploration) return;
        let cancelled = false;
        void fetchIdeaNextStep(sessionId, activeLocale, ideaVariant, ideaBudget).then((move) => {
            if (cancelled || !move) return;
            setIdeaMove(move);
            processedPhases.current.add(move.step_id);
            setCurrentPhase(move.step_id);
        });
        return () => { cancelled = true; };
    }, [isIdea, sessionId, activeLocale, ideaVariant, ideaBudget, ideaMapVersion, activeExploration]);

    // Phase change handler
    useEffect(() => {
        const voice = openingVoiceRef.current;
        openingVoiceRef.current = null;
        if (!currentPhase || initialLoading || !pathStarted || pathLoadFailed || activeExploration) { voice?.resolve(); return; }
        setNavigation(prev => ({ ...prev, visited: [...new Set([...prev.visited, ...processedPhases.current, currentPhase])] }));
        // Genera l'intro dello step solo alla PRIMA visita: tornando a uno step già
        // visitato (pulsante "Step precedente") si cambia solo il contesto attivo,
        // senza rigenerare messaggi o duplicare il banner.
        if (processedPhases.current.has(currentPhase)) { voice?.resolve(); return; }
        processedPhases.current.add(currentPhase);
        setShowAdvanceSuggestion(false);
        setUserMessagesInPhase(0);

        if (currentPhase === FIXED_QUESTIONS_ID) {
            void recordMemoryEvent(currentPhase, false);
            const phaseMessages: ChatMessage[] = [];
            if (scoresContextOverride) {
                phaseMessages.push({
                    role: 'system',
                    content: `CONTESTO PROFILI COMBINATI:\n${scoresContextOverride}`,
                });
            }
            phaseMessages.push({ role: 'system', content: questionsBanner }, { role: 'assistant', content: questionsIntro });
            setMessages(prev => [...prev, ...phaseMessages]);
            void generateReflectionQuestions(voice);
        } else if (currentPhase === FIXED_CONCLUSION_ID) {
            voice?.resolve();
            void recordMemoryEvent(currentPhase, true);
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: conclusionText,
            }]);
        } else if (isIdea) {
            // Il passo di Idea e' solo il contesto del prossimo turno della
            // persona, non un turno da generare: la conversazione la guida lei.
            voice?.resolve();
        } else {
            const step = getStepDef(currentPhase);
            if (step) {
                generateAnalysis(step, voice);
            } else {
                voice?.resolve();
            }
        }
        // The phase guard above intentionally makes this effect run once per phase.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [currentPhase, initialLoading, pathStarted, pathLoadFailed, activeExploration?.id]);

    const generateReflectionQuestions = async (voice?: OpeningVoice | null) => {
        let opening: string | undefined;
        const controller = beginRequest();
        setIsLoading(true);
        const scoresContext = scoresContextOverride ?? formatScoresForPrompt(scores);
        const reply = createStreamedMessage(setMessages, controller.signal);
        const updateReasoning = (reasoning: string) => {
            // Un <think> che sfugge al provider non deve riaprire il pannello
            // quando lo studente ha scelto «Nessuno».
            if (effortForPhase(FIXED_QUESTIONS_ID) === 'off') return;
            reply.stream({ reasoning });
        };

        setMessages(prev => [...prev, { role: 'assistant', content: '' }]);
        try {
            const result = await streamChat({
                message: 'Based on the profile results and the discussion so far, ask the student ONE open reflective question, on a single aspect: what emerged, what surprised them, or one concrete strategy or first step already discussed during the path. Other questions come in later replies, one at a time. Do not introduce a new strategy, restart the questionnaire, re-run the analysis, or answer the questions yourself.',
                memory_message: '',
                internal_message: true,
                mode: 'generic',
                phase: FIXED_QUESTIONS_ID,
                scores_context: scoresContext,
                session_id: sessionId,
                conversation_id: conversationId,
                questionnaire_type: questionnaireType,
                language: activeLocale,
                max_tokens: 500,
                response_length: responseLength,
                response_format: responseFormat,
                guided_path: guidedPath,
                reasoning_effort: effortForPhase(FIXED_QUESTIONS_ID),
                counselor_id: counselorId,
                idea_variant: isIdea ? ideaVariant : undefined,
                group_ids: isDocenza && docenzaGroupIds.length ? docenzaGroupIds : undefined,
                ...notebookPayload,
                idea_budget: isIdea ? ideaBudget : undefined,
                preview: preview ? true : undefined,
            }, (full) => { reply.stream({ content: full }); voice?.onPartial(full); }, controller.signal, (r) => updateReasoning(r));
            reply.finish();
            if (result.conversation_id) setConversationId(result.conversation_id);
            adoptRecommendations(result.recommendations);
            setLastFeedbackTargets(result.strategy_ids, result.response_id);
            refreshIdeaWorkspace(result.idea_revision_id);
            if (isIdea) setIdeaDrew(result.idea_revision_id != null);
            opening = result.response?.trim() || undefined;
            if (!opening) reply.drop();
        } catch {
            if (!controller.signal.aborted) reply.drop();
        } finally {
            reply.finish();
            voice?.resolve(opening);
            if (requestRef.current === controller) {
                requestRef.current = null;
                setIsLoading(false);
            }
        }
    };

    const generateAnalysis = async (step: StepDef, voice?: OpeningVoice | null) => {
        let opening: string | undefined;
        const controller = beginRequest();
        setIsLoading(true);
        if (messages.length > 0) {
            setMessages(prev => [...prev, { role: 'system', content: `--- ${step.label} ---`, phaseId: step.id }]);
        }

        try {
            const scoresContext = scoresContextOverride ?? formatScoresForPrompt(scores);
            const buildPayload = (forceInlinePrompt: boolean) => {
                if (forceInlinePrompt && step.prompt) {
                    return {
                        message: step.prompt,
                        mode: step.system_prompt_mode,
                        use_phase_prompt: false,
                        scores_context: scoresContext,
                        session_id: sessionId,
                        conversation_id: conversationId,
                        questionnaire_type: questionnaireType,
                        language: activeLocale,
                        max_tokens: 700,
                        response_length: responseLength,
                        response_format: responseFormat,
                        guided_path: guidedPath,
                        reasoning_effort: reasoningEffort,
                        counselor_id: counselorId,
                        idea_variant: isIdea ? ideaVariant : undefined,
                group_ids: isDocenza && docenzaGroupIds.length ? docenzaGroupIds : undefined,
                ...notebookPayload,
                        idea_budget: isIdea ? ideaBudget : undefined,
                        preview: preview ? true : undefined,
                    };
                }
                return {
                    message: '',
                    internal_message: essential,
                    memory_message: essential ? '' : undefined,
                    mode: step.system_prompt_mode,
                    phase: step.id,
                    use_phase_prompt: true,
                    supports_explorations: true,
                    scores_context: scoresContext,
                    session_id: sessionId,
                    conversation_id: conversationId,
                    questionnaire_type: questionnaireType,
                    language: activeLocale,
                    max_tokens: 700,
                    response_length: responseLength,
                    response_format: responseFormat,
                    guided_path: guidedPath,
                    reasoning_effort: reasoningEffort,
                    counselor_id: counselorId,
                    idea_variant: isIdea ? ideaVariant : undefined,
                group_ids: isDocenza && docenzaGroupIds.length ? docenzaGroupIds : undefined,
                ...notebookPayload,
                    idea_budget: isIdea ? ideaBudget : undefined,
                    preview: preview ? true : undefined,
                };
            };

            let responseText = '';
            let advanceSignal = false;
            let streamOk = false;
            let stepErrorCode: string | undefined;
            const reply = createStreamedMessage(setMessages, controller.signal);
            const updateReasoning = (reasoning: string) => {
                if (effortForPhase(step.id) === 'off') return;
                reply.stream({ reasoning });
            };

            setMessages(prev => [...prev, { role: 'assistant', content: '', phaseId: step.id }]);
            try {
                const result = await streamChat(buildPayload(false), (full) => { reply.stream({ content: full }); voice?.onPartial(full); }, controller.signal, (r) => updateReasoning(r));
                reply.finish();
                responseText = result.response || '';
                advanceSignal = result.control_signals.includes(ADVANCE_STEP);
                if (result.conversation_id) setConversationId(result.conversation_id);
                adoptRecommendations(result.recommendations);
                if (result.event_booklet) setEventBookletDraft(result.event_booklet);
                if (result.goal_draft) setGoalDraftValue(result.goal_draft);
                if (questionnaireType === 'FUTURO') {
                    setFuturoCards(parseFuturoCards(result.futuro_cards));
                    setFuturoScenarios(parseFuturoScenarios(result.futuro_scenarios));
                }
                setLastFeedbackTargets(result.strategy_ids, result.response_id);
                refreshIdeaWorkspace(result.idea_revision_id);
                if (isIdea) setIdeaDrew(result.idea_revision_id != null);
                streamOk = true;
            } catch (error) {
                if (controller.signal.aborted) return;
                if (error instanceof ChatProviderError) stepErrorCode = error.code;
                reply.drop();
            }

            const cleanText = responseText.trim();
            if (streamOk && cleanText) {
                const shouldAdvance = advanceSignal;
                opening = cleanText;
                reply.set({ content: cleanText });
                // Obiettivi: la sintesi è l'ultima fase, il percorso è concluso.
                if (!essential && isGoalInstrument(questionnaireType) && step.id === phases[phases.length - 1]) {
                    void recordMemoryEvent(step.id, true);
                }
                // Percorsi a intervista e QPCS: l'utente decide quando cambiare step.
                // Non avanzare automaticamente sulla generazione dello step (nei
                // percorsi a intervista resta valida solo la sintesi).
                if (!essential && shouldAdvance && autoAdvancesOnGenerate(questionnaireType, step.id)) {
                    await advancePhase();
                } else if (essential && essentialSignalAdvances(questionnaireType, step.id, { completed: true, marker: shouldAdvance, entry: true })) {
                    // Obiettivo: l'apertura di «completare l'obiettivo» trova
                    // l'obiettivo gia' definito e passa alla fase successiva.
                    await advancePhase();
                }
            } else if (streamOk && advanceSignal && !essential && advancesOnSignal(questionnaireType) && autoAdvancesOnGenerate(questionnaireType, step.id)) {
                // Apertura fatta del solo segnale: la fase era gia' compiuta.
                reply.drop();
                await advancePhase();
            } else if (streamOk) {
                // Stream ok ma nessun testo di risposta (es. reasoning ha esaurito il budget):
                // non lasciare il vuoto, segnala l'errore così l'utente può ripetere lo step.
                reply.drop();
                setMessages(prev => [...prev, {
                    role: 'assistant',
                    content: t('guided.stepError')
                }]);
            } else {
                setMessages(prev => [...prev, {
                    role: 'assistant',
                    content: chatErrorText(activeLocale as Lang, stepErrorCode) ?? t('guided.stepError')
                }]);
            }
        } catch {
            if (controller.signal.aborted) return;
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: t('guided.stepConnError')
            }]);
        } finally {
            voice?.resolve(opening);
            if (requestRef.current === controller) {
                requestRef.current = null;
                setIsLoading(false);
            }
        }
    };

    const resolveInteractiveMode = (): string => {
        if (isAnalysisStep(currentPhase)) {
            const stepMode = getStepDef(currentPhase)?.system_prompt_mode || 'generic';
            // Strategy questionnaires: a follow-up should not re-generate the full analysis.
            // (tabella + tutti i fattori). Prompt discorsivo e mirato.
            if (questionnaireType === 'QSA' && (stepMode === 'factor' || stepMode === 'second-level')) {
                return 'factor-qa';
            }
            if (questionnaireType === 'QSAr' && (stepMode === 'qsar-factor' || stepMode === 'qsar-second-level')) {
                return 'qsar-factor-qa';
            }
            return stepMode;
        }
        if (questionnaireType === 'SAVICKAS') {
            return 'savickas-interview';
        }
        if (questionnaireType === 'QSAr') {
            return 'qsar-generic';
        }
        return 'generic';
    };

    const handleIdeaReferenceSelect = async (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        event.target.value = '';
        if (!file || !isIdea || isIdeaReferenceUploading) return;
        setIsIdeaReferenceUploading(true);
        try {
            const reference = await uploadIdeaReference(sessionId, file);
            setIdeaReference(reference);
            toast.success(t('idea.reference.uploaded'));
        } catch (error) {
            toast.error(error instanceof Error ? error.message : t('idea.reference.error'));
        } finally {
            setIsIdeaReferenceUploading(false);
        }
    };

    const handleIdeaReferenceDelete = async () => {
        if (!isIdea || !ideaReference || isIdeaReferenceUploading) return;
        if (await deleteIdeaReference(sessionId)) {
            setIdeaReference(null);
            toast.success(t('idea.reference.removed'));
        } else {
            toast.error(t('idea.reference.error'));
        }
    };

    // Chiedere la mappa e' un turno come gli altri, e si vede nella chat: un
    // giro nascosto lascerebbe la persona senza sapere che cosa e' stato
    // chiesto al modello.
    const askForIdeaMap = () => {
        void handleSend({ preventDefault() {} }, t('idea.map.askMessage'));
    };

    const handleSend = async (e: { preventDefault: () => void }, overrideText?: string, audioReady = false, onPartial?: (reply: string) => void) => {
        e.preventDefault();
        const userMessage = (overrideText ?? input).trim();
        const responsePhase = essential ? essentialReplyPhase(questionnaireType, currentPhase) : currentPhase;
        if (!userMessage || isLoading || (currentPhase === FIXED_CONCLUSION_ID && !activeExploration) || (audioBusy && !audioReady)) return;

        turnCheckpointRef.current = captureCheckpoint();
        setMessages(prev => [...prev, { role: 'user', content: userMessage, phaseId: currentPhase, explorationId: activeExploration?.id }]);
        setInput('');
        if (!activeExploration) setUserMessagesInPhase(prev => prev + 1);
        // Una tappa libera è coperta appena lo studente ci scrive: stessa
        // evidenza che usa il server per il progresso.
        if (stageIsFreeOrder && stageFreeIds.includes(currentPhase)) {
            setStageCovered(prev => (prev.includes(currentPhase) ? prev : [...prev, currentPhase]));
        }

        // Patto dei percorsi a intervista: l'accettazione localizzata avanza
        // senza chiamare l'AI.
        if (!activeExploration && acceptsAgreement(questionnaireType, currentPhase, activeLocale, userMessage)) {
            setNavigation(prev => ({ ...prev, agreement_accepted: true }));
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: t('guided.pattoAck'),
            }]);
            return advanceSpeaking(t('guided.pattoAck'), onPartial, () => advancePhase(userMessage, true));
        }

        setIsLoading(true);
        setShowAdvanceSuggestion(false);
        const controller = beginRequest();
        let reply: StreamedMessage<ChatMessage> | undefined;

        try {
            const currentStep = isAnalysisStep(currentPhase) ? getStepDef(currentPhase) : undefined;
            const effectiveMessage = activeExploration ? userMessage : stepInstructionsMessage(questionnaireType, currentStep?.prompt, activeLocale, userMessage);

            // Placeholder dell'assistente, riempito in streaming
            setMessages(prev => [...prev, { role: 'assistant', content: '', phaseId: currentPhase, explorationId: activeExploration?.id }]);
            reply = createStreamedMessage(setMessages, controller.signal);
            const updateReasoning = (reasoning: string) => {
                if (effortForPhase(currentPhase) === 'off') return;
                reply?.stream({ reasoning });
            };

            const chatPayload: Record<string, unknown> = {
                message: effectiveMessage,
                memory_message: userMessage,
                mode: activeExploration ? "generic" : resolveInteractiveMode(),
                supports_explorations: !agreementLocked,
                exploration: explorationPayload(activeExploration),
                phase: activeExploration ? activeExploration.origin_phase : essential ? (questionnaireType === 'QSA' && isEssentialSummaryPhase(currentPhase) ? "qsa-essential-followup" : responsePhase) : currentPhase,
                session_id: sessionId,
                conversation_id: conversationId,
                questionnaire_type: questionnaireType,
                language: activeLocale,
                max_tokens: 900,
                response_length: responseLength,
                response_format: responseFormat,
                guided_path: guidedPath,
                reasoning_effort: effortForPhase(currentPhase),
                counselor_id: counselorId,
                idea_variant: isIdea ? ideaVariant : undefined,
                group_ids: isDocenza && docenzaGroupIds.length ? docenzaGroupIds : undefined,
                ...notebookPayload,
                idea_budget: isIdea ? ideaBudget : undefined,
                preview: preview ? true : undefined,
                revisit_request: revisitSlugRef.current ?? undefined,
            };
            revisitSlugRef.current = null;
            if (scoresContextOverride || essential) {
                chatPayload.scores_context = scoresContextOverride ?? formatScoresForPrompt(scores);
            }
            const result = await streamChat(
                chatPayload,
                (full) => { reply?.stream({ content: full }); onPartial?.(full); },
                controller.signal,
                (r) => updateReasoning(r),
            );
            reply.finish();
            const { response } = result;
            if (result.conversation_id) setConversationId(result.conversation_id);
            adoptRecommendations(result.recommendations);
            if (result.event_booklet) setEventBookletDraft(result.event_booklet);
            if (result.goal_draft) setGoalDraftValue(result.goal_draft);
            if (questionnaireType === 'FUTURO') {
                setFuturoCards(parseFuturoCards(result.futuro_cards));
                setFuturoScenarios(parseFuturoScenarios(result.futuro_scenarios));
            }
            setLastFeedbackTargets(result.strategy_ids, result.response_id);
            if (!activeExploration && !result.exploration) {
                refreshIdeaWorkspace(result.idea_revision_id);
                if (isIdea) setIdeaDrew(result.idea_revision_id != null);
            }

            // Il segnale di avanzamento arriva fuori dal testo (filtro comune).
            const cleanText = (response || '').trim();
            const shouldAdvance = result.control_signals.includes(ADVANCE_STEP);
            if (cleanText) {
                reply.set({ content: cleanText });
            } else {
                reply.drop();
            }
            if (result.exploration) {
                applyExplorationEvent(result.exploration);
                return cleanText || undefined;
            }
            if (activeExploration) return cleanText || undefined;
            if (agreementLocked && shouldAdvance && isAgreementStep(questionnaireType, currentPhase)) {
                setNavigation(prev => ({ ...prev, agreement_accepted: true }));
                return await advanceSpeaking(cleanText, onPartial, () => advancePhase(userMessage, true)) || undefined;
            }
            if (essential && essentialAdvancesOnSignal(questionnaireType)) {
                // La fase resta aperta finche' il modello non la
                // chiude col marcatore su una risposta completata; la fase
                // successiva si apre poi con il suo turno.
                if (essentialSignalAdvances(questionnaireType, currentPhase, { completed: true, marker: shouldAdvance, entry: false })) {
                    return await advanceSpeaking(cleanText, onPartial, () => advancePhase(userMessage)) || undefined;
                } else if (cleanText) {
                    void recordMemoryEvent(currentPhase, false, userMessage);
                }
            } else if (essential && cleanText) {
                processedPhases.current.add(responsePhase);
                setCurrentPhase(responsePhase);
                void recordMemoryEvent(responsePhase, isEssentialSummaryPhase(responsePhase), userMessage);
            }
            if (!essential && shouldAdvance) {
                // Percorsi a intervista e QPCS: l'utente decide quando cambiare step.
                // Non avanzare automaticamente sul marker [[AVANZA_STEP]]; mostra il
                // suggerimento e lascia che sia l'utente a usare il pulsante "prossimo step".
                if (userDecidesAdvance(questionnaireType, currentPhase, cleanText)) {
                    setShowAdvanceSuggestion(true);
                } else {
                    // Turno senza testo: in voce dire dove si va, invece di
                    // segnalare una risposta mancante.
                    const nextPhase = phases[phases.indexOf(currentPhase) + 1];
                    const reply = !cleanText && nextPhase ? `${t(advanceLabelKey(questionnaireType, currentPhase))}: ${getPhaseLabel(nextPhase)}` : cleanText;
                    return await advanceSpeaking(reply, onPartial, () => advancePhase(userMessage)) || undefined;
                }
            }
            return cleanText || undefined;
        } catch (error) {
            reply?.finish();
            if (controller.signal.aborted) return;
            setMessages(prev => [...prev, { role: 'assistant', phaseId: currentPhase, explorationId: activeExploration?.id, content: (error instanceof ChatProviderError ? chatErrorText(activeLocale as Lang, error.code) : null) ?? t('guided.connError') }]);
        } finally {
            if (requestRef.current === controller) {
                requestRef.current = null;
                setIsLoading(false);
            }
        }
    };

    const captureCheckpoint = (): GuidedCheckpoint => ({ draft: inputRef.current, scroll_top: messagesRef.current?.scrollTop ?? 0, user_messages: userMessagesInPhase, advance_suggestion: showAdvanceSuggestion });

    const restoreCheckpoint = (checkpoint: GuidedCheckpoint) => {
        setInput(checkpoint.draft);
        setUserMessagesInPhase(checkpoint.user_messages);
        setShowAdvanceSuggestion(checkpoint.advance_suggestion);
        stickToBottom.current = false;
        window.requestAnimationFrame(() => {
            if (messagesRef.current) messagesRef.current.scrollTop = checkpoint.scroll_top;
        });
    };

    const saveCurrentCheckpoint = () => {
        const checkpoint = captureCheckpoint();
        setNavigation(prev => activeExploration
            ? { ...prev, explorations: prev.explorations.map(row => row.id === activeExploration.id ? { ...row, checkpoint } : row) }
            : { ...prev, checkpoints: { ...prev.checkpoints, [currentPhase]: checkpoint } });
    };

    const selectPhase = (target: string, accepted = navigation.agreement_accepted) => {
        if (isLoading || (!activeExploration && target === currentPhase) || !canSelectPhase(phases, target, agreementPhase, accepted)) return;
        saveCurrentCheckpoint();
        setNavigation(prev => ({ ...prev, active_exploration_id: null }));
        setShowExplorationForm(false);
        const checkpoint = navigation.checkpoints[target];
        if (checkpoint) restoreCheckpoint(checkpoint);
        else { setInput(''); setShowAdvanceSuggestion(false); setUserMessagesInPhase(0); stickToBottom.current = true; }
        setCurrentPhase(target);
    };

    // Tappe a scelta (F4): scelta di una tappa o salto alla sintesi.
    const chooseStage = (target: string) => {
        setStageChoices(null);
        setConfirmSynthesis(false);
        selectPhase(target);
    };
    const goToSynthesis = () => {
        setStageChoices(null);
        setConfirmSynthesis(false);
        if (stageSynthesisTarget) selectPhase(stageSynthesisTarget);
    };

    const openExploration = (id?: string) => {
        if (isLoading || agreementLocked || activeExploration) return;
        const existing = navigation.explorations.find(row => row.id === id);
        saveCurrentCheckpoint();
        const branch = existing ?? { id: crypto.randomUUID(), title: explorationTitle.trim(), origin_phase: currentPhase, origin_label: getPhaseLabel(currentPhase), checkpoint: emptyCheckpoint() };
        if (!branch.title) return;
        setNavigation(prev => ({ ...prev, active_exploration_id: branch.id, explorations: existing ? prev.explorations : [...prev.explorations, branch] }));
        setCurrentPhase(branch.origin_phase);
        restoreCheckpoint(branch.checkpoint);
        setExplorationTitle('');
        setShowExplorationForm(false);
    };

    const returnToPath = () => {
        if (isLoading || !activeExploration) return;
        saveCurrentCheckpoint();
        setNavigation(prev => ({ ...prev, active_exploration_id: null }));
        setCurrentPhase(activeExploration.origin_phase);
        restoreCheckpoint(navigation.checkpoints[activeExploration.origin_phase] ?? emptyCheckpoint());
    };

    const applyExplorationEvent = (event: ExplorationEvent) => {
        // QSA's voluntary summary follow-up uses a virtual reply phase;
        // its visible checkpoint remains the summary.
        const originPhase = event.origin_phase === 'qsa-essential-followup' && currentPhase === 'qsa-essential-summary' ? currentPhase : event.origin_phase;
        if (originPhase !== currentPhase) return;
        if (event.action === 'open' && !activeExploration && !agreementLocked) {
            // The consent and first reply belong to the new branch. Apply on
            // the completed frame only, including after interrupted continuations.
            const checkpoint = { ...(turnCheckpointRef.current ?? captureCheckpoint()), draft: '', user_messages: userMessagesInPhase };
            setNavigation(prev => ({ ...prev, active_exploration_id: event.id,
                checkpoints: { ...prev.checkpoints, [currentPhase]: checkpoint },
                explorations: [...prev.explorations, { ...explorationPayload(event)!, origin_phase: originPhase, title: getPhaseLabel(currentPhase), origin_label: getPhaseLabel(currentPhase), checkpoint: emptyCheckpoint() }] }));
            setMessages(prev => prev.map((message, index) => index >= prev.length - 2 ? { ...message, explorationId: event.id } : message));
            stickToBottom.current = true;
        } else if (event.action === 'return' && activeExploration) {
            // Response handler runs while busy: finish the completed transition directly.
            setNavigation(prev => ({ ...prev, active_exploration_id: null,
                explorations: prev.explorations.map(row => row.id === activeExploration.id ? { ...row, checkpoint: captureCheckpoint() } : row) }));
            restoreCheckpoint(navigation.checkpoints[activeExploration.origin_phase] ?? emptyCheckpoint());
        }
    };

    const advancePhase = async (userMessage = '', accepted = navigation.agreement_accepted) => {
        if (activeExploration || (agreementLocked && !accepted)) return false;
        setShowAdvanceSuggestion(false);
        setNavigation(prev => ({ ...prev, completed: [...new Set([...prev.completed, currentPhase])] }));
        await recordMemoryEvent(currentPhase, true, userMessage);
        // Tappe a scelta (F4): da una tappa libera non si va in ordine, si
        // scelgono le tappe rimaste (o si va alla sintesi quando non ne restano).
        if (stageIsFreeOrder) {
            const covered = [...new Set([...navigation.completed, currentPhase, ...stageCovered])];
            // #1230: la tappa nominata dallo studente vince sull'ordine.
            const asked = stageRequest({ phases, freeIds: stageFreeIds, covered, current: currentPhase, message: userMessage, accepted,
                labels: Object.fromEntries(stageFreeIds.map(id => [id, getPhaseLabel(id)])) });
            if (asked?.mode === 'jump') {
                saveCurrentCheckpoint();
                setInput('');
                stickToBottom.current = true;
                setCurrentPhase(asked.target);
                return true;
            }
            const choice = asked ?? nextTargets(phases, stageFreeIds, covered, currentPhase, accepted);
            if (choice.mode === 'choose') {
                setStageChoices(choice.options);
                setConfirmSynthesis(false);
                return true;
            }
            if (choice.mode === 'synthesis' && choice.options[0]) {
                saveCurrentCheckpoint();
                setInput('');
                stickToBottom.current = true;
                setCurrentPhase(choice.options[0]);
                return true;
            }
        }
        const target = phases[phases.indexOf(currentPhase) + 1];
        if (target) {
            // AI completion is still inside its request; avoid the manual busy guard.
            saveCurrentCheckpoint();
            setInput('');
            stickToBottom.current = true;
            setCurrentPhase(target);
        }
        return !!target;
    };

    // In voce il turno che avanza resta aperto finché lo step successivo non ha
    // scritto la sua apertura: la risposta letta è la loro unione.
    const advanceSpeaking = async (reply: string, onPartial: ((text: string) => void) | undefined, advance: () => Promise<boolean>) => {
        if (!onPartial) { await advance(); return reply; }
        const join = (opening?: string) => [reply, opening?.trim()].filter(Boolean).join('\n\n');
        const opening = new Promise<string | undefined>(resolve => {
            openingVoiceRef.current = { onPartial: text => onPartial(join(text)), resolve };
        });
        if (!(await advance())) {
            openingVoiceRef.current?.resolve();
            openingVoiceRef.current = null;
        }
        return join(await opening);
    };

    const goToPreviousStep = () => {
        const target = phases[phases.indexOf(currentPhase) - 1];
        if (target) selectPhase(target);
    };

    const repeatCurrentStep = () => {
        if (isLoading || activeExploration || currentPhase === FIXED_CONCLUSION_ID) return;
        if (currentPhase === FIXED_QUESTIONS_ID) {
            void generateReflectionQuestions();
            return;
        }
        const step = getStepDef(currentPhase);
        if (step) generateAnalysis(step);
    };

    // Stato congelabile della chat: lo usano il fiocco di neve e
    // l'autosalvataggio.
    const buildSnapshot = (): FrozenSessionSnapshot => ({
        session_id: sessionId,
        path_id: planOrigin?.pathId ?? frozenSnapshot?.path_id ?? undefined,
        path_step_id: planOrigin?.stepId ?? frozenSnapshot?.path_step_id ?? undefined,
        questionnaire_type: questionnaireType,
        messages,
        guided_navigation: { ...navigation,
            visited: [...new Set([...navigation.visited, ...processedPhases.current])],
            checkpoints: activeExploration ? navigation.checkpoints : { ...navigation.checkpoints, [currentPhase]: captureCheckpoint() },
            explorations: navigation.explorations.map(row => row.id === activeExploration?.id ? { ...row, checkpoint: captureCheckpoint() } : row),
        },
        current_phase: currentPhase,
        scores,
        counselor_id: counselorId,
        experience: 'standard',
        conversation_id: conversationId,
        locale: activeLocale,
        response_length: responseLength,
        response_format: responseFormat,
        guided_path: guidedPath,
        reasoning_effort: reasoningEffort,
        notebook_context: notebookContext !== 'default' ? notebookContext : undefined,
        practice_notebook_id: notebookContext === 'practice' && practiceNotebookId ? practiceNotebookId : undefined,
        group_ids: isDocenza ? docenzaGroupIds : undefined,
        target_students: isDocenza ? docenzaTargets.students : undefined,
        target_practice_notebook_ids: isDocenza ? docenzaTargets.practiceIds : undefined,
        label: `${questionnaireType} — ${getPhaseLabel(currentPhase)}`,
    });

    // A new attempt must wait until the visible previous attempt is safely saved.
    useEffect(() => {
        registerAttemptSave?.(async () => {
            if (isLoading) throw new Error('chat_busy');
            if (completedRef.current) return;
            onSaveState?.('saving');
            try { await freezeSession(buildSnapshot()); onSaveState?.('saved'); }
            catch (error) { onSaveState?.('error'); throw error; }
        });
        return () => registerAttemptSave?.(null);
    });

    // Scrive lo snapshot in attesa. Chiamata dal timer di fine turno e, per
    // sicurezza, quando si lascia lo strumento.
    const flushAutoFreeze = useCallback(async (options: { keepalive?: boolean } = {}) => {
        const pending = pendingSnapshotRef.current;
        if (!pending || completedRef.current) return;
        pendingSnapshotRef.current = null;
        savedSignatureRef.current = pending.signature;
        try {
            onSaveState?.('saving');
            await freezeSession(pending.snapshot, options);
            onSaveState?.('saved');
        } catch {
            // Silenzioso: la sessione continua e il turno successivo riprova.
            savedSignatureRef.current = '';
            onSaveState?.('error');
        }
    }, [onSaveState]);

    // Congela la sessione: salva lo stato visibile lato server e lascia che il
    // chiamante chiuda la chat. Lo studente la riprende da qualsiasi dispositivo.
    const handleFreeze = async () => {
        if (isLoading) return;
        try {
            const snapshot = buildSnapshot();
            await freezeSession(snapshot);
            pendingSnapshotRef.current = null;
            savedSignatureRef.current = autoFreezeSignature({ messages, currentPhase, responseLength, responseFormat, guidedPath, notebookContext: notebookSignature, groupIds: docenzaGroupIds, navigation: { ...navigation, input } });
            toast.success(t('frozen.frozen'));
            onFrozen?.(snapshot.notebook_context === 'practice' && Boolean(snapshot.practice_notebook_id));
        } catch {
            toast.error(t('toast.error'));
        }
    };

    // Fine percorso: lo snapshot viene cancellato da chi chiude la chat, quindi
    // l'autosalvataggio deve smettere prima di uscire, o lo ricrea.
    const handleComplete = () => {
        completedRef.current = true;
        pendingSnapshotRef.current = null;
        onComplete();
    };

    // A fine turno lo stato va sul server da solo: uscire dallo strumento non
    // chiede più il gesto manuale.
    useEffect(() => {
        if (preview) return;
        if (!shouldAutoFreeze({
            sessionId,
            messageCount: planOrigin && currentPhase ? Math.max(2, messages.length) : messages.length,
            isLoading,
            completed: completedRef.current,
        })) return;
        const signature = autoFreezeSignature({ messages, currentPhase, responseLength, responseFormat, guidedPath, notebookContext: notebookSignature, groupIds: docenzaGroupIds, navigation: { ...navigation, input } });
        if (signature === savedSignatureRef.current) return;
        pendingSnapshotRef.current = { snapshot: buildSnapshot(), signature };
        const timer = window.setTimeout(() => { void flushAutoFreeze(); }, AUTO_FREEZE_DELAY_MS);
        return () => window.clearTimeout(timer);
        // buildSnapshot legge lo stato corrente a ogni render: le dipendenze qui
        // sono quello che rende lo snapshot diverso dal precedente.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [messages, currentPhase, responseLength, responseFormat, guidedPath, notebookSignature, docenzaGroupIds, navigation, input, isLoading, sessionId, preview, planOrigin?.pathId, planOrigin?.stepId]);

    // Uscita dallo strumento con un turno ancora in attesa: `pagehide` copre tab
    // chiusa, ricarica e link che lasciano la pagina (il logo dell'header è un
    // link vero); lo smontaggio copre il tasto indietro e il cambio di schermata.
    useEffect(() => {
        if (preview) return;
        const onPageHide = () => { void flushAutoFreeze({ keepalive: true }); };
        window.addEventListener('pagehide', onPageHide);
        return () => {
            window.removeEventListener('pagehide', onPageHide);
            void flushAutoFreeze();
        };
    }, [flushAutoFreeze, preview]);

    if (!pathStarted) return <div className="mx-auto w-full max-w-md space-y-4 p-4">
        {onBack && <button type="button" onClick={onBack} className="min-h-control text-sm text-ink-muted">{t('nav.back')}</button>}
        <Card variant="flat"><fieldset className="space-y-3">
            <legend className="px-1 font-semibold text-ink">{chatPreferenceLabel(activeLocale, questionnaireType === 'QSA' ? 'choose' : 'choosePath')}</legend>
            {/* Solo gli strumenti con versione essenziale mostrano la scelta; il QSA mantiene la domanda sul profilo. */}
            {(['complete', 'essential'] as const).map(path => <label key={path} className="flex cursor-pointer items-start gap-3 rounded-control border border-line p-3">
                <input type="radio" name="qsa-path" value={path} checked={guidedPath === path} onChange={() => setGuidedPath(path)} className="mt-1" />
                <span><span className="block font-semibold">{chatPreferenceLabel(activeLocale, path)}</span>
                    <span className="text-sm text-ink-muted">{chatPreferenceLabel(activeLocale, path === 'essential' ? (questionnaireType === 'QSA' ? 'essentialHelp' : 'essentialHelpGoal') : 'completeHelp')}</span></span>
            </label>)}
            {/* Il formato è scelto nella pagina Impostazioni del flusso: qui
                resta solo il bivio del percorso, per non chiederlo due volte. */}
            <Button onClick={() => { setInitialLoading(true); setPathStarted(true); }} className="w-full">{chatPreferenceLabel(activeLocale, 'start')}</Button>
        </fieldset></Card>
    </div>;

    // Loading state
    if (initialLoading) {
        return (
            <div className="flex min-h-chat items-center justify-center lg:h-chat">
                <div role="status" aria-label={t('guided.loading')} className="w-full max-w-md space-y-3 p-4">
                    <Skeleton className="h-16 w-4/5" />
                    <Skeleton className="ml-auto h-10 w-3/5" />
                    <Skeleton className="h-16 w-4/5" />
                </div>
            </div>
        );
    }

    if (pathLoadFailed) return <div className="mx-auto w-full max-w-md space-y-4 p-4">
        {onBack && <button type="button" onClick={onBack} className="min-h-control text-sm text-ink-muted">{t('nav.back')}</button>}
        <Callout variant="danger">
            <p>{chatLayoutLabel(activeLocale, 'pathLoadError')}</p>
            <Button className="mt-2" onClick={() => setPathLoadAttempt(attempt => attempt + 1)}>{chatLayoutLabel(activeLocale, 'retry')}</Button>
        </Callout>
    </div>;

    const currentStepIndex = phases.indexOf(currentPhase) + 1;
    const totalSteps = phases.length;
    const sidebarPhases = phases;
    const hasScoreEntries = scoreGroups.some(group => group.entries.length > 0);
    const isAgreementPhase = isAgreementStep(questionnaireType, currentPhase);
    // Dall'ultima fase non si passa oltre: negli Obiettivi è la sintesi, con
    // bozza e scelta di salvataggio; altrove il congedo.
    const hasNextPhase = phases.indexOf(currentPhase) < phases.length - 1;
    const goalFinal = !essential && isGoalInstrument(questionnaireType) && phases.length > 0 && !hasNextPhase;
    const quickReplies: QuickReply[] = (activeExploration ? [] : interviewQuickReplies(questionnaireType, currentPhase, {
        analysisStep: isAnalysisStep(currentPhase),
        suggestion: showAdvanceSuggestion,
        userMessages: userMessagesInPhase,
    }, noFollowUpOn)).filter((reply) => reply.action !== 'advance' || hasNextPhase)
        .map(({ key, ...reply }) => ({ ...reply, label: t(key) }));
    // Annuncio per screen reader. Il trascritto è un role="log": va bene per
    // navigarlo, ma da solo non dice nulla mentre la risposta arriva. Un
    // aria-live sul contenitore riannuncerebbe a ogni token dello streaming,
    // quindi la regione qui sotto porta due soli stati: "sto elaborando" mentre
    // la richiesta è aperta, e il testo della risposta una volta chiusa.
    const lastMessage = messages[messages.length - 1];
    // La bolla vuota dell'assistente e' gia' in lista (e visibile in questo
    // ramo, se si sta usando Idea): il pendente in coda ripeterebbe l'attesa.
    const lastVisible = visibleMessages[visibleMessages.length - 1]?.message;
    const awaitingAssistantBubble = lastVisible?.role === 'assistant' && !lastVisible.content.trim();
    const liveAnnouncement = isLoading
        ? t('guided.processing')
        : lastMessage?.role === 'assistant' && stripControlMarkers(lastMessage.content)
            ? stripControlMarkers(lastMessage.content)
            : '';

    // Nessun segnaposto d'attesa: la casella resta scrivibile mentre la risposta
    // arriva, così il pensiero successivo si scrive quando nasce.
    const inputPlaceholder = isAgreementPhase
        ? t('guided.input.pattoPlaceholder')
        : t('guided.input.placeholder');
    const canGoPrevious = phases.indexOf(currentPhase) > 0;
    const showRepeatStep = currentPhase !== FIXED_CONCLUSION_ID;
    const essentialSummary = essential && isEssentialSummaryPhase(currentPhase);
    const hasStepNavigation = phases.length > 0;

    const nextStepLabel = stageIsFreeOrder && stageFreeIds.includes(currentPhase)
        ? t('guided.stageChoice.next')
        : t(advanceLabelKey(questionnaireType, currentPhase));
    // Nella barra in fondo: fase in cui si è e fase a cui si punta. Da una
    // tappa libera la prossima dipende dalla scelta, quindi non si anticipa
    // (la fase calcolata resta quella lineare; cambia solo l'etichetta).
    const targetPhase = hasNextPhase
        ? phases[phases.indexOf(currentPhase) + 1]
        : undefined;
    const hideStageTarget = stageIsFreeOrder && stageFreeIds.includes(currentPhase);
    const targetPhaseLabel = targetPhase && !hideStageTarget ? getPhaseLabel(targetPhase) : null;
    const stepButtonClass = 'h-control w-[44px] shrink-0 p-0';
    const messageActionClass = 'chat-action-item flex min-h-control w-full items-center gap-2 rounded-control px-2 text-left text-sm text-ink-muted hover:bg-surface-sunken disabled:opacity-50';
    const renderStepNavigation = () => (
        <div className="flex shrink-0 items-center gap-1">
            {!activeExploration && (essentialSummary || goalFinal) && <Button type="button" variant="secondary" disabled={isLoading} onClick={handleComplete}>{chatPreferenceLabel(activeLocale, "finish")}</Button>}
            <Tooltip content={t('guided.prevStep')} side="top">
                <Button type="button" variant="ghost" className={stepButtonClass} aria-label={t('guided.prevStep')} disabled={isLoading || !canGoPrevious || !!activeExploration} onClick={goToPreviousStep}>
                    <ChevronLeft className="h-5 w-5" aria-hidden="true" />
                </Button>
            </Tooltip>
            {showRepeatStep && <Tooltip content={t('guided.repeatStep')} side="top">
                <Button type="button" variant="ghost" className={stepButtonClass} aria-label={t('guided.repeatStep')} disabled={isLoading || !!activeExploration} onClick={repeatCurrentStep}>
                    <RotateCcw className="h-5 w-5" aria-hidden="true" />
                </Button>
            </Tooltip>}
            <Tooltip content={nextStepLabel} side="top">
                <Button type="button" variant="ghost" className={stepButtonClass} aria-label={nextStepLabel} disabled={isLoading || !hasNextPhase || agreementLocked || !!activeExploration} onClick={() => void advancePhase()}>
                    {currentPhase === FIXED_QUESTIONS_ID ? <CheckCircle2 className="h-5 w-5" aria-hidden="true" /> : <ChevronRight className="h-5 w-5" aria-hidden="true" />}
                </Button>
            </Tooltip>
        </div>
    );
    const stepNavigation = !isIdea && hasStepNavigation ? <nav aria-label={chatLayoutLabel(activeLocale, 'navigation')} className="flex shrink-0 items-center justify-between gap-2 bg-surface-sunken px-2 py-1 lg:rounded-card lg:border lg:border-line lg:px-3">
        <div className="flex min-w-0 items-center gap-2 text-xs font-semibold text-ink-muted">
            {/* Il congelamento sta nella barra di avanzamento, a sinistra del
                contatore di passo: un gesto deliberato, fuori dal menu. */}
            {currentPhase !== FIXED_CONCLUSION_ID && !preview && <Tooltip content={t('frozen.freeze')} side="top">
                <button
                    type="button"
                    onClick={() => void handleFreeze()}
                    disabled={isLoading || !sessionId}
                    aria-label={t('frozen.freeze')}
                    className="flex h-control w-control shrink-0 items-center justify-center rounded-control border border-line bg-surface text-ink-muted transition-colors hover:border-brand-line hover:bg-brand-soft hover:text-link disabled:cursor-not-allowed disabled:opacity-50"
                >
                    <Snowflake className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
            </Tooltip>}
            <span className="min-w-0">{chatLayoutLabel(activeLocale, 'step')} {currentStepIndex}/{totalSteps}</span>
            <span className="ml-2 hidden font-semibold text-ink lg:inline">{getPhaseLabel(currentPhase)}</span>
            {targetPhaseLabel && <>
                <ArrowRight className="mx-1 h-4 w-4 text-ink-muted" aria-hidden="true" />
                <span className="hidden font-semibold text-ink-muted lg:inline">{targetPhaseLabel}</span>
            </>}
        </div>
        {renderStepNavigation()}
    </nav> : null;

    // Tappe a scelta (F4): il pannello separa apertura fissa, blocco libero e
    // chiusura fissa. Fuori dal flag resta l'elenco unico di oggi.
    const stageFirstFreeIndex = stageIsFreeOrder ? Math.min(...stageFreeIds.map(id => phases.indexOf(id))) : -1;
    const stageLastFreeIndex = stageIsFreeOrder ? Math.max(...stageFreeIds.map(id => phases.indexOf(id))) : -1;
    const stageOpeningPhases = stageIsFreeOrder ? phases.slice(0, stageFirstFreeIndex) : [];
    const stageFreePhases = stageIsFreeOrder ? phases.slice(stageFirstFreeIndex, stageLastFreeIndex + 1) : [];
    const stageClosingPhases = stageIsFreeOrder ? phases.slice(stageLastFreeIndex + 1) : [];

    const renderPhaseRow = (phaseId: string, closePanel: () => void) => {
        const isActive = !activeExploration && currentPhase === phaseId;
        const phaseIndex = phases.indexOf(phaseId);
        const isFreeStage = stageIsFreeOrder && stageFreeIds.includes(phaseId);
        const isDone = isFreeStage ? stageDone.includes(phaseId) : navigation.completed.includes(phaseId);
        const visited = navigation.visited.includes(phaseId);
        return (
            <div key={phaseId}>
                <button type="button" data-path-phase={phaseId} aria-current={isActive ? 'step' : undefined}
                    disabled={isLoading || !canNavigate(phaseId)}
                    onClick={() => { selectPhase(phaseId); closePanel(); }}
                    className={cn('flex min-h-control w-full items-center gap-2 rounded-control p-2 text-left text-xs transition-colors focus-visible:outline-2 focus-visible:outline-focus disabled:opacity-50', isActive ? 'bg-surface-raised font-semibold text-ink' : 'text-ink-muted hover:bg-surface-sunken')}>
                    <span className={cn('flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-xs', isActive || visited ? 'border-ink-body bg-ink-body text-surface' : 'border-line-strong bg-surface')}>
                        {isDone ? <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            : isFreeStage ? (isActive ? <span aria-hidden="true">•</span> : null)
                            : phaseIndex + 1}
                    </span>
                    <span className="min-w-0 flex-1">{getPhaseLabel(phaseId)}</span>
                    {isFreeStage && isActive && <span className="text-[10px] text-ink-muted">{t('guided.stageChoice.current')}</span>}
                    {isFreeStage && !isDone && !isActive && <span className="text-[10px] text-ink-muted">{t('guided.stageChoice.missing')}</span>}
                    {phaseId === stageSynthesisTarget && stageMissing.length > 0 && <span className="text-[10px] text-ink-muted">{t('guided.stageChoice.synthesisMissing', { count: stageMissing.length })}</span>}
                    {(isDone || visited) && <span className="sr-only">{isDone ? navCopy.completed : navCopy.visited}</span>}
                </button>
                {navigation.explorations.filter(row => row.origin_phase === phaseId).map(branch => (
                    <button type="button" key={branch.id} disabled={isLoading || !!activeExploration}
                        aria-label={`${navCopy.resume}: ${branch.title}`} aria-current={activeExploration?.id === branch.id ? 'true' : undefined}
                        onClick={() => { openExploration(branch.id); closePanel(); }}
                        className="ml-4 flex min-h-control w-[calc(100%-1rem)] items-center gap-2 rounded-control px-2 text-left text-xs text-link hover:bg-brand-soft disabled:opacity-50">
                        <GitBranch className="h-4 w-4 shrink-0" aria-hidden="true" /><span className="break-words">{branch.title}</span>
                    </button>
                ))}
            </div>
        );
    };

    const renderConversationOptions = (openPanel: (panel?: 'path' | 'scores' | 'resources' | 'idea') => void) => (
        <ChatActionsPopover label={chatLayoutLabel(activeLocale, 'options')}>
            {close => <div className="divide-y divide-line">
                {/* Sezioni del menù (#682): Azioni · Mostra · Risposte · Guida. */}
                <ChatMenuSection title={chatLayoutLabel(activeLocale, 'menuActions')}>
                    {currentPhase !== FIXED_CONCLUSION_ID && <>
                        <div ref={setVoiceOptionsContainer} />
                        {!voiceMode && <button type="button" className={messageActionClass} disabled={isLoading || audioBusy} onClick={() => { close(); setVoiceMode(true); }}>
                            <Mic className="h-4 w-4 shrink-0" />{t('audio.voice.title')}
                        </button>}
                    </>}
                    <button type="button" className={messageActionClass} disabled={isLoading || !!activeExploration || agreementLocked || !currentPhase || currentPhase === FIXED_CONCLUSION_ID} onClick={() => { close(); setShowExplorationForm(true); }}>
                        <GitBranch className="h-4 w-4 shrink-0" aria-hidden="true" />{navCopy.open}
                    </button>
                    {currentPhase !== FIXED_CONCLUSION_ID && <>
                        {!voiceMode && <AudioSendOption compact />}
                        <AudioLanguageOption compact />
                    </>}
                </ChatMenuSection>
                {/* Da desktop il pannello ha già le sue schede: basta una voce per aprirlo. */}
                <ChatMenuSection title={chatLayoutLabel(activeLocale, 'menuShow')}>
                    {desktop && <button type="button" className={messageActionClass} onClick={() => { close(); openPanel(); }}>
                        <PanelLeft className="h-4 w-4 shrink-0" aria-hidden="true" />{chatLayoutLabel(activeLocale, 'panel')}
                        {recommendations.reading.length + recommendations.strategy.length > 0 && <span className="ml-auto text-xs">{recommendations.reading.length + recommendations.strategy.length}</span>}
                    </button>}
                    {!desktop && isIdea && <button type="button" className={messageActionClass} onClick={() => { close(); openPanel('idea'); }}>
                        <PanelLeft className="h-4 w-4 shrink-0" aria-hidden="true" />{t('idea.workspace.title')}
                    </button>}
                    {!desktop && !isIdea && <button type="button" className={messageActionClass} onClick={() => { close(); openPanel('path'); }}>
                        <PanelLeft className="h-4 w-4 shrink-0" aria-hidden="true" />{t('guided.path')}
                    </button>}
                    {!desktop && hasScoreEntries && <button type="button" className={messageActionClass} onClick={() => { close(); openPanel('scores'); }}>
                        <BarChart3 className="h-4 w-4 shrink-0" aria-hidden="true" />{t('guided.scores')}
                    </button>}
                    {!desktop && recommendations.reading.length + recommendations.strategy.length > 0 && <button type="button" className={messageActionClass} aria-label={t('recommendations.title')} onClick={() => { close(); openPanel('resources'); }}>
                        <BookOpen className="h-4 w-4 shrink-0" aria-hidden="true" />{t('recommendations.title')}
                        <span className="ml-auto text-xs">{recommendations.reading.length + recommendations.strategy.length}</span>
                    </button>}
                </ChatMenuSection>
                {currentPhase !== FIXED_CONCLUSION_ID && <ChatResponseSettings locale={activeLocale}
                    format={{ value: responseFormat, onChange: setResponseFormat, disabled: isLoading || !classAllowsFormat }}
                    length={{ value: responseLength, onChange: setResponseLength, disabled: isLoading || !classAllowsLength }}
                    reasoning={reasoningCapable ? { value: reasoningEffort, onChange: setReasoningEffort, disabled: isLoading || !classAllowsReasoning, mandatory: reasoningMandatory } : undefined}>
                    {isTeacherUser && <ChatMenuSetting icon={<NotebookPen className="h-4 w-4 shrink-0" aria-hidden="true" />}
                        label={t('notebookContext.label')} value={t(`notebookContext.${notebookContext}`)} title={t('notebookContext.label')}>
                        <NotebookContextSelector list value={notebookContext} onChange={changeNotebookContext} disabled={isLoading} options={isDocenza ? DOCENZA_NOTEBOOK_OPTIONS : undefined} />
                        {notebookContext === 'practice' && <PracticeNotebookPicker value={practiceNotebookId} onChange={changePracticeNotebookId} disabled={isLoading} />}
                    </ChatMenuSetting>}
                </ChatResponseSettings>}
                <div className="px-2 pt-2"><GuideHelpLink task="chat" /></div>
            </div>}
        </ChatActionsPopover>
    );

    const conversation = (
        <div className="space-y-4">
        <ChatGPTUsageBadge />
        <ChatWorkspace locale={activeLocale} subtitle={getPhaseLabel(currentPhase)}
            onBack={onBack}
            advancement={stepNavigation}
            panelBounds={isIdea ? IDEA_PANEL_BOUNDS : undefined}
            preferenceKey={isIdea ? 'cb_chat_panel_idea' : undefined}
            sidebar={(closePanel, mobilePanel) => <>
                {/* Idea: mappa e rami accanto alla conversazione. Il percorso e
                    i consigli qui sotto non esistono in questo strumento. */}
                {isIdea && !activeExploration && (
                    <IdeaPanel
                        sessionId={sessionId}
                        version={ideaMapVersion}
                        locale={activeLocale}
                        variant={ideaVariant}
                        move={ideaMove}
                        budget={ideaBudget}
                        onBudgetChange={setIdeaBudget}
                        onFocusMoved={() => setIdeaMapVersion((value) => value + 1)}
                        drew={ideaDrew}
                        onAskForMap={askForIdeaMap}
                    />
                )}
                {/* Phase Progress — per Idea non esiste una sequenza da mostrare:
                    il passo successivo dipende da cosa manca alla mappa. */}
                <Card variant="flat" hidden={isIdea || (mobilePanel !== null && mobilePanel !== 'path')} className="overflow-hidden py-0">
                    <div id="guided-path-panel" className="space-y-3 p-4">
                        <div className="hidden items-center justify-between lg:flex">
                            <h3 className="text-sm font-semibold text-ink-body">{t('guided.path')}</h3>
                            <span className="text-xs text-ink-muted">{currentStepIndex}/{totalSteps}</span>
                        </div>

                    <div className="space-y-2">
                        {agreementLocked && <p className="text-xs text-ink-muted">{navCopy.agreement}</p>}
                        {stageIsFreeOrder ? (
                            <>
                                {stageOpeningPhases.map(phaseId => renderPhaseRow(phaseId, closePanel))}
                                <p className="px-2 pt-1 text-[10px] font-semibold tracking-wide text-ink-muted">{t('guided.stageChoice.freeHeader')}</p>
                                {stageFreePhases.map(phaseId => renderPhaseRow(phaseId, closePanel))}
                                {stageClosingPhases.length > 0 && <p className="px-2 pt-1 text-[10px] font-semibold tracking-wide text-ink-muted">{t('guided.stageChoice.closingHeader')}</p>}
                                {stageClosingPhases.map(phaseId => renderPhaseRow(phaseId, closePanel))}
                            </>
                        ) : sidebarPhases.map(phaseId => renderPhaseRow(phaseId, closePanel))}
                    </div>

                    </div>
                </Card>

                <div hidden={mobilePanel !== null && mobilePanel !== 'resources'}><RecommendationsPanel
                    expanded={mobilePanel === 'resources'}
                    catalog={recommendations}
                    sessionId={sessionId}
                    onCatalogChange={setRecommendations}
                    diagrams={messageDiagramList(savedDiagrams)}
                    onOpenDiagram={id => {
                        closePanel();
                        window.requestAnimationFrame(() => openMessageDiagram(id));
                    }}
                    onDiscuss={prompt => {
                        closePanel();
                        setInput(previous => previous.trim() ? `${previous}\n\n${prompt}` : prompt);
                        window.requestAnimationFrame(() => {
                            document.getElementById('guided-composer')?.focus();
                            document.getElementById('guided-composer')?.scrollIntoView({ block: 'nearest' });
                        });
                    }}
                /></div>

                {/* Scores Display */}
                <ProfileScoresPanel questionnaireType={questionnaireType} groups={scoreGroups}
                    hidden={mobilePanel !== null && mobilePanel !== 'scores'} />
            </>}>
            {openPanel => <>
                {isIdea && !activeExploration && navigation.explorations.length > 0 && <div className="flex flex-wrap gap-2 border-b border-line px-3 py-2">
                    {navigation.explorations.map(branch => <Button key={branch.id} type="button" variant="secondary" disabled={isLoading} aria-label={`${navCopy.resume}: ${branch.title}`} onClick={() => openExploration(branch.id)}><GitBranch className="mr-2 h-4 w-4" aria-hidden="true" />{branch.title}</Button>)}
                </div>}
                {activeExploration && <section aria-label={navCopy.branch} className="flex flex-wrap items-center justify-between gap-2 border-b border-brand-line bg-brand-soft px-3 py-2">
                    <div className="min-w-0 text-sm text-ink">
                        <p className="flex items-center gap-2 font-semibold"><GitBranch className="h-4 w-4 shrink-0" aria-hidden="true" />{navCopy.branch}: {activeExploration.title}</p>
                        <p className="text-xs">{navCopy.from}: {getPhaseLabel(activeExploration.origin_phase)}</p>
                    </div>
                    <Button type="button" variant="secondary" disabled={isLoading} onClick={returnToPath}>{navCopy.back}</Button>
                </section>}
                {showExplorationForm && <section aria-label={navCopy.open} className="space-y-2 border-b border-line bg-surface-sunken p-3">
                    <label htmlFor="guided-exploration-title" className="block text-sm font-semibold text-ink-body">{navCopy.title}</label>
                    <Input id="guided-exploration-title" value={explorationTitle} maxLength={200} autoFocus onChange={event => setExplorationTitle(event.target.value)} />
                    <div className="flex flex-wrap gap-2">
                        <Button type="button" disabled={!explorationTitle.trim() || isLoading} onClick={() => openExploration()}>{navCopy.start}</Button>
                        <Button type="button" variant="secondary" onClick={() => setShowExplorationForm(false)}>{navCopy.cancel}</Button>
                    </div>
                </section>}

                {/* Messages */}
                <ChatTranscript
                    ref={messagesRef}
                    announcement={liveAnnouncement}
                    onScroll={(event) => { stickToBottom.current = isNearBottom(event.currentTarget); }}
                    aria-labelledby="guided-chat-title"
                    className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto p-2 sm:p-4 space-y-4 lg:space-y-6"
                >
                    {isIdea && !activeExploration && (
                        <div className="space-y-3">
                            {messages.length <= 1 && (
                                <fieldset className="rounded-card border border-line bg-surface-sunken px-3 py-2">
                                    <legend className="px-1 text-xs font-semibold text-ink-muted">
                                        {t('idea.variant.question')}
                                    </legend>
                                    <div className="flex flex-wrap gap-2 pt-1">
                                        {(['student-path', 'student-open', 'research', 'concept'] as const).map((variant) => (
                                            <button
                                                key={variant}
                                                type="button"
                                                onClick={() => setIdeaVariant(variant)}
                                                aria-pressed={ideaVariant === variant}
                                                className={cn(
                                                    'min-h-control rounded-control border px-3 text-xs transition',
                                                    ideaVariant === variant
                                                        ? 'border-brand bg-brand-soft text-link'
                                                        : 'border-line bg-surface text-ink-muted hover:border-line-strong',
                                                )}
                                            >
                                                {t(`idea.variant.${variant === 'student-path' ? 'studyPath' : variant === 'student-open' ? 'open' : variant}`)}
                                            </button>
                                        ))}
                                    </div>
                                </fieldset>
                            )}
                        </div>
                    )}
                    {isIdea && !activeExploration && ideaFocus && (
                        <IdeaBranchIntro
                            sessionId={sessionId}
                            version={ideaMapVersion}
                            locale={activeLocale}
                            focus={ideaFocus}
                            empty={visibleMessages.length === 0}
                        />
                    )}
                    {(isIdea || hasStepNavigation) && !preview && !frozenSnapshot && !activeExploration && <GuidedChatIntro locale={activeLocale} questionnaireType={questionnaireType} stepNavigation={!isIdea} />}
                    {isIdea && !activeExploration && hiddenMessages > 0 && (
                        <p className="mx-auto text-xs text-ink-muted">
                            {t('idea.branches.onlyThis')}
                        </p>
                    )}
                    {visibleMessages.map(({ message: msg, index: idx }) => (
                        <ChatRow key={idx} role={msg.role === 'user' ? 'user' : msg.role === 'system' ? 'system' : 'assistant'} data-message-phase={msg.phaseId} className="animate-fade-in-up">
                            {msg.role === 'system' ? (
                                <span className="max-w-full break-words text-xs text-ink-muted">{msg.content}</span>
                            ) : (
                                <>
                                    <ChatBubble role={msg.role === 'user' ? 'user' : 'assistant'}>
                                        {msg.role === 'assistant' ? (
                                            <div className="min-w-0 max-w-full space-y-2">
                                                {msg.reasoning && effortForPhase(msg.phaseId || currentPhase) !== 'off' && (
                                                    <div className="rounded-control bg-surface-sunken border border-line px-3 py-2">
                                                        <button
                                                            type="button"
                                                            onClick={() => toggleReasoning(idx)}
                                                            className="flex w-full min-w-0 items-center gap-1.5 text-xs text-ink-muted transition-colors hover:text-ink-body"
                                                        >
                                                            {!msg.content.trim() && <TypingDots />}
                                                            <ChevronRight className={cn("w-3 h-3 transition-transform", !hiddenReasoning.has(idx) && "rotate-90")} />
                                                            {t('guided.reasoning')}
                                                            <span className="ml-auto truncate text-ink-muted">
                                                                {hiddenReasoning.has(idx) ? t('guided.reasoningShow') : t('guided.reasoningHide')}
                                                            </span>
                                                        </button>
                                                        {!hiddenReasoning.has(idx) && (
                                                            <div className="mt-1 text-xs leading-snug text-ink-muted italic whitespace-pre-wrap max-h-40 overflow-y-auto">
                                                                {msg.reasoning}
                                                            </div>
                                                        )}
                                                    </div>
                                                )}
                                                {msg.content.trim() ? (
                                                    <div className="min-w-0 max-w-full"
                                                        data-voice-source={`guided-${sessionId}-${idx}`} data-voice-language={activeLocale} data-voice-counselor={counselorId ?? undefined}>
                                                        <ChatMarkdown
                                                            content={msg.content}
                                                            locale={activeLocale}
                                                            errorMessage={t('guided.stepConnError')}
                                                        />
                                                    </div>
                                                ) : !msg.reasoning ? (
                                                    <ChatPendingIndicator label={t('guided.thinking')} />
                                                ) : null}
                                            </div>
                                        ) : msg.content}
                                    </ChatBubble>

                                    {msg.role === 'assistant' && msg.content.trim() && (
                                        <ChatMessageActions label={chatLayoutLabel(activeLocale, 'messageActions')}>
                                            <MessageDiagramButton
                                                text={diagramContentForSpeech(msg.content) || msg.content}
                                                locale={activeLocale}
                                                label={t('guided.diagram')}
                                                failedLabel={t('guided.diagramFailed')}
                                                placeholder={t('guided.diagramPrompt')}
                                                submitLabel={t('guided.diagramSend')}
                                                sessionId={sessionId}
                                                sourceText={msg.content}
                                                savedDiagrams={diagramsByMessage}
                                                onSaved={diagram => setSavedDiagrams(previous => [...previous, diagram])}
                                                disabled={isLoading}
                                                renderTrigger={(toggleDiagram, diagramOpen) => <>
                                                    <Tooltip content={t('guided.diagram')}><Button type="button" variant="ghost" className={stepButtonClass} aria-label={t('guided.diagram')} disabled={isLoading} aria-expanded={diagramOpen} onClick={toggleDiagram}>
                                                        <GitBranch className="h-4 w-4" aria-hidden="true" />
                                                    </Button></Tooltip>
                                                    {diagramContentForSpeech(msg.content) && <ListenButton id={`guided-${sessionId}-${idx}`} text={diagramContentForSpeech(msg.content)} language={activeLocale} counselorId={counselorId} className={stepButtonClass} />}
                                                    {(!!msg.strategyIds?.length || !!msg.responseId) && <>
                                                        <Tooltip content={t('guided.feedback.helpful')}><Button type="button" variant="ghost" className={`${stepButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('guided.feedback.helpful')} aria-pressed={msg.feedback === true} onClick={() => void submitStrategyFeedback(idx, true)}>
                                                            <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                                                        </Button></Tooltip>
                                                        <Tooltip content={t('guided.feedback.notHelpful')}><Button type="button" variant="ghost" className={`${stepButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('guided.feedback.notHelpful')} aria-pressed={msg.feedback === false} onClick={() => void submitStrategyFeedback(idx, false)}>
                                                            <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                                                        </Button></Tooltip>
                                                    </>}
                                                </>}
                                            />
                                        </ChatMessageActions>
                                    )}
                                </>
                            )}
                        </ChatRow>
                    ))}



                    {/* Un solo segnale d'attesa: la bolla dell'assistente dice gia'
                        "sto pensando", quindi il pendente in coda serve solo quando
                        quella bolla non c'e' ancora. */}
                    {isLoading && !continuation.pending && !awaitingAssistantBubble && <ChatPending label={t('guided.processing')} />}
                </ChatTranscript>

                <ChatContinuation locale={activeLocale} {...continuation} />
                {/* Input Area */}
                {!activeExploration && !voiceMode && (
                    <RevisitRequestsBar items={revisitItems} locale={activeLocale} disabled={isLoading}
                        onRevisit={(item) => {
                            revisitSlugRef.current = item.slug;
                            void handleSend({ preventDefault: () => undefined }, item.name || '');
                        }} />
                )}
                {questionnaireType === 'FUTURO' && !activeExploration && !voiceMode && currentPhase === 'futuro-riconosco' && futuroCards.length > 0 && (
                    <FuturoCards
                        key={futuroCards.map(card => `${card.text}:${card.note}`).join('|')}
                        cards={futuroCards}
                        disabled={isLoading}
                        onSend={(text) => void handleSend({ preventDefault: () => undefined }, text)}
                    />
                )}
                {questionnaireType === 'FUTURO' && !activeExploration && !voiceMode && currentPhase === 'futuro-scenari' && futuroScenarios.length > 0 && (
                    <FuturoScenarios
                        key={futuroScenarios.map(scenario => `${scenario.title}:${scenario.story}`).join('|')}
                        scenarios={futuroScenarios}
                        disabled={isLoading}
                        onSend={(text) => void handleSend({ preventDefault: () => undefined }, text)}
                    />
                )}
                {currentPhase === FIXED_CONCLUSION_ID && !activeExploration && !voiceMode && isEventInstrument(questionnaireType) && (
                    <EventMilestoneCard sessionId={sessionId} draft={eventBookletDraft} />
                )}
                {(currentPhase === FIXED_CONCLUSION_ID || essentialSummary || goalFinal) && !activeExploration && !voiceMode && isGoalInstrument(questionnaireType) && (
                    <GoalDraftCard questionnaireType={questionnaireType} sessionId={sessionId} draft={goalDraftValue} onChange={setGoalDraftValue} />
                )}
                {currentPhase === FIXED_CONCLUSION_ID && !activeExploration && !voiceMode ? (
                    <div className="flex items-center justify-center gap-2 border-t border-line bg-surface-sunken p-3 sm:p-4">
                        {renderConversationOptions(openPanel)}
                        <Button size="lg" onClick={handleComplete} className="px-8">
                            {t('guided.backHome')}
                        </Button>
                    </div>
                ) : (
                    <form onSubmit={handleSend} className="border-t border-line bg-surface">
                        {stageChoices && !activeExploration && (
                            <div className="space-y-2 border-b border-line bg-surface-sunken p-3 sm:p-4" data-stage-choice>
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                    <p className="text-sm font-semibold text-ink-body">{t('guided.stageChoice.title')}</p>
                                    <span className="text-xs text-ink-muted">{t('guided.stageChoice.count', { done: stageDone.length, total: stageFreeIds.length })}</span>
                                </div>
                                {confirmSynthesis ? (
                                    <div className="space-y-2 rounded-control border border-line bg-surface p-3">
                                        <p className="text-sm text-ink-body">{t('guided.stageChoice.confirm', { count: stageMissing.length, stages: stageMissing.map(getPhaseLabel).join(', ') })}</p>
                                        <div className="flex flex-wrap gap-2">
                                            <Button type="button" onClick={goToSynthesis}>{t('guided.stageChoice.confirmYes')}</Button>
                                            <Button type="button" variant="ghost" onClick={() => setConfirmSynthesis(false)}>{t('guided.stageChoice.confirmNo')}</Button>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="space-y-2">
                                        <div className="flex flex-wrap gap-1.5">
                                            {stageChoices.map(id => (
                                                <button key={id} type="button" onClick={() => chooseStage(id)}
                                                    className="min-h-control rounded-control border border-line bg-surface px-3 text-xs font-semibold text-ink-muted transition-colors hover:border-brand-line hover:bg-brand-soft hover:text-link">
                                                    {getPhaseLabel(id)}
                                                </button>
                                            ))}
                                        </div>
                                        <div className="flex flex-wrap gap-2">
                                            {stageSynthesisTarget && (
                                                <Button type="button" variant="secondary" onClick={() => (stageMissing.length ? setConfirmSynthesis(true) : goToSynthesis())}>
                                                    {t('guided.stageChoice.synthesis')}
                                                </Button>
                                            )}
                                            <Button type="button" variant="ghost" onClick={() => setStageChoices(null)}>{t('guided.stageChoice.stay')}</Button>
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}
                        {!activeExploration && (essentialSummary || goalFinal) && <p className="px-3 pt-2 text-sm text-ink-muted">{chatPreferenceLabel(activeLocale, "followup")}</p>}
                        {isIdea && !activeExploration && sessionId && (
                            <IdeaBranchBar
                                sessionId={sessionId}
                                version={ideaMapVersion}
                                locale={activeLocale}
                                onFocusMoved={() => setIdeaMapVersion((value) => value + 1)}
                            />
                        )}
                        <div className="p-3 sm:p-4">
                        {!isLoading && <ChatSuggestions label={t('guided.questionsLabel')} items={steps.find(step => step.id === currentPhase)?.suggested_questions ?? []} composerId="guided-composer" onInsert={setInput} />}
                        {/* Risposte rapide dei percorsi a intervista. */}
                        {!isLoading && messages.length > 0 && quickReplies.length > 0 && (
                            <div className="mb-2 flex flex-wrap gap-1.5">
                                {quickReplies.map((reply) => (
                                    <button
                                        key={reply.label}
                                        type="button"
                                        onClick={() => {
                                            if (reply.action === 'advance') {
                                                void advancePhase();
                                                return;
                                            }
                                            void handleSend({ preventDefault() {} }, reply.label);
                                        }}
                                        className={cn(
                                            "min-h-control rounded-control border px-3 text-xs font-semibold transition-colors",
                                            reply.emphasis
                                                ? "border-brand-line bg-brand-soft text-link"
                                                : "border-line bg-surface text-ink-muted hover:border-brand-line hover:bg-brand-soft hover:text-link"
                                        )}
                                    >
                                        {reply.label}
                                    </button>
                                ))}
                            </div>
                        )}
                        {isDocenza && (
                            <DocenzaClassBar selected={docenzaGroupIds} onChange={setDocenzaGroupIds} notebookContext={isTeacherUser ? notebookContext : 'default'} />
                        )}
                        {isIdea && ideaReference && (
                            <div className="mb-2 flex min-w-0 items-center gap-2 rounded-control border border-brand-line bg-brand-soft px-2.5 py-2 text-xs text-ink">
                                <FileText className="h-4 w-4 shrink-0" aria-hidden="true" />
                                <span className="min-w-0 flex-1 truncate" title={ideaReference.filename}>
                                    {ideaReference.filename}
                                    {ideaReference.truncated ? ` · ${t('idea.reference.truncated')}` : ''}
                                </span>
                                <button
                                    type="button"
                                    onClick={() => void handleIdeaReferenceDelete()}
                                    disabled={isIdeaReferenceUploading || isLoading}
                                    aria-label={t('idea.reference.remove')}
                                    className="inline-flex h-control w-control shrink-0 items-center justify-center rounded-control text-link transition hover:bg-surface disabled:opacity-50"
                                >
                                    <X className="h-3.5 w-3.5" />
                                </button>
                            </div>
                        )}
                        <div className="relative flex items-end gap-2">
                            {isIdea && !voiceMode && (
                                <>
                                    <input
                                        ref={ideaReferenceInputRef}
                                        type="file"
                                        accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
                                        className="hidden"
                                        onChange={(event) => void handleIdeaReferenceSelect(event)}
                                    />
                                    <Tooltip
                                        content={t(ideaReference ? 'idea.reference.replace' : 'idea.reference.add')}
                                        side="top"
                                    >
                                        <button
                                            type="button"
                                            onClick={() => ideaReferenceInputRef.current?.click()}
                                            disabled={isLoading || isIdeaReferenceUploading || !sessionId}
                                            aria-label={t(ideaReference ? 'idea.reference.replace' : 'idea.reference.add')}
                                            className="inline-flex h-control w-control shrink-0 items-center justify-center rounded-control text-ink-muted hover:bg-surface-raised disabled:cursor-not-allowed disabled:opacity-50"
                                        >
                                            {isIdeaReferenceUploading
                                                ? <Spinner className="h-5 w-5" />
                                                : <Paperclip className="h-5 w-5" />}
                                        </button>
                                    </Tooltip>
                                </>
                            )}
                            {renderConversationOptions(openPanel)}
                            <ChatComposerInput
                                id="guided-composer"
                                hidden={voiceMode}
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                placeholder={chatLayoutLabel(activeLocale, 'write')}
                                aria-label={inputPlaceholder}
                            />
                            {/* Mentre la risposta arriva il primario ferma, non invia: la
                                richiesta ha già il suo AbortController, mancava il comando. */}
                            <AudioInput value={input} onChange={setInput} onBusyChange={setAudioBusy}
                                onSend={(text, onPartial) => handleSend({ preventDefault() {} }, text, true, onPartial)}
                                voiceMode={voiceMode} onExitVoice={() => setVoiceMode(false)} counselorId={counselorId}
                                voiceOptionsContainer={voiceOptionsContainer}
                                composerId="guided-composer" sessionKey={`${sessionId}:${voiceMode ? 'voice' : currentPhase}`} disabled={isLoading || currentPhase === FIXED_CONCLUSION_ID} />
                            {!voiceMode && <ChatSendButton loading={isLoading} onStop={stopGeneration} disabled={!input.trim() || audioBusy} sendLabel={t('chat.send')} stopLabel={t('chat.stop')} />}
                        </div>
                        {isAgreementPhase && <p className="mt-2 text-sm text-ink-muted">{t('guided.hint.savickasPatto')}</p>}
                        </div>
                    </form>
                )}
                {stepNavigation && <div className="border-t border-line lg:hidden">{stepNavigation}</div>}
            </>}
        </ChatWorkspace>
        {/* Le fonti restano sotto la conversazione e larghe quanto la pagina:
            una ricerca produce righe di testo lungo, in una colonna stretta
            sarebbero illeggibili. */}
        {isIdea && desktop && (
            <IdeaSourcesPanel
                sessionId={sessionId}
                version={ideaMapVersion}
                locale={activeLocale}
                focus={ideaMove?.focus ?? null}
            />
        )}
        </div>
    );

    if (!isIdea || desktop) return conversation;

    // Su telefono i quattro pezzi sono schede: una colonna unica costringerebbe
    // a percorrerla tutta a ogni turno.
    return (
        <IdeaTabs
            chat={conversation}
            map={(
                <IdeaPanel
                    show="map"
                    sessionId={sessionId}
                    version={ideaMapVersion}
                    locale={activeLocale}
                    variant={ideaVariant}
                    move={ideaMove}
                    budget={ideaBudget}
                    onBudgetChange={setIdeaBudget}
                    onFocusMoved={() => setIdeaMapVersion((value) => value + 1)}
                    drew={ideaDrew}
                    onAskForMap={askForIdeaMap}
                />
            )}
            branches={(
                <IdeaBranchTree
                    sessionId={sessionId}
                    version={ideaMapVersion}
                    locale={activeLocale}
                    onFocusMoved={() => setIdeaMapVersion((value) => value + 1)}
                />
            )}
            sources={(
                <IdeaSourcesPanel
                    sessionId={sessionId}
                    version={ideaMapVersion}
                    locale={activeLocale}
                    focus={ideaMove?.focus ?? null}
                />
            )}
        />
    );
}
