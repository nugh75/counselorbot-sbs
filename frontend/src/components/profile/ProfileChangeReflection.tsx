'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Bot, RefreshCw, Save, ThumbsDown, ThumbsUp } from 'lucide-react';
import { ResponseFormatSelector } from '@/components/ui/ResponseFormatSelector';
import { useResponseFormat } from '@/lib/use-response-format';
import { ChatContinuation, useChatContinuation } from '@/components/ui/ChatContinuation';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { toast } from '@/components/ui/Toast';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { ChatBubble, ChatPendingIndicator } from '@/components/ui/ChatBubble';
import { ChatComposerInput, ChatMessageActions, ChatRow, ChatSendButton, ChatTranscript, chatActionButtonClass } from '@/components/ui/ChatShell';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { Tooltip } from '@/components/ui/Tooltip';
import { chatLayoutLabel } from '@/lib/i18n-chat-layout';
import { isNearBottom } from '@/lib/chat-scroll';

interface LearnerProfileData {
    context?: string;
    goal?: string;
    main_difficulty?: string;
    strengths?: string;
    weaknesses?: string;
    notes?: string;
    gender?: string;
    age?: string;
    school_class?: string;
    school_year?: string;
}

interface Revision {
    id: number;
    data: LearnerProfileData;
    source: string;
    session_id?: string | null;
    created_at: string;
}

interface Reflection {
    id: number;
    note: string;
    current_revision_id?: number | null;
    previous_revision_id?: number | null;
    session_id?: string | null;
    created_at: string;
}

interface ChatMessage {
    role: 'user' | 'assistant';
    content: string;
    responseId?: string;
    feedback?: boolean;
}

const PROFILE_FIELDS: { key: keyof LearnerProfileData; labelKey: string }[] = [
    { key: 'age', labelKey: 'profileChanges.field.age' },
    { key: 'gender', labelKey: 'profileChanges.field.gender' },
    { key: 'school_class', labelKey: 'profileChanges.field.schoolClass' },
    { key: 'school_year', labelKey: 'profileChanges.field.schoolYear' },
    { key: 'context', labelKey: 'profileChanges.field.context' },
    { key: 'goal', labelKey: 'profileChanges.field.goal' },
    { key: 'main_difficulty', labelKey: 'profileChanges.field.difficulty' },
    { key: 'strengths', labelKey: 'profileChanges.field.strengths' },
    { key: 'weaknesses', labelKey: 'profileChanges.field.weaknesses' },
    { key: 'notes', labelKey: 'profileChanges.field.notes' },
];

type FieldLabel = { key: keyof LearnerProfileData; label: string };

function valueOf(revision: Revision | undefined, key: keyof LearnerProfileData): string {
    return (revision?.data?.[key] || '').trim();
}

function formatRevision(revision: Revision | undefined, fields: FieldLabel[], lang: string, t: (key: string, vars?: Record<string, string | number>) => string): string {
    if (!revision) return t('profileChanges.context.noRevision');
    const lines = fields
        .map((field) => {
            const value = valueOf(revision, field.key);
            return value ? `- ${field.label}: ${value}` : '';
        })
        .filter(Boolean);
    return [t('profileChanges.context.revision', { id: revision.id, date: new Date(revision.created_at).toLocaleString(lang) }), ...lines].join('\n');
}

