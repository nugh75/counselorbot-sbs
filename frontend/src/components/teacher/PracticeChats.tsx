'use client';

// Chat guidate in prova di un taccuino: aperte o concluse, dai log dei turni.
// La trascrizione resta leggibile anche dopo «Concludi»; quelle ancora aperte
// (snapshot autosalvato) si riaprono per proseguire.

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/Button';
import { ChatBubble } from '@/components/ui/ChatBubble';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { ChatRow } from '@/components/ui/ChatShell';
import { useI18n } from '@/lib/i18n-context';
import { practiceNotebookText } from '@/lib/i18n-practice-notebooks';
import { QUESTIONNAIRES, type QuestionnaireType } from '@/lib/questionnaires';
import type { FrozenSessionSummary } from '@/lib/frozen-session';
import type { PracticeChat, PracticeChatMessage } from '@/lib/practice-notebooks';
import { practiceNotebookApi } from '@/lib/practice-notebooks-api';

const linkAction = 'inline-flex min-h-control items-center text-sm font-semibold text-link underline underline-offset-2 disabled:opacity-50';

type Row = { sessionId: string; instrument: string; updatedAt?: string | null; turns?: number; logged: boolean; open: boolean };

export function PracticeChats({ notebookId, openChats, openChatsFailed }: {
    notebookId: number;
    openChats: FrozenSessionSummary[] | null;
    openChatsFailed: boolean;
}) {
    const { lang, t } = useI18n();
    const l = (key: Parameters<typeof practiceNotebookText>[1]) => practiceNotebookText(lang, key);
    const [chats, setChats] = useState<PracticeChat[] | null>(null);
    const [failed, setFailed] = useState(false);
    const [shown, setShown] = useState<string | null>(null);
    const [transcript, setTranscript] = useState<PracticeChatMessage[] | null>(null);
    const [transcriptFailed, setTranscriptFailed] = useState(false);

    const load = useCallback(async () => {
        setFailed(false);
        try {
            setChats(await practiceNotebookApi.chats(notebookId));
        } catch {
            setFailed(true);
        }
    }, [notebookId]);
    useEffect(() => {
        practiceNotebookApi.chats(notebookId).then(setChats).catch(() => setFailed(true));
    }, [notebookId]);

    const instrumentName = (id: string) => {
        const localized = t(`q.${id}.name`);
        return localized === `q.${id}.name` ? QUESTIONNAIRES[id as QuestionnaireType]?.name ?? id : localized;
    };

    // Le chat aperte prima che il server registrasse il taccuino arrivano solo dallo snapshot.
    const openIds = new Set((openChats ?? []).map((chat) => chat.session_id));
    const rows: Row[] = [
        ...(chats ?? []).map((chat) => ({
            sessionId: chat.session_id, instrument: chat.questionnaire_type ?? '', updatedAt: chat.updated_at,
            turns: chat.turns, logged: true, open: openIds.has(chat.session_id),
        })),
        ...(openChats ?? []).filter((chat) => !(chats ?? []).some((row) => row.session_id === chat.session_id)).map((chat) => ({
            sessionId: chat.session_id, instrument: chat.questionnaire_type, updatedAt: chat.updated_at, logged: false, open: true,
        })),
    ];

    const toggle = async (sessionId: string) => {
        if (shown === sessionId) { setShown(null); return; }
        setShown(sessionId);
        setTranscript(null);
        setTranscriptFailed(false);
        try {
            setTranscript(await practiceNotebookApi.transcript(notebookId, sessionId));
        } catch {
            setTranscriptFailed(true);
        }
    };

    return (
        <section data-practice-chats aria-labelledby={`practice-chats-heading-${notebookId}`} className="space-y-2">
            <h2 id={`practice-chats-heading-${notebookId}`} className="border-b-2 border-line-section pb-2 text-xl font-semibold text-ink">{l('practiceChats')}</h2>
            <p className="text-sm text-ink-muted">{l('practiceChatsHint')}</p>
            {(failed || openChatsFailed) && <div role="alert" className="flex flex-wrap items-center gap-2 text-sm text-danger">
                <p>{l('chatsError')}</p>
                {failed && <Button type="button" variant="secondary" onClick={() => void load()}>{l('retry')}</Button>}
            </div>}
            {chats !== null && openChats !== null && !rows.length && <p className="text-sm text-ink-muted">{l('noPracticeChats')}</p>}
            <ul>
                {rows.map((row) => (
                    <li key={row.sessionId} data-practice-chat={row.sessionId} className="border-b border-line py-2 text-sm">
                        <div className="flex flex-wrap items-center gap-x-4">
                            <span className="min-w-0 flex-1 text-ink">
                                <span className="font-semibold">{instrumentName(row.instrument)}</span>
                                <span className="ml-2 text-xs text-ink-muted">
                                    {[row.updatedAt ? new Date(row.updatedAt).toLocaleDateString(lang) : '', l(row.open ? 'chatOpen' : 'chatCompleted')].filter(Boolean).join(' · ')}
                                </span>
                            </span>
                            {row.open && <Link href={`/?frozen=${encodeURIComponent(row.sessionId)}`} className={linkAction}>{l('openChat')}</Link>}
                            {row.logged && <button type="button" aria-expanded={shown === row.sessionId} onClick={() => void toggle(row.sessionId)} className={linkAction}>
                                {l(shown === row.sessionId ? 'hideTranscript' : 'readTranscript')}
                            </button>}
                        </div>
                        {shown === row.sessionId && (
                            <div data-practice-transcript role="log" aria-label={instrumentName(row.instrument)} className="mt-2 space-y-2">
                                {transcript === null && !transcriptFailed && <p role="status" className="text-sm text-ink-muted">{t('common.loading')}</p>}
                                {transcriptFailed && <p role="alert" className="text-sm text-danger">{l('transcriptError')}</p>}
                                {transcript?.map((message, index) => (
                                    <ChatRow key={index} role={message.role === 'student' ? 'user' : 'assistant'}>
                                        <ChatBubble role={message.role === 'student' ? 'user' : 'assistant'} className="max-w-full">
                                            <p className={`mb-1 text-xs font-semibold ${message.role === 'student' ? '' : 'text-ink-muted'}`}>{l(message.role === 'student' ? 'roleStudent' : 'roleCounselor')}</p>
                                            {message.role === 'student'
                                                ? <p className="whitespace-pre-wrap">{message.text}</p>
                                                : <ChatMarkdown content={message.text} locale={lang} errorMessage={t('guided.stepConnError')} />}
                                        </ChatBubble>
                                    </ChatRow>
                                ))}
                            </div>
                        )}
                    </li>
                ))}
            </ul>
        </section>
    );
}
