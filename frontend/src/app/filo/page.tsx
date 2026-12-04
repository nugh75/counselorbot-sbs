'use client';

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowRight, Check, GitBranch, Mic, NotebookPen, Route, Sparkles, ThumbsDown, ThumbsUp } from 'lucide-react';
import { AudioInput } from '@/components/ui/AudioInput';
import { AudioSendOption } from '@/components/ui/AudioSendOption';
import { AudioLanguageOption } from '@/components/ui/AudioLanguageOption';
import { ChatResponseSettings } from '@/components/ui/ChatResponseSettings';
import { useResponseFormat } from '@/lib/use-response-format';
import { ChatActionsPopover } from '@/components/ui/ChatActionsPopover';
import { ChatMenuSection, ChatMenuSetting } from '@/components/ui/ChatOptionsMenu';
import { GuideHelpLink } from '@/components/guide/GuideHelpLink';
import { chatLayoutLabel } from '@/lib/i18n-chat-layout';
import { Button, Spinner } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { Card } from '@/components/ui/Card';
import { PageHeader } from '@/components/ui/PageHeader';
import { ListenButton } from '@/components/voice-reader/VoiceReader';
import { ChatBubble, ChatPending } from '@/components/ui/ChatBubble';
import { ChatComposerInput, ChatMessageActions, ChatRow, ChatSendButton, ChatSuggestions, ChatTranscript, chatActionButtonClass } from '@/components/ui/ChatShell';
import { MessageDiagramButton, type SavedMessageDiagram } from '@/components/ui/MessageDiagramButton';
import { addMessageDiagrams } from '@/lib/diagram-request';
import { Tooltip } from '@/components/ui/Tooltip';
import { diagramContentForSpeech } from '@/lib/diagram-content';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { QuestionnaireLink } from '@/components/ui/QuestionnaireLink';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import ToolIllustration from '@/components/ui/ToolIllustration';
import { ChatContinuation, useChatContinuation } from '@/components/ui/ChatContinuation';
import { isNearBottom } from '@/lib/chat-scroll';
import { createStreamedMessage } from '@/lib/streamed-message';
import { useI18n } from '@/lib/i18n-context';
import {
    completeOrientation,
    fetchOrientationSession,
    fetchOrientationStatus,
    orientationMessageStreamPath,
    startOrientation,
    type OrientationMessage,
    type OrientationSession,
    type OrientationSessionRecommendation,
} from '@/lib/orientation-api';
import { QUESTIONNAIRES, type QuestionnaireType } from '@/lib/questionnaires';
import { ACTIVE_QUESTIONNAIRE_IDS, isStartableQuestionnaireId, skipOrientationThisVisit, orientationToolHref, resolveActiveStudentTools, safeOrientationNext } from '@/lib/tool-catalog';
import { replaceToolMentions, type ToolMention } from '@/lib/tool-mentions';
import { latestPausedByTool } from '@/lib/catalog-status';
import type { FrozenSessionSummary } from '@/lib/frozen-session';
import { useInstrumentCatalog } from '@/lib/use-instrument-catalog';
import { fetchAccountPreferences } from '@/lib/account-preferences';
import { NotebookContextSelector } from '@/components/qsa/NotebookContextSelector';
import { PracticeNotebookPicker } from '@/components/qsa/PracticeNotebookPicker';
import { apiFetch, getIdentity } from '@/lib/auth';
import { canUseTeacherAssistant } from '@/lib/roles';
import { useUserAccess } from '@/lib/use-user-access';
import { isToolAllowed } from '@/lib/user-access';
import { notebookContextPayload, readStoredNotebookContext, readStoredPracticeNotebookId, storeNotebookContext, storePracticeNotebookId, type NotebookContextChoice } from '@/lib/notebook-context';
import { useClientValue } from '@/lib/use-client-value';
import { useResumeOverview, type ResumeOverviewItem } from '@/lib/resume-overview';
import { isResumeDeadline, orientationTitleKey, resumeCardRows, resumeDueLabel, resumeIllustration, startTools } from '@/lib/orientation-name';
import { resumeHref, useResumeEntries } from '@/lib/use-resume-entries';
import { resumeLabel } from '@/lib/resume-label';
import { SkeletonEntryList } from '@/components/ui/Skeleton';

function safeNextHref(): string | null {
    if (typeof window === 'undefined') return null;
    return safeOrientationNext(new URLSearchParams(window.location.search).get('next'));
}