export function ProfileChangeReflection({ lang }: { lang: string }) {
    const { streamChat, ...continuation } = useChatContinuation();
    const { t } = useI18n();
    const [history, setHistory] = useState<Revision[]>([]);
    const [reflections, setReflections] = useState<Reflection[]>([]);
    const [revIndex, setRevIndex] = useState(0);
    const [loading, setLoading] = useState(true);
    const [note, setNote] = useState('');
    const [saving, setSaving] = useState(false);
    const [assistantOpen, setAssistantOpen] = useState(false);
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [responseFormat, setResponseFormat] = useResponseFormat('profile-reflection');
    const [chatInput, setChatInput] = useState('');
    const [chatSessionId, setChatSessionId] = useState<string | undefined>(undefined);
    const [chatConversationId, setChatConversationId] = useState<string | undefined>(undefined);
    const [chatLoading, setChatLoading] = useState(false);
    const [chatError, setChatError] = useState<string | null>(null);
    const messagesRef = useRef<HTMLDivElement>(null);
    // Finche' il lettore e' in fondo lo streaming ce lo tiene; appena risale a
    // rileggere, smette di riportarlo giu'.
    const stickToBottom = useRef(true);

    useEffect(() => {
        const el = messagesRef.current;
        if (!el || !stickToBottom.current) return;
        el.scrollTop = el.scrollHeight;
    }, [messages, chatLoading]);

    const fetchProfileChanges = useCallback(async () => {
        const [historyRes, reflectionsRes] = await Promise.all([
            apiFetch('/api/user/learner-profile/history'),
            apiFetch('/api/user/learner-profile/reflections'),
        ]);
        return {
            nextHistory: (historyRes.ok ? await historyRes.json() : []) as Revision[],
            nextReflections: (reflectionsRes.ok ? await reflectionsRes.json() : []) as Reflection[],
        };
    }, []);

    const load = useCallback(async () => {
        setLoading(true);
        try {
            const { nextHistory, nextReflections } = await fetchProfileChanges();
            setHistory(nextHistory);
            setReflections(nextReflections);
        } finally {
            setLoading(false);
        }
    }, [fetchProfileChanges]);

    useEffect(() => {
        let active = true;
        fetchProfileChanges()
            .then(({ nextHistory, nextReflections }) => {
                if (!active) return;
                setHistory(nextHistory);
                setReflections(nextReflections);
                setLoading(false);
            })
            .catch(() => {
                if (active) setLoading(false);
            });
        return () => { active = false; };
    }, [fetchProfileChanges]);

    const current = history[revIndex];
    const previous = history[revIndex + 1];
    const profileFields = useMemo(
        () => PROFILE_FIELDS.map((field) => ({ key: field.key, label: t(field.labelKey) })),
        [t],
    );

    const changes = useMemo(() => {
        if (!current || !previous) return [];
        return profileFields.map((field) => {
            const before = valueOf(previous, field.key);
            const after = valueOf(current, field.key);
            return before !== after ? { ...field, before, after } : null;
        }).filter(Boolean) as { key: keyof LearnerProfileData; label: string; before: string; after: string }[];
    }, [current, previous, profileFields]);

    const studentContext = useMemo(() => {
        const reflectionLines = reflections.slice(0, 5).map((r) => `- ${new Date(r.created_at).toLocaleDateString(lang)}: ${r.note}`);
        return [
            t('profileChanges.context.currentProfile'),
            formatRevision(current, profileFields, lang, t),
            '',
            t('profileChanges.context.previousProfile'),
            formatRevision(previous, profileFields, lang, t),
            '',
            t('profileChanges.context.detectedChanges'),
            changes.length
                ? changes.map((c) => `- ${c.label}: ${t('profileChanges.before').toLowerCase()} "${c.before || '-'}", ${t('profileChanges.now').toLowerCase()} "${c.after || '-'}"`).join('\n')
                : t('profileChanges.noTextChanges'),
            '',
            t('profileChanges.context.savedReflections'),
            reflectionLines.length ? reflectionLines.join('\n') : t('profileChanges.context.noSavedReflections'),
        ].join('\n');
    }, [changes, current, previous, reflections, lang, profileFields, t]);

    const saveProfileReflection = async () => {
        const res = await apiFetch('/api/user/learner-profile/reflections', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                note,
                current_revision_id: current?.id ?? null,
                previous_revision_id: previous?.id ?? null,
                session_id: null,
            }),
        });
        if (!res.ok) throw new Error('Save failed');
    };

    const saveReflection = async () => {
        if (!note.trim()) return;
        setSaving(true);
        try {
            await saveProfileReflection();
            setNote('');
            await load();
            toast.success(t('profileChanges.saved'));
        } catch (e) {
            console.error('Failed to save reflection', e);
            toast.error(t('toast.error'));
        } finally {
            setSaving(false);
        }
    };

    const sendToAssistant = async (customQuestion?: string) => {
        const question = (customQuestion || chatInput).trim();
        if (!question || chatLoading) return;
        setChatInput('');
        setChatError(null);
        stickToBottom.current = true;
        setMessages((items) => [...items, { role: 'user', content: question }, { role: 'assistant', content: '' }]);
        setChatLoading(true);
        try {
            const result = await streamChat(
                {
                    message: question,
                    response_format: responseFormat,
                    audience: 'studente',
                    collection: 'counselorbot',
                    language: lang,
                    session_id: chatSessionId,
                    conversation_id: chatConversationId,
                    student_context: studentContext,
                },
                (full) => {
                    setMessages((items) => {
                        const next = [...items];
                        next[next.length - 1] = { role: 'assistant', content: full };
                        return next;
                    });
                },
                undefined,
                undefined,
                '/api/site-chat/stream',
            );
            setMessages((items) => {
                const next = [...items];
                next[next.length - 1] = { role: 'assistant', content: result.response, responseId: result.response_id };
                return next;
            });
            if (result.session_id) setChatSessionId(result.session_id);
            if (result.conversation_id) setChatConversationId(result.conversation_id);
        } catch (e) {
            const message = e instanceof Error ? e.message : t('toast.error');
            setMessages((items) => {
                const next = [...items];
                const last = next[next.length - 1];
                if (last?.role === 'assistant' && !last.content.trim()) next.pop();
                return next;
            });
            setChatError(message);
        } finally {
            setChatLoading(false);
        }
    };

    // Il feedback riusa /api/strategy-feedback, lo stesso delle altre chat:
    // il response_id emesso dalla risposta basta a registrare il voto.
    const submitFeedback = async (index: number, helpful: boolean) => {
        const message = messages[index];
        if (!message?.responseId || message.feedback !== undefined) return;
        setMessages((items) => items.map((item, i) => (i === index ? { ...item, feedback: helpful } : item)));
        try {
            await fetch('/api/strategy-feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    strategy_ids: [],
                    response_id: message.responseId,
                    questionnaire_type: 'SITE',
                    phase: 'profile-reflection',
                    language: lang,
                    helpful,
                }),
            });
        } catch (e) {
            console.error('Feedback non inviato', e);
        }
    };

    const startAssistant = () => {
        setAssistantOpen(true);
        if (messages.length === 0) {
            void sendToAssistant(t('profileChanges.assistantProfileQuestion'));
        }
    };

    const selectClass = 'mt-1 w-full rounded-control border border-line-strong bg-surface px-4 py-2 text-sm text-ink focus:outline-none focus:ring-2 focus:ring-focus';

    // La regione aria-live del trascritto porta due soli stati: l'attesa e poi
    // la risposta finita, mai un token per volta durante lo streaming.
    const lastMessage = messages[messages.length - 1];
    const liveAnnouncement = chatLoading
        ? t('guided.thinking')
        : lastMessage?.role === 'assistant' && lastMessage.content.trim()
            ? lastMessage.content
            : '';

    const reflectionBlock = (
        <div className="space-y-4 border-t border-line pt-4">
            <label className="block">
                <span className="text-xs font-semibold text-ink-muted">{t('profileChanges.reflectionLabel')}</span>
                <textarea
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    rows={4}
                    className="mt-1 w-full rounded-control border border-line-strong px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-focus"
                    placeholder={t('profileChanges.reflectionPlaceholder')}
                />
            </label>
            <div className="flex flex-wrap gap-2">
                <Button
                    type="button"
                    onClick={() => void saveReflection()}
                    disabled={saving || !note.trim()}>
                    <Save className="h-4 w-4" />
                    {t('profileChanges.saveReflection')}
                </Button>
                <button
                    type="button"
                    onClick={startAssistant}
                    className="inline-flex min-h-control items-center gap-2 rounded-control border border-brand-line bg-surface px-4 py-2 text-sm font-semibold text-link hover:bg-brand-soft"
                >
                    <Bot className="h-4 w-4" />
                    {t('profileChanges.assistantButton')}
                </button>
            </div>
            {reflections.length > 0 && (
                <div className="space-y-2 border-t border-line pt-4">
                    {reflections.slice(0, 3).map((reflection) => (
                        <div key={reflection.id} className="border-b border-line pb-3 text-sm text-ink-muted last:border-0">
                            <div className="text-xs font-semibold text-ink-muted">
                                {new Date(reflection.created_at).toLocaleDateString(lang)}
                            </div>
                            {reflection.note}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );

    return (
        <Card as="section" variant="flat" className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h2 className="text-lg font-semibold text-ink">
                        {t('profileChanges.title')}
                    </h2>
                    <p className="mt-1 text-sm text-ink-muted">{t('profileChanges.subtitle')}</p>
                </div>
                <button
                    type="button"
                    onClick={() => void load()}
                    className="inline-flex min-h-control items-center gap-2 rounded-control border border-line bg-surface px-4 py-2 text-xs font-semibold text-ink-muted hover:bg-surface-sunken"
                >
                    <RefreshCw className="h-3.5 w-3.5" />
                    {t('profileChanges.refresh')}
                </button>
            </div>

            {loading ? (
                <div className="text-sm text-ink-muted">{t('profileChanges.loading')}</div>
            ) : !current ? (
                <div className="text-sm text-ink-muted">
                    {t('profileChanges.profileEmpty')}
                </div>
            ) : (
                <div className="space-y-4">
                    <label className="block">
                        <span className="text-xs font-semibold text-ink-muted">{t('profileChanges.selectChange')}</span>
                        <select
                            value={revIndex}
                            onChange={(event) => setRevIndex(Number(event.target.value))}
                            className={selectClass}
                        >
                            {history.map((rev, index) => {
                                const prev = history[index + 1];
                                const label = prev
                                    ? t('profileChanges.optionCompared', { date: new Date(rev.created_at).toLocaleString(lang), previousDate: new Date(prev.created_at).toLocaleDateString(lang) })
                                    : t('profileChanges.optionFirstRevision', { date: new Date(rev.created_at).toLocaleString(lang) });
                                return <option key={rev.id} value={index}>{label}</option>;
                            })}
                        </select>
                    </label>

                    {!previous ? (
                        <div className="text-sm text-ink-muted">
                            {t('profileChanges.firstRevision')}
                        </div>
                    ) : changes.length ? (
                        <div className="divide-y divide-line">
                            {changes.map((change) => (
                                <div key={change.key} className="py-3 text-sm">
                                    <div className="font-semibold text-ink">{change.label}</div>
                                    <div className="mt-1 space-y-1 text-xs text-ink-muted">
                                        <div><span className="font-semibold text-ink-muted">{t('profileChanges.before')}:</span> {change.before || '-'}</div>
                                        <div><span className="font-semibold text-link">{t('profileChanges.now')}:</span> {change.after || '-'}</div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="text-sm text-ink-muted">
                            {t('profileChanges.noTextChanges')}
                        </div>
                    )}

                    {reflectionBlock}
                </div>
            )}

            {assistantOpen && (
                <div className="space-y-4 border-t border-line pt-4">
                    <h3 id="profile-reflection-chat-title" className="text-sm font-semibold text-ink">
                        {t('profileChanges.assistantTitle')}
                    </h3>
                    <ChatTranscript
                        ref={messagesRef}
                        announcement={liveAnnouncement}
                        aria-labelledby="profile-reflection-chat-title"
                        onScroll={(event) => { stickToBottom.current = isNearBottom(event.currentTarget); }}
                        className="max-h-80 space-y-4 overflow-y-auto rounded-card bg-surface-sunken p-4"
                    >
                        {messages.map((message, index) => (
                            <ChatRow key={index} role={message.role}>
                                <ChatBubble role={message.role}>
                                    {message.role === 'assistant' ? (
                                        message.content.trim() ? (
                                            <ChatMarkdown content={message.content} locale={lang} errorMessage={t('guided.stepConnError')} />
                                        ) : (
                                            <ChatPendingIndicator label={t('guided.thinking')} />
                                        )
                                    ) : (
                                        <span className="whitespace-pre-line">{message.content}</span>
                                    )}
                                </ChatBubble>
                                {message.role === 'assistant' && message.content.trim() && message.responseId && (
                                    <ChatMessageActions label={chatLayoutLabel(lang, 'messageActions')}>
                                        <Tooltip content={t('assistant.feedbackUp')}>
                                            <Button type="button" variant="ghost" className={`${chatActionButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('assistant.feedbackUp')} aria-pressed={message.feedback === true} disabled={message.feedback !== undefined} onClick={() => void submitFeedback(index, true)}>
                                                <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                                            </Button>
                                        </Tooltip>
                                        <Tooltip content={t('assistant.feedbackDown')}>
                                            <Button type="button" variant="ghost" className={`${chatActionButtonClass} aria-pressed:bg-brand-soft aria-pressed:text-link`} aria-label={t('assistant.feedbackDown')} aria-pressed={message.feedback === false} disabled={message.feedback !== undefined} onClick={() => void submitFeedback(index, false)}>
                                                <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                                            </Button>
                                        </Tooltip>
                                        {message.feedback !== undefined && <span role="status" className="ml-2 text-xs text-ink-muted">{t('assistant.feedbackThanks')}</span>}
                                    </ChatMessageActions>
                                )}
                            </ChatRow>
                        ))}
                    </ChatTranscript>
                    {chatError && <Callout variant="danger" title={t('profileChanges.errorPrefix')}>{chatError}</Callout>}
                    <ChatContinuation locale={lang} {...continuation} />
                    <ResponseFormatSelector value={responseFormat} onChange={setResponseFormat} disabled={chatLoading} />
                    <form onSubmit={(event) => { event.preventDefault(); void sendToAssistant(); }} className="flex items-end gap-2">
                        <ChatComposerInput
                            id="profile-reflection-composer"
                            value={chatInput}
                            onChange={(event) => setChatInput(event.target.value)}
                            placeholder={t('profileChanges.chatPlaceholder')}
                            aria-label={t('profileChanges.chatPlaceholder')}
                        />
                        <ChatSendButton loading={chatLoading} disabled={!chatInput.trim()} sendLabel={t('chat.send')} />
                    </form>
                </div>
            )}
        </Card>
    );
}
