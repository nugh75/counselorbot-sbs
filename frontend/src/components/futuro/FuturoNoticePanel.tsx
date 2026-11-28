'use client';

import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Sparkles } from 'lucide-react';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { futuroText, type FuturoTextKey } from '@/lib/i18n-futuro';
import {
    addFuturoNote,
    fetchFuturoNotice,
    generateFuturoChunk,
    FUTURO_NOTICE_SECTIONS,
    noticeNeedsGeneration,
    type FuturoNotice,
} from '@/lib/futuro-notice';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { Field, Textarea } from '@/components/ui/Field';

type NoteState = 'idle' | 'saving' | 'saved' | 'error' | 'empty';

// Lettura «Come pensa il futuro» condivisa da studente e docente. La GET mostra
// lo stato corrente; ogni blocco si genera con una POST sul chunk, come il
// Noticing. Le note sono append-only e mostrano autore, ruolo e data.
export function FuturoNoticePanel({ base }: { base: string }) {
    const { lang, t } = useI18n();
    const [notice, setNotice] = useState<FuturoNotice | null>(null);
    const [loading, setLoading] = useState(true);
    const [failed, setFailed] = useState(false);
    const [busy, setBusy] = useState(false);
    const [generationFailed, setGenerationFailed] = useState(false);
    const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
    const [noteText, setNoteText] = useState('');
    const [noteState, setNoteState] = useState<NoteState>('idle');
    const controller = useRef<AbortController | null>(null);

    const load = useCallback(async () => {
        controller.current?.abort();
        const abort = new AbortController();
        controller.current = abort;
        setLoading(true);
        setFailed(false);
        try {
            const next = await fetchFuturoNotice(base, lang, apiFetch, abort.signal);
            if (!abort.signal.aborted) setNotice(next);
        } catch {
            if (!abort.signal.aborted) setFailed(true);
        } finally {
            if (!abort.signal.aborted) setLoading(false);
        }
    }, [base, lang]);

    useEffect(() => {
        // eslint-disable-next-line react-hooks/set-state-in-effect -- the loading state belongs to the external read, not to a render-derived value
        void load();
        return () => controller.current?.abort();
    }, [load]);

    const generate = async () => {
        if (!notice || busy || !notice.pending_chunks.length) return;
        controller.current?.abort();
        const abort = new AbortController();
        controller.current = abort;
        setBusy(true);
        setGenerationFailed(false);
        setProgress({ done: 0, total: notice.pending_chunks.length });
        try {
            let current = notice;
            for (const [index, chunk] of notice.pending_chunks.entries()) {
                current = await generateFuturoChunk(base, chunk, lang, apiFetch, abort.signal);
                if (abort.signal.aborted) return;
                setNotice(current);
                setProgress({ done: index + 1, total: notice.pending_chunks.length });
            }
            const refreshed = await fetchFuturoNotice(base, lang, apiFetch, abort.signal);
            if (!abort.signal.aborted) setNotice(refreshed);
        } catch {
            if (!abort.signal.aborted) setGenerationFailed(true);
        } finally {
            if (!abort.signal.aborted) {
                setBusy(false);
                setProgress(null);
            }
        }
    };

    const saveNote = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const text = noteText.trim();
        if (!text) {
            setNoteState('empty');
            return;
        }
        setNoteState('saving');
        try {
            const saved = await addFuturoNote(base, text, apiFetch);
            setNotice(previous => previous ? { ...previous, notes: [...previous.notes, saved] } : previous);
            setNoteText('');
            setNoteState('saved');
        } catch {
            setNoteState('error');
        }
    };

    const sections = notice
        ? FUTURO_NOTICE_SECTIONS.filter(name => notice.sections[name].length > 0)
        : [];

    return <section aria-labelledby="futuro-notice-title" className="space-y-4 rounded-card border border-line bg-surface p-4">
        <div className="space-y-1">
            <h2 id="futuro-notice-title" className="text-lg font-semibold text-ink">{futuroText(lang, 'notice.title')}</h2>
            <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.intro')}</p>
        </div>
        {loading && !notice && <p role="status">{t('common.loading')}</p>}
        {failed && !notice && <Callout variant="danger">
            <p>{futuroText(lang, 'notice.loadError')}</p>
            <Button variant="secondary" onClick={() => void load()}>{t('setup.retry')}</Button>
        </Callout>}
        {notice && <>
            <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.sourceCount', {
                n: notice.source_count,
                done: Math.max(0, notice.total_chunks - notice.pending_chunks.length),
                total: notice.total_chunks,
            })}</p>
            {notice.status === 'empty' && <p>{futuroText(lang, 'notice.empty')}</p>}
            {notice.status === 'missing' && <p>{futuroText(lang, 'notice.missing')}</p>}
            {notice.status === 'stale' && <p role="status" className="text-sm text-warning-ink">{futuroText(lang, 'notice.stale')}</p>}
            {notice.generated_at && <p className="text-xs text-ink-muted">
                <time dateTime={notice.generated_at}>{new Date(notice.generated_at).toLocaleString(lang)}</time>
            </p>}
            {noticeNeedsGeneration(notice) && <Button type="button" disabled={busy} aria-busy={busy} onClick={() => void generate()}>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                {futuroText(lang, notice.status === 'missing' ? 'notice.generate' : 'notice.reanalyse')}
            </Button>}
            {busy && <p role="status" className="text-sm text-link">
                {progress ? futuroText(lang, 'notice.progress', progress) : futuroText(lang, 'notice.generating')}
            </p>}
            {generationFailed && <p role="alert" className="text-sm text-danger">{futuroText(lang, 'notice.unavailable')}</p>}

            {sections.map(name => <section key={name} className="space-y-2 border-t border-line pt-3">
                <h3 className="font-semibold text-ink">{notice.section_titles[name] || futuroText(lang, `notice.section.${name}` as FuturoTextKey)}</h3>
                <ul className="space-y-3">
                    {notice.sections[name].map((item, index) => <li key={index} className="space-y-2">
                        <p className="text-sm text-ink-body">{item.text}</p>
                        {item.evidence.map((source, sourceIndex) => <blockquote key={`${source.id}:${sourceIndex}`} className="border-l-4 border-line-strong pl-3 text-sm italic text-ink-body">
                            «{source.quote}»
                            {(source.author || source.date) && <footer className="mt-1 text-xs not-italic text-ink-muted">
                                {[source.author, source.date ? new Date(source.date).toLocaleDateString(lang) : ''].filter(Boolean).join(' · ')}
                            </footer>}
                        </blockquote>)}
                    </li>)}
                </ul>
            </section>)}
            {sections.length === 0 && notice.status !== 'empty' && <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.noItems')}</p>}

            {notice.conversation_prompts.length > 0 && <section className="space-y-2 border-t border-line pt-3">
                <h3 className="font-semibold text-ink">{futuroText(lang, 'notice.prompts')}</h3>
                <ul className="list-inside list-disc space-y-1 text-sm text-ink-body">
                    {notice.conversation_prompts.map((prompt, index) => <li key={index}>{prompt}</li>)}
                </ul>
            </section>}

            <section className="space-y-3 border-t border-line pt-3">
                <h3 className="font-semibold text-ink">{futuroText(lang, 'notice.notes')}</h3>
                {notice.notes.length === 0 ? <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.noNotes')}</p>
                    : <ul className="space-y-3">{notice.notes.map(note => <li key={note.id} className="space-y-1 border-l-4 border-line-strong pl-3">
                        <p className="text-xs text-ink-muted">
                            {[note.author_username,
                                futuroText(lang, note.author_role === 'teacher' ? 'notice.roleTeacher' : 'notice.roleStudent'),
                                note.created_at ? new Date(note.created_at).toLocaleString(lang) : ''].filter(Boolean).join(' · ')}
                        </p>
                        <p className="whitespace-pre-wrap break-words text-sm text-ink-body">{note.text}</p>
                    </li>)}</ul>}
                <form onSubmit={event => void saveNote(event)} className="space-y-2">
                    <Field label={futuroText(lang, 'notice.notePlaceholder')}>
                        <Textarea value={noteText} maxLength={2000} onChange={event => { setNoteText(event.target.value); setNoteState('idle'); }} />
                    </Field>
                    <Button type="submit" busy={noteState === 'saving'} disabled={!noteText.trim()}>
                        {futuroText(lang, noteState === 'saving' ? 'notice.noteSaving' : 'notice.addNote')}
                    </Button>
                    {noteState === 'error' && <p role="alert" className="text-sm text-danger">{futuroText(lang, 'notice.noteError')}</p>}
                    {noteState === 'empty' && <p role="alert" className="text-sm text-danger">{futuroText(lang, 'notice.noteEmpty')}</p>}
                    {noteState === 'saved' && <p role="status" className="text-sm text-success">{futuroText(lang, 'notice.saved')}</p>}
                </form>
            </section>
        </>}
    </section>;
}
