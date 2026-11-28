// Helper per consumare l'endpoint SSE /api/chat/stream.
// Chiama onDelta(fullText) ad ogni aggiornamento e ritorna la risposta finale.

// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { withViewAsHeaders } from './auth.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { chatHTTPErrorCode, safeChatErrorCode } from './chat-errors.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { CONTROL_MARKERS, extractControlSignals, stripControlMarkersForDisplay, type ControlSignal } from './control-markers.ts';
import type { RecommendationCatalog } from '@/lib/recommendations';
import type { EventBookletDraft } from '@/lib/event-booklet';
import type { GoalDraft } from '@/lib/goal-draft';
import type { FuturoCard, FuturoScenario } from '@/lib/futuro-blocks';
import type { ExplorationEvent } from '@/lib/guided-navigation';

export interface ChatStreamResult {
    exploration?: ExplorationEvent | null;
    response: string;
    session_id?: string;
    conversation_id?: string;
    strategy_ids?: string[];
    response_id?: string;
    idea_revision_id?: number;
    sources?: string[];
    recommendations?: RecommendationCatalog;
    event_booklet?: EventBookletDraft | null;
    goal_draft?: GoalDraft | null;
    futuro_cards?: FuturoCard[];
    futuro_scenarios?: FuturoScenario[];
    // Segnali di controllo del modello (es. AVANZA_STEP): mai nel testo.
    control_signals: ControlSignal[];
}

export class IncompleteChatStreamError extends Error {
    partial: Omit<ChatStreamResult, 'control_signals'>;
    constructor(partial: Omit<ChatStreamResult, 'control_signals'>, options?: ErrorOptions) {
        super('The response was interrupted before completion.', options);
        this.name = 'IncompleteChatStreamError';
        this.partial = partial;
    }
}

export class ChatProviderError extends Error {
    code: string;
    constructor(code: string) {
        super('The AI provider could not complete the request.');
        this.name = 'ChatProviderError';
        this.code = code;
    }
}

export async function streamChat(
    payload: Record<string, unknown>,
    onDelta: (fullText: string) => void,
    signal?: AbortSignal,
    onReasoning?: (fullReasoning: string) => void,
    endpoint: string = '/api/chat/stream',
): Promise<ChatStreamResult> {
    const res = await fetch(endpoint, {
        method: 'POST',
        headers: withViewAsHeaders({ 'Content-Type': 'application/json', 'X-CounselorBot-Language': typeof payload.language === 'string' ? payload.language : 'it' }),
        body: JSON.stringify(payload),
        signal,
    });

    if (!res.ok || !res.body) {
        const body: unknown = await res.json().catch(() => null);
        if (signal?.aborted) throw signal.reason ?? new DOMException('Aborted', 'AbortError');
        throw new ChatProviderError(chatHTTPErrorCode(res.status, body));
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let full = typeof payload.partial_response === 'string' ? payload.partial_response : '';
    let completed = false;
    let incomplete = false;
    let reasoning = '';
    let sessionId: string | undefined;
    let conversationId: string | undefined;
    let strategyIds: string[] | undefined;
    let responseId: string | undefined;
    let ideaRevisionId: number | undefined;
    let sources: string[] | undefined;
    let recommendations: RecommendationCatalog | undefined;
    let eventBooklet: EventBookletDraft | null | undefined;
    let goalDraftValue: GoalDraft | null | undefined;
    let futuroCards: FuturoCard[] | undefined;
    let futuroScenarios: FuturoScenario[] | undefined;
    let exploration: ExplorationEvent | null | undefined;
    let serverSignals: string[] = [];
    // Ogni testo che esce di qui passa dal filtro comune dei segnali.
    const emit = () => onDelta(stripControlMarkersForDisplay(full));

    try {
        for (;;) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });

            const parts = buffer.replace(/\r\n/g, '\n').split('\n\n');
            buffer = parts.pop() || '';

            for (const part of parts) {
                const line = part.trim();
                if (!line.startsWith('data:')) continue;
                const json = line.slice(5).trim();
                if (!json) continue;

                let evt: { exploration?: ExplorationEvent | null; delta?: string; display?: string; reasoning?: string; done?: boolean; incomplete?: boolean; response?: string; session_id?: string; conversation_id?: string; strategy_ids?: string[]; response_id?: string; idea_revision_id?: number; sources?: string[]; recommendations?: RecommendationCatalog; event_booklet?: EventBookletDraft | null; goal_draft?: GoalDraft | null; futuro_cards?: FuturoCard[]; futuro_scenarios?: FuturoScenario[]; control_signals?: string[]; error?: string; error_code?: string };
                try {
                    evt = JSON.parse(json);
                } catch {
                    continue;
                }

                if (evt.session_id) sessionId = evt.session_id;
                if (evt.conversation_id) conversationId = evt.conversation_id;
                if (evt.error) {
                    const code = safeChatErrorCode(evt.error_code);
                    if (code) throw new ChatProviderError(code);
                    throw new Error(evt.error);
                }
                if (typeof evt.reasoning === 'string') {
                    reasoning += evt.reasoning;
                    onReasoning?.(reasoning);
                }
                if (typeof evt.display === 'string') {
                    full = evt.display;
                    emit();
                } else if (typeof evt.delta === 'string') {
                    full += evt.delta;
                    emit();
                }
                if (evt.done) {
                    completed = true;
                    incomplete = evt.incomplete === true;
                    if (typeof evt.response === 'string') full = evt.response;
                    if (incomplete) emit();
                    if (Array.isArray(evt.control_signals)) serverSignals = evt.control_signals;
                    sessionId = evt.session_id ?? sessionId;
                    conversationId = evt.conversation_id ?? conversationId;
                    strategyIds = evt.strategy_ids;
                    responseId = evt.response_id;
                    ideaRevisionId = evt.idea_revision_id;
                    sources = evt.sources;
                    recommendations = evt.recommendations;
                    eventBooklet = evt.event_booklet;
                    goalDraftValue = evt.goal_draft;
                    futuroCards = evt.futuro_cards;
                    futuroScenarios = evt.futuro_scenarios;
                    exploration = evt.exploration;
                }
            }
            if (completed) break;
        }
    } catch (error) {
        if (signal?.aborted || !full.trim()) throw error;
        throw new IncompleteChatStreamError({ response: extractControlSignals(full).visible, session_id: sessionId, conversation_id: conversationId }, { cause: error });
    } finally {
        await reader.cancel().catch(() => {});
        reader.releaseLock();
    }
    if (!completed || incomplete) {
        throw new IncompleteChatStreamError({ response: extractControlSignals(full).visible, session_id: sessionId, conversation_id: conversationId });
    }

    const { visible, signals } = extractControlSignals(full);
    const known = serverSignals.filter((name): name is ControlSignal => (CONTROL_MARKERS as readonly string[]).includes(name));
    const controlSignals = [...new Set<ControlSignal>([...known, ...signals])];
    return { exploration, control_signals: controlSignals, response: visible, session_id: sessionId, conversation_id: conversationId, strategy_ids: strategyIds, response_id: responseId, idea_revision_id: ideaRevisionId, sources, recommendations, event_booklet: eventBooklet, goal_draft: goalDraftValue, futuro_cards: futuroCards, futuro_scenarios: futuroScenarios };
}
