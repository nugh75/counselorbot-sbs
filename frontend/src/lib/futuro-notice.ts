// Lettura «Come pensa il futuro» (backend/futuro_notice.py): descrittiva, con
// citazioni verificate e note append-only di studente e docente. La GET non
// chiama il modello; ogni blocco si genera con una POST sul chunk corrente.

export const FUTURO_NOTICE_SECTIONS = [
    'motivation',
    'future_attitude',
    'self_perception',
    'values_themes',
    'scenario_first_step',
] as const;
export type FuturoNoticeSection = (typeof FUTURO_NOTICE_SECTIONS)[number];
export type FuturoNoticeStatus = 'empty' | 'missing' | 'stale' | 'ready';
export type FuturoNoteRole = 'student' | 'teacher';

export interface FuturoNoticeEvidence {
    id: string;
    kind: string;
    title: string;
    author: string;
    date: string | null;
    instrument: string;
    quote: string;
}

export interface FuturoNoticeItem {
    text: string;
    evidence: FuturoNoticeEvidence[];
}

export interface FuturoNoticeNote {
    id: number;
    author_username: string;
    author_role: FuturoNoteRole;
    text: string;
    created_at: string | null;
}

export interface FuturoNotice {
    username: string;
    instrument: string;
    status: FuturoNoticeStatus;
    sections: Record<FuturoNoticeSection, FuturoNoticeItem[]>;
    section_titles: Partial<Record<FuturoNoticeSection, string>>;
    conversation_prompts: string[];
    notes: FuturoNoticeNote[];
    pending_chunks: string[];
    total_chunks: number;
    source_count: number;
    generated_at: string | null;
    fingerprint: string;
}

const STATUSES: FuturoNoticeStatus[] = ['empty', 'missing', 'stale', 'ready'];
const ROLES: FuturoNoteRole[] = ['student', 'teacher'];

function string(value: unknown): string {
    return typeof value === 'string' ? value : '';
}

function evidence(value: unknown): FuturoNoticeEvidence | null {
    if (!value || typeof value !== 'object') return null;
    const row = value as Record<string, unknown>;
    const quote = string(row.quote).trim();
    if (!quote) return null;
    return {
        id: string(row.id),
        kind: string(row.kind),
        title: string(row.title),
        author: string(row.author),
        date: typeof row.date === 'string' ? row.date : null,
        instrument: string(row.instrument),
        quote,
    };
}

function item(value: unknown): FuturoNoticeItem | null {
    if (!value || typeof value !== 'object') return null;
    const row = value as Record<string, unknown>;
    const text = string(row.text).trim();
    if (!text) return null;
    const evidenceRows = Array.isArray(row.evidence) ? row.evidence : [];
    return { text, evidence: evidenceRows.map(evidence).filter((entry): entry is FuturoNoticeEvidence => entry !== null) };
}

function note(value: unknown): FuturoNoticeNote | null {
    if (!value || typeof value !== 'object') return null;
    const row = value as Record<string, unknown>;
    if (typeof row.id !== 'number' || !ROLES.includes(row.author_role as FuturoNoteRole)) return null;
    const text = string(row.text).trim();
    if (!text) return null;
    return {
        id: row.id,
        author_username: string(row.author_username),
        author_role: row.author_role as FuturoNoteRole,
        text,
        created_at: typeof row.created_at === 'string' ? row.created_at : null,
    };
}

export function parseFuturoNotice(payload: unknown): FuturoNotice {
    const data = payload as Record<string, unknown> | null;
    if (!data || !STATUSES.includes(data.status as FuturoNoticeStatus)) throw new Error('invalid futuro notice');
    const rawSections = data.sections && typeof data.sections === 'object' ? data.sections as Record<string, unknown> : {};
    const sections = Object.fromEntries(FUTURO_NOTICE_SECTIONS.map(name => {
        const rows = Array.isArray(rawSections[name]) ? rawSections[name] as unknown[] : [];
        return [name, rows.map(item).filter((entry): entry is FuturoNoticeItem => entry !== null)];
    })) as Record<FuturoNoticeSection, FuturoNoticeItem[]>;
    const titles = data.section_titles && typeof data.section_titles === 'object' ? data.section_titles as Record<string, unknown> : {};
    const rawNotes = Array.isArray(data.notes) ? data.notes : [];
    const rawPrompts = Array.isArray(data.conversation_prompts) ? data.conversation_prompts : [];
    const pending = Array.isArray(data.pending_chunks) ? data.pending_chunks.filter((chunk): chunk is string => typeof chunk === 'string') : [];
    return {
        username: string(data.username),
        instrument: string(data.instrument),
        status: data.status as FuturoNoticeStatus,
        sections,
        section_titles: Object.fromEntries(FUTURO_NOTICE_SECTIONS
            .filter(name => typeof titles[name] === 'string')
            .map(name => [name, titles[name]])) as Partial<Record<FuturoNoticeSection, string>>,
        conversation_prompts: rawPrompts.filter((text): text is string => typeof text === 'string' && Boolean(text.trim())),
        notes: rawNotes.map(note).filter((entry): entry is FuturoNoticeNote => entry !== null),
        pending_chunks: pending,
        total_chunks: typeof data.total_chunks === 'number' ? data.total_chunks : 0,
        source_count: typeof data.source_count === 'number' ? data.source_count : 0,
        generated_at: typeof data.generated_at === 'string' ? data.generated_at : null,
        fingerprint: string(data.fingerprint),
    };
}

export function futuroNoticeUrl(base: string, lang: string): string {
    return `${base}?${new URLSearchParams({ lang })}`;
}

export function futuroChunkUrl(base: string, chunk: string, lang: string): string {
    return `${base}?${new URLSearchParams({ chunk, lang })}`;
}

export function futuroNotesUrl(base: string): string {
    return `${base}/notes`;
}

export function noticeNeedsGeneration(notice: FuturoNotice): boolean {
    return notice.status === 'missing' || notice.status === 'stale' || notice.pending_chunks.length > 0;
}

export async function fetchFuturoNotice(base: string, lang: string, fetcher: typeof fetch = fetch, signal?: AbortSignal): Promise<FuturoNotice> {
    const response = await fetcher(futuroNoticeUrl(base, lang), { signal });
    if (!response.ok) throw new Error(`futuro notice read failed (${response.status})`);
    return parseFuturoNotice(await response.json());
}

export async function generateFuturoChunk(base: string, chunk: string, lang: string, fetcher: typeof fetch = fetch, signal?: AbortSignal): Promise<FuturoNotice> {
    const response = await fetcher(futuroChunkUrl(base, chunk, lang), { method: 'POST', signal });
    if (!response.ok) throw new Error(`futuro notice generation failed (${response.status})`);
    return parseFuturoNotice(await response.json());
}

export async function addFuturoNote(base: string, text: string, fetcher: typeof fetch = fetch, signal?: AbortSignal): Promise<FuturoNoticeNote> {
    const response = await fetcher(futuroNotesUrl(base), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
        signal,
    });
    if (!response.ok) throw new Error(`futuro note write failed (${response.status})`);
    const saved = note(await response.json());
    if (!saved) throw new Error('invalid futuro note');
    return saved;
}