function toolName(id: string, t: (key: string) => string): string {
    if (id === 'pqbl') return t('pqbl.card.title');
    const name = QUESTIONNAIRES[id as QuestionnaireType]?.name ?? id;
    const localized = t(`q.${id}.name`);
    return localized === `q.${id}.name` ? name : localized;
}

// «Da riprendere»: same entries as the Personal area (EntrySection + EntryLink).
function ResumeSection({ items, localResume, loading, error }: {
    items: ResumeOverviewItem[];
    localResume: ReturnType<typeof useResumeEntries>['localResume'];
    loading: boolean;
    error: boolean;
}) {
    const { t, lang, tf } = useI18n();
    if (loading) return <SkeletonEntryList rows={2} className="py-2" />;
    if (error) return <Callout variant="danger" icon={null}>{t('orientation.resume.error')}</Callout>;
    const rows = resumeCardRows(items, localResume, localResume ? resumeLabel(localResume.instrument, null, tf) : null);
    if (rows.length === 0) return null;
    return (
        <EntrySection id="resume-cards-title" title={t('orientation.resume.title')} subtitle={t('orientation.resume.subtitle')}>
            {rows.map((item) => {
                const due = resumeDueLabel(item.due, lang);
                const status = t(`orientation.resume.status.${item.status}`);
                return (
                    <EntryLink
                        key={item.id}
                        idPrefix="filo-resume"
                        id={item.id}
                        href={item.href}
                        // Le pagine `/?…` leggono lo stato al mount: serve un caricamento vero.
                        reload={item.href.startsWith('/?')}
                        illustration={<ToolIllustration id={resumeIllustration(item)} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                        name={item.kind === 'chat' ? resumeLabel(item.title, null, tf) : item.title}
                        description={`${t(`orientation.resume.kind.${item.kind}`)}${item.detail ? ` · ${item.detail}` : ''}`}
                        status={isResumeDeadline(item)
                            ? <span className="font-semibold text-move">{status} · {t('orientation.resume.due', { date: due ?? '' })}</span>
                            : due ? `${status} · ${due}` : status}
                    />
                );
            })}
        </EntrySection>
    );
}

// «Da dove partire»: enabled tools from the catalog, no model call.
function StartTools({ started, tried, recommendations, onPick }: {
    started: boolean;
    tried: string[];
    recommendations: OrientationSessionRecommendation[];
    onPick: (href: string) => void;
}) {
    const { t, tf, lang } = useI18n();
    const { access } = useUserAccess();
    const { rows: catalog, loading } = useInstrumentCatalog();
    const [compiled, setCompiled] = useState<string[] | null>(null);
    useEffect(() => {
        let active = true;
        void apiFetch('/api/user/questionnaire-results')
            .then(async (res) => (res.ok ? res.json() : []))
            .catch(() => [])
            .then((rows: unknown) => {
                if (active) setCompiled(Array.isArray(rows) ? rows.map((row: { questionnaire_type?: string }) => String(row.questionnaire_type ?? '')) : []);
            });
        return () => { active = false; };
    }, []);
    const tools = useMemo(() => resolveActiveStudentTools(catalog, lang, access), [catalog, lang, access]);
    if (loading || compiled === null) return null;
    const ids = startTools(tools.map((tool) => tool.id), [...compiled, ...tried]);
    if (ids.length === 0) return null;
    const byId = new Map(tools.map((tool) => [tool.id as string, tool]));
    return (
        <section aria-labelledby="filo-start-title">
            <div className="border-b-2 border-line-section pb-2">
                <h2 id="filo-start-title" className="text-xl font-semibold text-ink">{t('orientation.start.title')}</h2>
                <p className="mt-1 text-xs text-ink-muted">{t(started ? 'orientation.start.subtitle.resume' : 'orientation.start.subtitle.first')}</p>
            </div>
            <div className="mt-4 grid gap-x-6 sm:grid-cols-2 lg:grid-cols-4">
                {ids.map((id, index) => {
                    const tool = byId.get(id);
                    const reason = recommendations.find((item) => item.id === id)?.reason
                        || t(index === 0 ? 'orientation.start.why.first' : started ? 'orientation.start.why.new' : 'orientation.start.why.next');
                    return (
                        <Card as="article" variant="flat" key={id} className={`flex flex-col ${index === 0 ? 'border-brand-line' : ''}`}>
                            <div className="flex items-start justify-between gap-2">
                                <ToolIllustration id={id} className="h-20 w-20 shrink-0" />
                                {index === 0 && <span className="rounded-control bg-brand-soft px-2 py-1 text-xs font-semibold text-link">{t('orientation.start.recommended')}</span>}
                            </div>
                            <h3 className="mt-3 text-lg font-semibold text-ink">{tf(`q.${id}.name`, tool?.name ?? id)}</h3>
                            <p className="mt-1 text-sm leading-relaxed text-ink-muted">{tf(`q.${id}.description`, tool?.description ?? '')}</p>
                            <p className="mt-3 grow text-sm leading-relaxed text-ink-body">{reason}</p>
                            {/* `/?start=<id>` salta la card di scelta: il link al questionario resta qui. */}
                            <QuestionnaireLink instrument={id} className="mt-4" />
                            <Button type="button" variant={index === 0 ? 'primary' : 'secondary'} onClick={() => onPick(orientationToolHref(id))} className="mt-4 justify-between">
                                {t('orientation.pick.start')}<ArrowRight className="h-4 w-4" aria-hidden="true" />
                            </Button>
                        </Card>
                    );
                })}
            </div>
        </section>
    );
}

// Tools proposed by the reply, inside its bubble: compact links on the brand
// tint, no second box. A paused chat of the same tool resumes instead.
function ToolPicks({ items, paused, onPick }: {
    items: OrientationSessionRecommendation[];
    paused: Map<string, FrozenSessionSummary>;
    onPick: (href: string) => void;
}) {
    const { t } = useI18n();
    return (
        <ul className="mt-3 space-y-2" aria-label={t('orientation.picks.label')}>
            {items.map((item) => {
                const row = paused.get(item.id);
                return (
                    <li key={item.id}>
                        <button
                            type="button"
                            onClick={() => onPick(row ? resumeHref(row) : orientationToolHref(item.id))}
                            className="group flex min-h-control w-full items-center gap-3 rounded-control bg-brand-soft px-3 py-2 text-left"
                        >
                            <ToolIllustration id={item.id} className="h-10 w-10 shrink-0" />
                            <span className="min-w-0 flex-1">
                                <span className="block font-semibold text-ink group-hover:text-link">{toolName(item.id, t)}</span>
                                {item.reason && <span className="block truncate text-xs text-ink-muted" title={item.reason}>{item.reason}</span>}
                            </span>
                            <span className="inline-flex shrink-0 items-center gap-1 text-sm font-semibold text-link">
                                {t(row ? 'orientation.pick.resume' : 'orientation.pick.start')}<ArrowRight className="h-4 w-4" aria-hidden="true" />
                            </span>
                        </button>
                    </li>
                );
            })}
        </ul>
    );
}

export default function FiloPage() {
    const { streamChat, ...continuation } = useChatContinuation();
    const { t, lang } = useI18n();
    const router = useRouter();
    const { access, loading: accessLoading } = useUserAccess();
    const canWrite = !accessLoading && isToolAllowed(access, 'bussola');
    const resume = useResumeOverview(!accessLoading);
    const { localResume, frozen } = useResumeEntries();
    const pausedByTool = useMemo(() => latestPausedByTool(frozen.filter(row => !row.practice_notebook_id)), [frozen]);
    const { rows: catalog } = useInstrumentCatalog();
    // Strumenti citati nel testo: nome visibile, e link (come le schede nella
    // bolla) solo se lo strumento è abilitato per chi scrive.
    const toolMentions = useMemo(() => {
        const mentions = new Map<string, ToolMention>();
        for (const id of [...ACTIVE_QUESTIONNAIRE_IDS, 'pqbl']) {
            const enabled = id === 'pqbl' ? isToolAllowed(access, id) : isStartableQuestionnaireId(id, catalog, access);
            const row = pausedByTool.get(id);
            const mention = { label: toolName(id, t), href: !enabled ? undefined : row ? resumeHref(row) : orientationToolHref(id) };
            mentions.set(id, mention);
            mentions.set(mention.label, mention);
        }
        return mentions;
    }, [access, catalog, pausedByTool, t]);
    const [session, setSession] = useState<OrientationSession | null>(null);
    // Turno in corso: il trascritto mostra subito il messaggio dell'utente e la
    // risposta che arriva; a fine stream si torna alla sessione del server.
    const [liveMessages, setLiveMessages] = useState<OrientationMessage[] | null>(null);
    const [feedback, setFeedback] = useState<Record<string, boolean>>({});
    // Senza una sessione guidata il server non salva i diagrammi: restano qui finché la pagina è aperta.
    const [savedDiagrams, setSavedDiagrams] = useState<Record<string, SavedMessageDiagram[]>>({});
    const [responseFormat, setResponseFormat] = useResponseFormat(`compass:${session?.session_id ?? 'new'}`);
    const [latestSessionId, setLatestSessionId] = useState<string | null>(null);
    const [orientationRequired, setOrientationRequired] = useState(false);
    const [loading, setLoading] = useState(true);
    const [sending, setSending] = useState(false);
    const [audioBusy, setAudioBusy] = useState(false);
    const [voiceMode, setVoiceMode] = useState(false);
    const [voiceOptionsContainer, setVoiceOptionsContainer] = useState<HTMLDivElement | null>(null);
    const [completing, setCompleting] = useState(false);
    const [input, setInput] = useState('');
    const [error, setError] = useState('');
    const nextHref = useClientValue(safeNextHref, null);
    const [atFork, setAtFork] = useState(false);
    const scrollRef = useRef<HTMLDivElement>(null);
    // Come nelle altre chat: lo streaming segue il fondo solo se il lettore è
    // già lì; appena risale a rileggere nessun token lo riporta giù.
    const stickToBottom = useRef(true);
    const requestRef = useRef<AbortController | null>(null);
    const updateLiveMessages = useCallback((update: (previous: OrientationMessage[]) => OrientationMessage[]) => {
        setLiveMessages(previous => update(previous ?? []));
    }, []);
    const leavingRef = useRef(false);
    // Docente che si allena: nella Bussola esiste solo la prova (la scelta è
    // condivisa con le chat guidate); il server riverifica ruolo e proprietà.
    const [isTeacherUser, setIsTeacherUser] = useState(false);
    const [notebookChoice, setNotebookChoice] = useState<NotebookContextChoice>(() => readStoredNotebookContext() === 'practice' ? 'practice' : 'default');
    const [practiceNotebookId, setPracticeNotebookId] = useState<number | null>(readStoredPracticeNotebookId);
    useEffect(() => {
        let active = true;
        getIdentity().then((id) => { if (active) setIsTeacherUser(Boolean(id?.authenticated && canUseTeacherAssistant(id))); }).catch(() => {});
        return () => { active = false; };
    }, []);
    const changeNotebookChoice = (value: NotebookContextChoice) => {
        // Non cancella una scelta Studente/Docente/Nessuno fatta nelle chat guidate.
        if (value === 'practice' || readStoredNotebookContext() === 'practice') storeNotebookContext(value);
        setNotebookChoice(value);
    };
    const changePracticeNotebookId = useCallback((id: number | null) => {
        setPracticeNotebookId(id);
        storePracticeNotebookId(id);
    }, []);
    const notebookPayload = notebookContextPayload(isTeacherUser, notebookChoice, practiceNotebookId);
    const started = Boolean(resume.data?.started) || Boolean(localResume);
    const titleKey = orientationTitleKey(started, isTeacherUser);
    const displayMessages = useMemo(() => liveMessages ?? session?.messages ?? [], [liveMessages, session?.messages]);

    useEffect(() => () => requestRef.current?.abort(), []);

    const openSession = useCallback(async (sessionId: string) => {
        setLoading(true);
        setError('');
        try {
            const row = await fetchOrientationSession(sessionId);
            setLiveMessages(null);
            if (canWrite && row.status === 'in_progress' && !row.counselor_id) {
                const prefs = await fetchAccountPreferences();
                if (!prefs.counselor_ready || !prefs.counselor_id) {
                    router.push('/counselor?next=%2Ffilo');
                    return;
                }
                setSession(await startOrientation(lang, false, prefs.counselor_id));
            } else {
                setSession(row);
            }
        } catch {
            setError(t('orientation.error'));
        } finally {
            setLoading(false);
        }
    }, [canWrite, lang, router, t]);

    const createSession = useCallback(async (newSession: boolean, counselorId: number, notebook: Parameters<typeof startOrientation>[3] = {}) => {
        setLoading(true);
        setError('');
        try {
            const row = await startOrientation(lang, newSession, counselorId, notebook);
            setLiveMessages(null);
            setSession(row);
        } catch {
            setError(t('orientation.error'));
        } finally {
            setLoading(false);
        }
    }, [lang, t]);

    const startConversation = async () => {
        if (loading || !canWrite) return;
        setLoading(true);
        try {
            const prefs = await fetchAccountPreferences();
            if (!prefs.counselor_ready || !prefs.notebook_ready || !prefs.counselor_id) {
                router.push('/inizia?next=%2Ffilo');
                return;
            }
            setAtFork(false);
            await createSession(true, prefs.counselor_id, notebookPayload);
        } catch { setError(t('orientation.error')); }
        finally { setLoading(false); }
    };

    useEffect(() => {
        let active = true;
        void (async () => {
            try {
                const status = await fetchOrientationStatus();
                if (!active) return;
                setLatestSessionId(status.latest_session_id ?? null);
                setOrientationRequired(status.required);
                if (status.required && canWrite) {
                    if (status.in_progress_session_id) await openSession(status.in_progress_session_id);
                    else {
                        setAtFork(true);
                        setLoading(false);
                    }
                } else {
                    setAtFork(canWrite && !status.latest_session_id);
                    setLoading(false);
                }
            } catch {
                if (active) {
                    setError(t('orientation.error'));
                    setLoading(false);
                }
            }
        })();
        return () => { active = false; };
    }, [canWrite, openSession, t]);

    useEffect(() => {
        const el = scrollRef.current;
        if (!el || !stickToBottom.current) return;
        el.scrollTop = el.scrollHeight;
    }, [displayMessages]);

    const submitMessage = async (event: Pick<FormEvent, 'preventDefault'>, audioMessage?: string, onPartial?: (reply: string) => void): Promise<string | undefined> => {
        event.preventDefault();
        const message = (audioMessage ?? input).trim();
        if (!canWrite || !session || !message || sending || (audioBusy && audioMessage === undefined) || session.status === 'completed') return;
        setInput('');
        setSending(true);
        setError('');
        const controller = new AbortController();
        requestRef.current = controller;
        updateLiveMessages(() => [...displayMessages, { role: 'user', content: message }, { role: 'assistant', content: '' }]);
        const reply = createStreamedMessage<OrientationMessage>(updateLiveMessages, controller.signal);
        try {
            const result = await streamChat(
                { message, language: lang, response_format: responseFormat, ...notebookPayload },
                (full) => { reply.stream({ role: 'assistant', content: full }); onPartial?.(full); },
                controller.signal,
                undefined,
                orientationMessageStreamPath(session.session_id),
            );
            reply.finish();
            try {
                // Il server è l'autorità sulla sessione: riporta response_id e schede.
                setSession(await fetchOrientationSession(session.session_id));
            } catch {
                // Il testo già arrivato resta visibile anche se il riepilogo non si ricarica.
            }
            setLiveMessages(null);
            return result.response;
        } catch {
            if (!controller.signal.aborted) {
                setInput(message);
                setError(t('orientation.error'));
                setLiveMessages(null);
            } else {
                // Fermata prima del primo token: niente bolla vuota. Il testo
                // già arrivato resta a schermo (il server non salva un turno fermato).
                reply.finish();
                updateLiveMessages(previous => previous.at(-1)?.content ? previous : previous.slice(0, -1));
            }
        } finally {
            reply.finish();
            if (requestRef.current === controller) requestRef.current = null;
            setSending(false);
        }
    };

    const stopGeneration = () => {
        requestRef.current?.abort();
    };

    const submitFeedback = async (responseId: string, helpful: boolean) => {
        if (feedback[responseId] !== undefined) return;
        setFeedback(previous => ({ ...previous, [responseId]: helpful }));
        try {
            await fetch('/api/strategy-feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    response_id: responseId,
                    strategy_ids: [],
                    questionnaire_type: 'ORIENTATION',
                    phase: session?.language || lang,
                    language: lang,
                    helpful,
                }),
            });
        } catch (e) {
            console.error('Feedback non inviato', e);
        }
    };

    // Concludere la Bussola porta subito agli strumenti: niente pannello
    // intermedio con un altro tasto da premere. Se il cancello aveva indicato
    // una destinazione (`?next=`), quella ha la precedenza.
    const finish = async () => {
        if (!session) return;
        setCompleting(true);
        setError('');
        try {
            await completeOrientation(session.session_id);
            skipOrientationThisVisit();
            router.push(nextHref || '/profilo');
        } catch {
            setError(t('orientation.error'));
            setCompleting(false);
        }
    };

    // Aprire uno strumento chiude la Bussola: il gate rimanda qui chi non l'ha
    // conclusa, quindi la sessione va completata prima di uscire.
    const sessionId = session?.session_id;
    const sessionInProgress = session?.status === 'in_progress';
    const leaveFor = useCallback(async (href: string) => {
        if (leavingRef.current) return;
        leavingRef.current = true;
        try {
            if (sessionInProgress && sessionId) await completeOrientation(sessionId);
            skipOrientationThisVisit();
            // Le pagine `/?…` leggono lo stato al mount: serve un caricamento vero.
            if (href.startsWith('/?')) window.location.assign(href);
            else router.push(href);
        } catch {
            setError(t('orientation.error'));
            leavingRef.current = false;
        }
    }, [router, sessionId, sessionInProgress, t]);

    // L'avviso di errore stava in fondo alla pagina, sotto le raccomandazioni e
    // il taccuino: chi vedeva fallire un invio doveva scorrere per sapere perché.
    // Con la conversazione aperta va sotto il trascritto, accanto alla casella.
    const errorNote = error
        ? <Callout variant="danger" icon={null}>{error}</Callout>
        : null;

    // Le proposte della sessione stanno nella bolla dell'ultima risposta.
    const picks = (session?.recommendations ?? []).filter(item => isToolAllowed(access, item.id));
    const lastAssistantIndex = displayMessages.findLastIndex(message => message.role === 'assistant');

    // Due soli stati per lo screen reader: l'attesa e la risposta arrivata.
    const lastMessage = displayMessages[displayMessages.length - 1];
    const liveAnnouncement = sending
        ? t('orientation.processing')
        : lastMessage?.role === 'assistant' && lastMessage.content.trim() ? replaceToolMentions(lastMessage.content, toolMentions) : '';

    // Chi sa gia' che cosa vuole aprire non deve passare da qui. Il salto vale
    // per la visita: il cancello tace, e il primo strumento davvero avviato
    // rende `required` falso da se'.
    const skipToTools = () => {
        skipOrientationThisVisit();
        router.push('/profilo');
    };

    // L'altra strada del bivio: il catalogo degli strumenti, la stessa schermata
    // che accoglie chi torna. Il cancello tace per la visita, come nel salto.
    const goToTools = () => {
        skipOrientationThisVisit();
        router.push('/profilo');
    };

    return (
        <div className="page-wide space-y-8">
            <header className="max-w-3xl">
                <PageHeader
                    title={t(titleKey)}
                    subtitle={t(started ? 'orientation.greeting.resume' : 'orientation.greeting.first')}
                    icon={<Route className="h-12 w-12 shrink-0 text-link" aria-hidden="true" />}
                />
            </header>

            {loading ? (
                <SkeletonEntryList rows={3} className="py-6" />
            ) : atFork ? (
                <Card as="section" variant="flat" className="border-brand-line">
                    <div className="max-w-2xl">
                        <h2 className="text-xl font-semibold text-ink">{t('orientation.fork.title')}</h2>
                        <p className="mt-2 text-sm leading-relaxed text-ink-muted">{t('orientation.fork.body')}</p>
                    </div>
                    <div className="mt-6 flex flex-wrap gap-4">
                        <Button type="button" variant="accent" onClick={startConversation}>{t('orientation.landing.open')}</Button>
                        <Button type="button" variant="secondary" onClick={goToTools}>{t('orientation.landing.skip')}</Button>

                    </div>
                </Card>
            ) : !session ? (
                <Card as="section" variant="flat" className="flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex items-center gap-4"><Route className="h-6 w-6 text-link" /><p className="text-sm leading-relaxed text-ink-muted">{t('orientation.subtitle')}</p></div>
                    <div className="flex flex-wrap gap-2">
                        {latestSessionId && <Button type="button" variant="secondary" onClick={() => void openSession(latestSessionId)}>{t('orientation.landing.latest')}</Button>}
                        {canWrite && <Button type="button" variant="accent" onClick={() => void startConversation()}>{t('orientation.landing.new')}</Button>}
                        {orientationRequired && <Button type="button" variant="ghost" onClick={skipToTools}>{t('orientation.landing.skip')}</Button>}
                    </div>
                </Card>
            ) : (
                <>
                    <Card as="section" className="overflow-hidden p-0">
                        <header className="flex shrink-0 items-center gap-3 border-b border-line px-3 py-2">
                            <h2 id="filo-chat-title" className="min-w-0 truncate font-semibold text-ink">{t(titleKey)}</h2>
                        </header>
                        <ChatTranscript
                            ref={scrollRef}
                            announcement={liveAnnouncement}
                            onScroll={(event) => { stickToBottom.current = isNearBottom(event.currentTarget); }}
                            aria-labelledby="filo-chat-title"
                            className="max-h-chat space-y-4 overflow-y-auto px-4 py-6 sm:px-6"
                        >
                            {displayMessages.map((message, index) => message.role === 'assistant' && !message.content && sending && index === displayMessages.length - 1 ? (
                                <ChatPending key={`pending-${index}`} label={t('orientation.processing')} />
                            ) : (
                                <ChatRow key={`${message.role}-${index}`} role={message.role === 'user' ? 'user' : 'assistant'}>
                                    <ChatBubble role={message.role === 'user' ? 'user' : 'assistant'}>
                                        <div data-voice-source={message.role === 'assistant' ? `bussola-${session.session_id}-${index}` : undefined}
                                            data-voice-language={session.language || lang} data-voice-counselor={session.counselor_id ?? undefined} className="min-w-0 max-w-full">{message.role === "assistant" ? <ChatMarkdown content={message.content} locale={session.language || lang} errorMessage={t('guided.stepConnError')} toolMentions={toolMentions} onToolOpen={leaveFor} /> : <span className="whitespace-pre-line">{message.content}</span>}</div>
                                        {index === lastAssistantIndex && !sending && picks.length > 0 && <ToolPicks items={picks} paused={pausedByTool} onPick={href => void leaveFor(href)} />}
                                    </ChatBubble>
                                    {message.role === 'assistant' && !(sending && index === displayMessages.length - 1) && (
                                        <ChatMessageActions label={chatLayoutLabel(session.language || lang, 'messageActions')}>
                                            <MessageDiagramButton
                                                text={replaceToolMentions(diagramContentForSpeech(message.content) || message.content, toolMentions)}
                                                locale={session.language || lang}
                                                label={t('guided.diagram')}
                                                failedLabel={t('guided.diagramFailed')}
                                                placeholder={t('guided.diagramPrompt')}
                                                submitLabel={t('guided.diagramSend')}
                                                sessionId=""
                                                sourceText={message.content}
                                                savedDiagrams={savedDiagrams}
                                                onSaved={diagram => setSavedDiagrams(previous => addMessageDiagrams(previous, [diagram]))}
                                                disabled={sending}
                                                renderTrigger={(toggleDiagram, diagramOpen) => <>
                                                    <Tooltip content={t('guided.diagram')}><Button type="button" variant="ghost" className={chatActionButtonClass} aria-label={t('guided.diagram')} disabled={sending} aria-expanded={diagramOpen} onClick={toggleDiagram}>
                                                        <GitBranch className="h-4 w-4" aria-hidden="true" />
                                                    </Button></Tooltip>
                                                    <ListenButton id={`bussola-${session.session_id}-${index}`} text={replaceToolMentions(message.content, toolMentions)} language={session.language as typeof lang || lang} counselorId={session.counselor_id} className={chatActionButtonClass} />
                                                    {message.response_id && <>
                                                        <Tooltip content={t('assistant.feedbackUp')}><Button type="button" variant="ghost" className={`${chatActionButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('assistant.feedbackUp')} aria-pressed={feedback[message.response_id] === true} disabled={feedback[message.response_id] !== undefined} onClick={() => void submitFeedback(message.response_id as string, true)}>
                                                            <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                                                        </Button></Tooltip>
                                                        <Tooltip content={t('assistant.feedbackDown')}><Button type="button" variant="ghost" className={`${chatActionButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('assistant.feedbackDown')} aria-pressed={feedback[message.response_id] === false} disabled={feedback[message.response_id] !== undefined} onClick={() => void submitFeedback(message.response_id as string, false)}>
                                                            <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                                                        </Button></Tooltip>
                                                        {feedback[message.response_id] !== undefined && <span role="status" className="ml-2 text-xs text-ink-muted">{t('assistant.feedbackThanks')}</span>}
                                                    </>}
                                                </>}
                                            />
                                        </ChatMessageActions>
                                    )}
                                </ChatRow>
                            ))}
                        </ChatTranscript>
                        {errorNote && <div className="border-t border-line px-4 py-4 sm:px-6">{errorNote}</div>}
                        {canWrite && session.status === 'in_progress' && (
                            <form onSubmit={submitMessage} className="border-t border-line bg-surface p-4">
                                {!sending && <ChatSuggestions label={t('orientation.suggested.label')} items={[0, 1, 2, 3, 4].map(index => t(`orientation.suggested.${index}`))} composerId="bussola-composer" onInsert={setInput} />}
                                <div className="flex items-end gap-2">
                                    <ChatActionsPopover label={chatLayoutLabel(lang, 'options')}>{close => <div className="divide-y divide-line">
                                        <ChatMenuSection title={chatLayoutLabel(lang, 'menuActions')}>
                                            <div ref={setVoiceOptionsContainer} />
                                            {!voiceMode && <button type="button" disabled={sending || audioBusy} className="flex min-h-control w-full items-center gap-2 rounded-control px-2 py-2 text-left text-sm hover:bg-surface-raised disabled:opacity-50" onClick={() => { close(); setVoiceMode(true); }}>
                                                <Mic className="h-4 w-4 shrink-0" />{t('audio.voice.title')}
                                            </button>}
                                            {!voiceMode && <AudioSendOption />}
                                            <AudioLanguageOption />
                                        </ChatMenuSection>
                                        <ChatResponseSettings format={{ value: responseFormat, onChange: setResponseFormat, disabled: sending }}>
                                            {isTeacherUser && <ChatMenuSetting icon={<NotebookPen className="h-4 w-4 shrink-0" aria-hidden="true" />}
                                                label={t('notebookContext.label')} value={t(`notebookContext.${notebookChoice}`)} title={t('notebookContext.label')}>
                                                <NotebookContextSelector list value={notebookChoice} onChange={changeNotebookChoice} disabled={sending} options={['default', 'practice']} />
                                                {notebookChoice === 'practice' && <PracticeNotebookPicker value={practiceNotebookId} onChange={changePracticeNotebookId} disabled={sending} />}
                                            </ChatMenuSetting>}
                                        </ChatResponseSettings>
                                        <div className="px-2 pt-2"><GuideHelpLink task="orientation" /></div>
                                    </div>}</ChatActionsPopover>
                                    <ChatComposerInput id="bussola-composer" hidden={voiceMode} value={input} onChange={(event) => setInput(event.target.value)} maxLength={4000} placeholder={t('orientation.input.placeholder')} aria-label={t('orientation.input.placeholder')} />
                                    <AudioInput value={input} onChange={setInput} onBusyChange={setAudioBusy}
                                        onSend={(text, onPartial) => submitMessage({ preventDefault() {} }, text, onPartial)}
                                        voiceMode={voiceMode} onExitVoice={() => setVoiceMode(false)} counselorId={session.counselor_id}
                                        voiceOptionsContainer={voiceOptionsContainer}
                                        composerId="bussola-composer" sessionKey={session.session_id} disabled={sending} maxLength={4000} />
                                    {!voiceMode && <ChatSendButton loading={sending} onStop={stopGeneration} disabled={!input.trim() || audioBusy} sendLabel={t('chat.send')} stopLabel={t('chat.stop')} />}
                                </div>
                            </form>
                        )}
                    </Card>

                    <ChatContinuation locale={lang} {...continuation} />

                    {session.status === 'in_progress' && session.recommendations.length > 0 && canWrite && (
                        <div className="flex justify-start">
                            <Button type="button" size="lg" onClick={() => void finish()} disabled={completing}>
                                {completing ? <Spinner className="h-4 w-4" /> : <Check className="h-4 w-4" />}{t('orientation.complete')}
                            </Button>
                        </div>
                    )}
                    {session.status === 'completed' && (
                        <Card as="section" variant="flat" className="space-y-4 border-success-line">
                            <div className="flex gap-4"><Sparkles className="h-6 w-6 shrink-0 text-success" /><div><h2 className="text-xl font-semibold text-ink">{t('orientation.completed.title')}</h2><p className="mt-1 text-sm leading-relaxed text-ink-muted">{t('orientation.completed.body')}</p></div></div>
                            {/* Concludere la Bussola non e' un vicolo cieco: la home con il
                                catalogo c'e' sempre. `?next=` lo mette solo il cancello quando
                                rimanda qui, e allora si puo' anche riprendere quella strada. */}
                            <div className="flex flex-wrap gap-2">
                                <Button type="button" variant="accent" onClick={goToTools}>{t('orientation.completed.allTools')}<ArrowRight className="h-4 w-4" /></Button>
                                {nextHref && <Link href={nextHref} className="inline-flex min-h-control items-center gap-2 rounded-control border border-line bg-surface px-4 text-sm font-semibold text-ink-body transition-colors hover:bg-surface-sunken">{t('orientation.continue')}</Link>}
                            </div>
                            <div className="flex flex-wrap gap-2 border-t border-line pt-4">
                                {canWrite && <Button type="button" variant="ghost" onClick={() => void startConversation()} className="ml-auto text-link hover:bg-brand-soft">{t('orientation.landing.new')}</Button>}
                            </div>
                        </Card>
                    )}


                </>
            )}

            {!session && errorNote}
            {!accessLoading && !canWrite && <p className="text-sm text-ink-muted" role="status">{t('session.disabledForClass')}</p>}

            {(started || resume.error) && <ResumeSection items={resume.data?.items ?? []} localResume={localResume} loading={resume.loading} error={resume.error} />}
            {!resume.loading && (
                <StartTools
                    started={started}
                    tried={[...pausedByTool.keys(), ...(localResume ? [localResume.instrument] : [])]}
                    recommendations={picks}
                    onPick={href => void leaveFor(href)}
                />
            )}
        </div>
    );
}
