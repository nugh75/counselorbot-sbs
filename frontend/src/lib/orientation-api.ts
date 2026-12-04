import { apiFetch } from './auth';
import type { Lang } from './i18n';

export interface OrientationMessage {
    role: 'user' | 'assistant';
    content: string;
    // Assistant replies saved since 👍/👎 exist carry it; older ones do not.
    response_id?: string;
}

export interface OrientationSessionRecommendation {
    id: string;
    reason: string;
}

export interface OrientationSession {
    session_id: string;
    language: Lang;
    counselor_id?: number | null;
    status: 'in_progress' | 'completed';
    messages: OrientationMessage[];
    recommendations: OrientationSessionRecommendation[];
    created_at: string;
    updated_at?: string | null;
    completed_at?: string | null;
}

export interface OrientationStatus {
    eligible: boolean;
    completed: boolean;
    required: boolean;
    legacy_exempt: boolean;
    in_progress_session_id?: string | null;
    latest_session_id?: string | null;
}

async function readJson<T>(response: Response): Promise<T> {
    if (!response.ok) throw new Error(`Orientation API: ${response.status}`);
    return response.json();
}

export async function fetchOrientationStatus(): Promise<OrientationStatus> {
    return readJson(await apiFetch('/api/orientation/status'));
}

// Taccuino di prova del docente (vedi notebook-context.ts): il server lo
// onora solo per un docente proprietario, a ogni richiesta.
type NotebookPayload = { notebook_context?: string; practice_notebook_id?: number };

export async function startOrientation(language: Lang, newSession = false, counselorId?: number | null, notebook: NotebookPayload = {}): Promise<OrientationSession> {
    return readJson(await apiFetch('/api/orientation/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language, new_session: newSession, counselor_id: counselorId, ...notebook }),
    }));
}

export async function fetchOrientationSession(sessionId: string): Promise<OrientationSession> {
    return readJson(await apiFetch(`/api/orientation/sessions/${encodeURIComponent(sessionId)}`));
}

export function orientationMessageStreamPath(sessionId: string): string {
    return `/api/orientation/sessions/${encodeURIComponent(sessionId)}/message/stream`;
}

export async function completeOrientation(sessionId: string): Promise<OrientationSession> {
    return readJson(await apiFetch(`/api/orientation/sessions/${encodeURIComponent(sessionId)}/complete`, {
        method: 'POST',
    }));
}
