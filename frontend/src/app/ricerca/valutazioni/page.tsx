'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, ArrowRight, Check, ChevronRight } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { Textarea } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import {
    ABSTAIN_VOTE,
    abstainCase,
    canMark,
    caseState,
    firstOpenCase,
    isSkipped,
    multiChoice,
    nextCaseIndex,
    partitionCaseBlocks,
    scaleVotes,
    setVote,
    singleChoice,
    toggleMulti,
    toggleSingle,
    type CalibrationSummary,
    type EvaluationAnswer,
    type EvaluationScale,
    type EvaluationTask,
    type EvaluationTaskSummary,
} from '@/lib/research-evaluations';
import { cn } from '@/lib/utils';
import { valueColor } from '@/lib/value-scale';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Save = 'idle' | 'saving' | 'saved' | 'error';

// Valutazioni (#1140): docenti, ricercatori e admin giudicano casi presi dalle
// chat simulate. Un caso alla volta, salvataggio automatico di ogni scelta;
// il backend risponde 404 quando le pagine di ricerca sono spente.
export default function ResearchEvaluationsPage() {
    const { lang } = useI18n();
    const text = useCallback((key: ResearchTextKey, values?: Record<string, string | number>) => researchText(lang, key, values), [lang]);
    const [load, setLoad] = useState<Load>('loading');
    const [tasks, setTasks] = useState<EvaluationTaskSummary[]>([]);
    const [task, setTask] = useState<EvaluationTask | null>(null);
    const [index, setIndex] = useState(0);

    const loadTasks = useCallback(async () => {
        setLoad('loading');
        try {
            const res = await apiFetch('/api/research/evaluations');
            if (res.status === 404) return setLoad('unavailable');
            if (!res.ok) return setLoad('error');
            setTasks(await res.json());
            setLoad('ready');
        } catch {
            setLoad('error');
        }
    }, []);

    useEffect(() => {
        // eslint-disable-next-line react-hooks/set-state-in-effect -- first load of the page data
        void loadTasks();
    }, [loadTasks]);

    const openTask = async (id: string) => {
        setLoad('loading');
        try {
            const res = await apiFetch(`/api/research/evaluations/${encodeURIComponent(id)}`);
            if (!res.ok) return setLoad(res.status === 404 ? 'unavailable' : 'error');
            const detail = (await res.json()) as EvaluationTask;
            setTask(detail);
            setIndex(firstOpenCase(detail));
            setLoad('ready');
        } catch {
            setLoad('error');
        }
    };

    const closeTask = () => {
        setTask(null);
        void loadTasks();
    };

    useEffect(() => {
        if (load === 'ready' && !task && window.location.hash === '#chat-utenti') {
            document.getElementById('chat-utenti')?.scrollIntoView();
        }
    }, [load, task]);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader
                    title={task ? task.title : text('evaluations.title')}
                    subtitle={task ? task.description || undefined : text('evaluations.subtitle')}
                    onBack={task ? closeTask : undefined}
                    backLabel={text('evaluations.back')}
                />
                {load === 'loading' && <SkeletonEntryList rows={3} />}
                {load === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {load === 'error' && (
                    <Callout variant="danger">
                        <p>{text('evaluations.loadError')}</p>
                        <Button variant="secondary" size="sm" className="mt-2" onClick={() => (task ? openTask(task.id) : loadTasks())}>
                            {text('evaluations.retry')}
                        </Button>
                    </Callout>
                )}
                {load === 'ready' && !task && (
                    <div className="space-y-6">
                        <section className="space-y-3">
                            <h2 className="text-xl font-semibold text-ink">{text('source.simulated')}</h2>
                            <TaskList tasks={tasks.filter((item) => item.source !== 'user')} text={text} onOpen={openTask} />
                        </section>
                        <section id="chat-utenti" className="space-y-3">
                            <h2 className="text-xl font-semibold text-ink">{text('source.user')}</h2>
                            <TaskList tasks={tasks.filter((item) => item.source === 'user')} text={text} onOpen={openTask} empty="source.noUserCases" />
                        </section>
                    </div>
                )}
                {load === 'ready' && task && (
                    <TaskRunner key={task.id} task={task} setTask={setTask} index={index} setIndex={setIndex} text={text} lang={lang} />
                )}
            </section>
        </div>
    );
}

type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

function TaskList({ tasks, text, onOpen, empty = 'evaluations.empty' }: {
    tasks: EvaluationTaskSummary[];
    text: Text;
    onOpen: (id: string) => void;
    empty?: ResearchTextKey;
}) {
    if (tasks.length === 0) return <Callout>{text(empty)}</Callout>;
    return (
        <ul className="grid gap-4 md:grid-cols-2">
            {tasks.map((item) => (
                <li key={item.id} className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                    <h3 className="text-lg font-semibold text-ink">{item.title}</h3>
                    {item.description && <p className="text-sm text-ink-muted">{item.description}</p>}
                    <div className="mt-auto flex items-center gap-4 pt-2">
                        <span className="text-sm text-ink-muted">{text('evaluations.progress', { done: item.done, total: item.total })}</span>
                        <Button className="ml-auto" variant={item.started ? 'accent' : 'primary'} onClick={() => onOpen(item.id)}>
                            {item.started ? text('evaluations.resume') : text('evaluations.open')}
                        </Button>
                    </div>
                </li>
            ))}
        </ul>
    );
}

function TaskRunner({ task, setTask, index, setIndex, text, lang }: {
    task: EvaluationTask;
    setTask: (task: EvaluationTask) => void;
    index: number;
    setIndex: (index: number) => void;
    text: Text;
    lang: string;
}) {
    const [save, setSave] = useState<Save>('idle');
    // Salvataggi in fila: l'ultima scelta arriva sempre per ultima.
    const queue = useRef<Promise<unknown>>(Promise.resolve());
    const noteTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
    const latest = useRef(task);
    useEffect(() => { latest.current = task; }, [task]);

    const current = task.cases[index];
    const answer = task.answers[current.id];
    const { multi, single, scale } = task.actions;
    const done = task.cases.filter((item) => caseState(task.answers[item.id]) === 'done').length;

    const persist = useCallback((caseId: string, payload: EvaluationAnswer) => {
        setSave('saving');
        queue.current = queue.current.then(async () => {
            try {
                const res = await apiFetch(`/api/research/evaluations/${encodeURIComponent(task.id)}/${encodeURIComponent(caseId)}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                });
                setSave(res.ok ? 'saved' : 'error');
            } catch {
                setSave('error');
            }
        });
    }, [task.id]);

    const update = useCallback((payload: EvaluationAnswer, { debounce = false } = {}) => {
        const caseId = current.id;
        setTask({ ...latest.current, answers: { ...latest.current.answers, [caseId]: payload } });
        if (noteTimer.current) clearTimeout(noteTimer.current);
        if (debounce) {
            setSave('saving');
            noteTimer.current = setTimeout(() => persist(caseId, payload), 600);
        } else {
            persist(caseId, payload);
        }
    }, [current.id, persist, setTask]);

    const flushNote = () => {
        if (!noteTimer.current) return;
        clearTimeout(noteTimer.current);
        noteTimer.current = null;
        persist(current.id, latest.current.answers[current.id] ?? {});
    };

    const go = useCallback((target: number) => {
        if (target < 0 || target >= task.cases.length) return;
        if (noteTimer.current) {
            clearTimeout(noteTimer.current);
            noteTimer.current = null;
            persist(current.id, latest.current.answers[current.id] ?? {});
        }
        setIndex(target);
    }, [current.id, persist, setIndex, task.cases.length]);

    const markAndNext = () => {
        const marked = { ...answer, done: true };
        update(marked);
        const next = { ...task, answers: { ...task.answers, [current.id]: marked } };
        setIndex(nextCaseIndex(next, index));
    };

    const abstainAndNext = () => {
        const skipped = abstainCase(task, answer);
        update(skipped);
        const next = { ...task, answers: { ...task.answers, [current.id]: skipped } };
        setIndex(nextCaseIndex(next, index));
    };

    // Frecce della tastiera fuori dai campi di testo.
    useEffect(() => {
        const onKey = (event: KeyboardEvent) => {
            const target = event.target as HTMLElement | null;
            if (target?.closest('textarea, input, select, [contenteditable="true"]')) return;
            if (event.key === 'ArrowLeft') go(index - 1);
            if (event.key === 'ArrowRight') go(index + 1);
        };
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [go, index]);

    const dropped = multiChoice(answer, multi);
    const best = singleChoice(answer, single);
    const soloAction = !!multi !== !!single ? (single ?? multi) : null;
    const choiceLabelId = `choice-${task.id}-${current.id}`;
    const note = typeof answer?.note === 'string' ? answer.note : '';
    const allDone = done === task.cases.length;
    const markable = canMark(task, answer);
    const { profileBlocks, contextBlocks, exchangeBlocks } = partitionCaseBlocks(current.blocks);
    const [calibration, setCalibration] = useState<CalibrationSummary | null>(null);

    useEffect(() => {
        if (!allDone || !task.actions.scale || task.source === 'user') {
            // eslint-disable-next-line react-hooks/set-state-in-effect -- clear calibration when task incomplete
            setCalibration(null);
            return;
        }
        let alive = true;
        apiFetch(`/api/research/evaluations/${encodeURIComponent(task.id)}/calibration`)
            .then(async (res) => {
                if (alive && res.ok) setCalibration(await res.json());
            })
            .catch(() => {});
        return () => { alive = false; };
    }, [allDone, task.actions.scale, task.id, task.source]);

    return (
        <div className="space-y-4">
            <nav aria-label={text('evaluations.cases')} className="flex flex-wrap items-center gap-2">
                <Button variant="secondary" size="sm" onClick={() => go(index - 1)} disabled={index === 0} aria-label={text('evaluations.previous')}>
                    <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                </Button>
                <ol className="flex flex-wrap items-center gap-1">
                    {task.cases.map((item, n) => {
                        const skipped = isSkipped(task.answers[item.id]);
                        const state = caseState(task.answers[item.id]);
                        const stateLabel = skipped ? text('evaluations.state.skipped') : text(`evaluations.state.${state}`);
                        return (
                            <li key={item.id}>
                                <button
                                    type="button"
                                    onClick={() => go(n)}
                                    aria-current={n === index ? 'step' : undefined}
                                    aria-label={text('evaluations.caseDot', { n: n + 1, state: stateLabel })}
                                    title={item.id}
                                    className="flex h-control w-7 items-center justify-center"
                                >
                                    <span className={cn(
                                        'block h-3 w-3 rounded-full border-2',
                                        skipped ? 'border-ink-muted bg-surface-sunken'
                                            : state === 'done' ? 'border-indigo-600 bg-indigo-600'
                                                : state === 'draft' ? 'border-indigo-600 bg-indigo-100'
                                                    : 'border-line-strong bg-surface',
                                        n === index && 'ring-2 ring-ochre-500 ring-offset-2',
                                    )} />
                                </button>
                            </li>
                        );
                    })}
                </ol>
                <Button variant="secondary" size="sm" onClick={() => go(index + 1)} disabled={index === task.cases.length - 1} aria-label={text('evaluations.next')}>
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
                <span className="ml-auto text-sm text-ink-muted">
                    {text('evaluations.case', { n: index + 1, total: task.cases.length })} · {text('evaluations.progress', { done, total: task.cases.length })}
                </span>
            </nav>

            {allDone && <Callout variant="success">{text('evaluations.allDone')}</Callout>}
            {!allDone && scale && task.source !== 'user' && (
                <p className="text-xs text-ink-muted">{text('evaluations.calibration.locked', { done, total: task.cases.length })}</p>
            )}
            {allDone && calibration?.available && (
                <CalibrationPanel calibration={calibration} task={task} onJumpCase={go} text={text} />
            )}

            <div className="grid gap-4 lg:grid-cols-12">
                <article aria-label={text('evaluations.context')} className="space-y-4 rounded-card border border-line bg-surface p-4 shadow-card lg:col-span-7">
                    {Object.keys(current.meta).length > 0 && (
                        <dl className="flex flex-wrap gap-2 text-xs">
                            {Object.entries(current.meta).map(([key, value]) => (
                                <div key={key} className="rounded-control border border-line bg-surface-raised px-2 py-1">
                                    <dt className="inline font-semibold text-ink-muted">{key}: </dt>
                                    <dd className="inline text-ink-body">{String(value ?? '')}</dd>
                                </div>
                            ))}
                        </dl>
                    )}
                    {(current.notebook?.length ?? 0) > 0 && (
                        <section className="space-y-1.5 rounded-control border border-line bg-surface-raised p-3 text-xs">
                            <h3 className="font-semibold text-ink">{text('evaluations.notebookTitle')}</h3>
                            <dl className="grid gap-x-3 gap-y-1 sm:grid-cols-2">
                                {current.notebook!.map((field) => (
                                    <div key={field.label}>
                                        <dt className="inline font-semibold text-ink-muted">{field.label}: </dt>
                                        <dd className="inline text-ink-body">{field.value}</dd>
                                    </div>
                                ))}
                            </dl>
                        </section>
                    )}
                    {profileBlocks.length > 0 ? (
                        profileBlocks.map((block, n) => (
                            <details key={n} open className="group rounded-control border border-line bg-surface-raised p-3 text-sm">
                                <summary className="flex cursor-pointer list-none items-center gap-1.5 font-semibold text-ink">
                                    <ChevronRight className="h-4 w-4 shrink-0 text-ink-muted transition-transform group-open:rotate-90" aria-hidden="true" />
                                    {block.label}
                                </summary>
                                <div className="mt-2">
                                    {block.markdown
                                        ? <ChatMarkdown content={block.text} locale={lang} errorMessage={text('evaluations.loadError')} />
                                        : <p className="whitespace-pre-wrap text-sm text-ink-body">{block.text}</p>}
                                </div>
                            </details>
                        ))
                    ) : (current.profile?.length ?? 0) > 0 && (
                        <details className="group rounded-control border border-line bg-surface-raised p-3 text-xs">
                            <summary className="flex cursor-pointer list-none items-center gap-1.5 font-semibold text-ink">
                                <ChevronRight className="h-4 w-4 shrink-0 text-ink-muted transition-transform group-open:rotate-90" aria-hidden="true" />
                                {text('evaluations.profileTitle')}
                            </summary>
                            <ul className="mt-2 grid gap-x-3 gap-y-1 sm:grid-cols-2">
                                {current.profile!.map((factor) => (
                                    <li key={factor.code || factor.name} className="text-ink-body">
                                        <span className="font-semibold">{factor.name}</span>: {factor.score}/{factor.max_score}
                                        {factor.band && <span className="text-ink-muted"> · {factor.band}</span>}
                                        {factor.inverted && <span className="text-ink-muted"> · {text('evaluations.profileInverted')}</span>}
                                    </li>
                                ))}
                            </ul>
                        </details>
                    )}
                    {(current.history?.length ?? 0) > 0 && (
                        <details className="group rounded-control border border-line bg-surface-sunken p-3 text-sm">
                            <summary className="flex cursor-pointer list-none items-center gap-1.5 text-xs font-semibold text-ink">
                                <ChevronRight className="h-4 w-4 shrink-0 text-ink-muted transition-transform group-open:rotate-90" aria-hidden="true" />
                                {text('evaluations.historyToggle', { n: current.history!.length })}
                            </summary>
                            <div className="mt-3 max-h-96 space-y-3 overflow-y-auto pr-1">
                                {current.history!.map((turn) => (
                                    <div key={turn.n} className="space-y-1 border-b border-line pb-2.5 last:border-b-0 last:pb-0">
                                        <p className="flex flex-wrap items-center gap-2 text-xs">
                                            <strong className="text-ink">
                                                {turn.role === 'assistant' ? text('evaluations.historyCounselor') : text('evaluations.historyStudent')}
                                            </strong>
                                            {turn.step && <span className="rounded-control bg-surface px-1.5 py-0.5 text-ink-muted">{turn.step}</span>}
                                        </p>
                                        {turn.role === 'assistant'
                                            ? <ChatMarkdown content={turn.text} locale={lang} errorMessage={text('evaluations.loadError')} />
                                            : <p className="whitespace-pre-wrap text-sm text-ink-body">{turn.text}</p>}
                                    </div>
                                ))}
                            </div>
                        </details>
                    )}
                    {contextBlocks.length > 0 && (
                        <div className="space-y-3 rounded-control border border-line bg-surface-sunken p-3">
                            <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('evaluations.immediateContext')}</p>
                            {contextBlocks.map((block, n) => (
                                <section key={n} className="space-y-1">
                                    {block.label && <h3 className="text-sm font-semibold text-ink">{block.label}</h3>}
                                    {block.markdown
                                        ? <ChatMarkdown content={block.text} locale={lang} errorMessage={text('evaluations.loadError')} />
                                        : <p className="whitespace-pre-wrap text-sm text-ink-body">{block.text}</p>}
                                </section>
                            ))}
                        </div>
                    )}
                    {exchangeBlocks.length > 0 && (
                        <div className="space-y-3 rounded-control border-2 border-brand/40 bg-surface p-3.5">
                            <p className="text-xs font-semibold uppercase tracking-wide text-link">{text('evaluations.targetExchange')}</p>
                            {exchangeBlocks.map((block, n) => (
                                <section key={n} className="space-y-1">
                                    {block.label && <h3 className="text-sm font-semibold text-ink">{block.label}</h3>}
                                    {block.markdown
                                        ? <ChatMarkdown content={block.text} locale={lang} errorMessage={text('evaluations.loadError')} />
                                        : <p className="whitespace-pre-wrap text-sm text-ink-body">{block.text}</p>}
                                </section>
                            ))}
                        </div>
                    )}
                </article>

                <section aria-label={text(scale ? 'evaluations.rate' : 'evaluations.items')} className="space-y-4 rounded-card border border-line bg-surface p-4 shadow-card lg:col-span-5">
                    {isSkipped(answer) && <Callout>{text('evaluations.skippedNotice')}</Callout>}
                    {scale && (
                        <ScaleQuestions scale={scale} votes={scaleVotes(answer, scale)} text={text}
                            onVote={(criterion, vote) => update(setVote(task, answer, criterion, vote))} />
                    )}
                    {current.items.length > 0 && soloAction && (
                            // Una sola azione: la domanda è l'intestazione, le voci sono le scelte.
                            <div className="space-y-2">
                                <p id={choiceLabelId} className="text-sm font-semibold text-ink">{soloAction.label}</p>
                                <div role={single ? 'radiogroup' : 'group'} aria-labelledby={choiceLabelId} className="space-y-2">
                                    {current.items.map((item) => {
                                        const checked = single ? best === item : dropped.includes(item);
                                        return (
                                            <button
                                                key={item}
                                                type="button"
                                                role={single ? 'radio' : 'checkbox'}
                                                aria-checked={checked}
                                                onClick={() => update(single ? toggleSingle(task, answer, item) : toggleMulti(task, answer, item))}
                                                className={cn(
                                                    'flex min-h-control w-full items-center gap-2 rounded-control border p-2 text-left text-sm text-ink-body',
                                                    checked ? 'border-ochre-500 bg-ochre-50 font-semibold text-ink' : 'border-line hover:bg-surface-raised',
                                                )}
                                            >
                                                <span aria-hidden="true" className={cn(
                                                    'flex h-4 w-4 shrink-0 items-center justify-center border-2',
                                                    single ? 'rounded-full' : 'rounded-sm',
                                                    checked ? 'border-ochre-500 bg-ochre-500 text-white' : 'border-line-strong bg-surface',
                                                )}>
                                                    {checked && <Check className="h-3 w-3" />}
                                                </span>
                                                {item}
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>
                    )}
                    {current.items.length > 0 && !!multi === !!single && <ul className="space-y-2">
                        {current.items.map((item) => {
                            const isDropped = dropped.includes(item);
                            const isBest = best === item;
                            return (
                                <li key={item} className={cn(
                                    'space-y-2 rounded-control border p-2',
                                    isBest ? 'border-ochre-500 bg-ochre-50' : 'border-line',
                                )}>
                                    <p className={cn('text-sm', isDropped ? 'text-ink-muted line-through' : 'text-ink-body')}>{item}</p>
                                    <div className="flex flex-wrap gap-2">
                                        {multi && (
                                            <Button size="sm" variant={isDropped ? 'primary' : 'secondary'} aria-pressed={isDropped}
                                                onClick={() => update(toggleMulti(task, answer, item))}>
                                                {multi.label}
                                            </Button>
                                        )}
                                        {single && (
                                            <Button size="sm" variant={isBest ? 'accent' : 'secondary'} aria-pressed={isBest}
                                                onClick={() => update(toggleSingle(task, answer, item))}>
                                                {single.label}
                                            </Button>
                                        )}
                                    </div>
                                </li>
                            );
                        })}
                    </ul>}
                    {task.note && (
                        <label className="block space-y-1">
                            <span className="text-sm font-semibold text-ink">{text('evaluations.note')}</span>
                            <Textarea
                                value={note}
                                maxLength={4000}
                                rows={3}
                                onChange={(event) => update({ ...answer, note: event.target.value }, { debounce: true })}
                                onBlur={flushNote}
                            />
                        </label>
                    )}
                    <div className="flex flex-wrap items-center gap-2">
                        <Button variant="accent" onClick={markAndNext} disabled={!markable}>
                            <Check className="h-4 w-4" aria-hidden="true" />
                            {text('evaluations.markNext')}
                        </Button>
                        <Button variant="secondary" onClick={abstainAndNext}>
                            {text('evaluations.abstainCaseNext')}
                        </Button>
                        <span role="status" className={cn('text-sm', save === 'error' ? 'text-red-700' : 'text-ink-muted')}>
                            {save === 'saving' && text('evaluations.saving')}
                            {save === 'saved' && text('evaluations.saved')}
                            {save === 'error' && text('evaluations.saveError')}
                        </span>
                        {!markable && <p className="w-full text-xs text-ink-muted">{text('evaluations.needVotes')}</p>}
                    </div>
                </section>
            </div>
        </div>
    );
}

// Pannello di accordo umani <-> giudice e inter-rater: visibile solo quando l'utente ha completato tutti i casi.
function CalibrationPanel({ calibration, task, onJumpCase, text }: {
    calibration: CalibrationSummary;
    task: EvaluationTask;
    onJumpCase: (index: number) => void;
    text: Text;
}) {
    const pct = (v: number | null) => (typeof v === 'number' ? `${Math.round(v * 100)}%` : '–');
    const caseIndexById = new Map(task.cases.map((c, idx) => [c.id, idx]));
    const statusFor = (agree: number | null): { labelKey: ResearchTextKey } => {
        if (agree === null) return { labelKey: 'evaluations.calibration.pending' };
        if (agree >= 0.8) return { labelKey: 'evaluations.calibration.ok' };
        if (agree >= 0.65) return { labelKey: 'evaluations.calibration.border' };
        return { labelKey: 'evaluations.calibration.rework' };
    };
    const criteria = calibration.criteria ?? [];
    const disagreements = calibration.disagreements ?? [];
    return (
        <section className="space-y-4 rounded-card border border-line bg-surface p-4 shadow-card">
            <div className="space-y-1">
                <h2 className="text-base font-semibold text-ink">{text('evaluations.calibration.title')}</h2>
                <p className="text-xs text-ink-muted">
                    {text('evaluations.calibration.evaluators', { n: calibration.evaluators ?? 1, judge: calibration.judge_model ?? '–' })}
                </p>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text('evaluations.calibration.criterion')}</th>
                            <th scope="col" className="border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted">{text('evaluations.calibration.interRater')}</th>
                            <th scope="col" className="border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted">{text('evaluations.calibration.judge')}</th>
                            <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text('evaluations.calibration.status')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {criteria.map((c) => {
                            const status = statusFor(c.judge_agreement);
                            return (
                                <tr key={c.key}>
                                    <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">{c.label}</th>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums">
                                        {c.inter_rater_pairs > 0 ? `${pct(c.inter_rater_exact)} (${pct(c.inter_rater_close)})` : '–'}
                                    </td>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums"
                                        style={typeof c.judge_agreement === 'number' ? { background: valueColor(c.judge_agreement * 100, { min: 50, max: 90 }) } : undefined}>
                                        {c.judge_cases > 0 ? `${pct(c.judge_agreement)} (${c.judge_cases})` : '–'}
                                    </td>
                                    <td className="border-b border-line px-3 py-2 text-xs font-semibold text-ink">{text(status.labelKey)}</td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
            {disagreements.length > 0 && (
                <details className="rounded-control border border-line bg-surface-raised p-3 text-sm">
                    <summary className="cursor-pointer font-semibold text-ink">
                        {text('evaluations.calibration.disagreements', { n: disagreements.length })}
                    </summary>
                    <ul className="mt-2 space-y-2">
                        {disagreements.map((d, idx) => {
                            const targetIdx = caseIndexById.get(d.case_id);
                            return (
                                <li key={`${d.case_id}-${d.criterion}-${idx}`} className="flex flex-wrap items-center gap-2 border-b border-line pb-2 text-xs last:border-b-0 last:pb-0">
                                    <strong className="tabular-nums text-ink">{d.case_id}</strong>
                                    <span className="text-ink-body">{d.criterion_label}</span>
                                    <span className="rounded-control bg-surface px-1.5 py-0.5 text-ink-muted">
                                        {text('evaluations.calibration.human')}: {d.human_label} · {text('evaluations.calibration.judgeCol')}: {d.judge_label}
                                    </span>
                                    <span className="ml-auto flex items-center gap-2">
                                        {typeof targetIdx === 'number' && (
                                            <Button size="sm" variant="ghost" onClick={() => onJumpCase(targetIdx)}>{text('evaluations.calibration.jump')}</Button>
                                        )}
                                        {d.folder && d.file && (
                                            <Link href={`/ricerca/chat?folder=${encodeURIComponent(d.folder)}&file=${encodeURIComponent(d.file)}${typeof d.turn === 'number' ? `&turn=${d.turn}` : ''}`}
                                                className="font-semibold text-link hover:underline">
                                                {text('evaluations.calibration.openChat')}
                                            </Link>
                                        )}
                                    </span>
                                </li>
                            );
                        })}
                    </ul>
                </details>
            )}
        </section>
    );
}

// Un voto per criterio, da 1 a `points`: gruppo di pulsanti radio con le etichette della scala.
function ScaleQuestions({ scale, votes, onVote, text }: {
    scale: EvaluationScale;
    votes: Record<string, number>;
    onVote: (criterion: string, vote: number) => void;
    text: Text;
}) {
    const points = Array.from({ length: scale.points }, (_, n) => n + 1);
    return (
        <div className="space-y-4">
            {scale.labels.length === scale.points && (
                <p className="text-xs text-ink-muted">{points.map((n) => `${n} = ${scale.labels[n - 1]}`).join(' · ')}</p>
            )}
            {scale.criteria.map((criterion) => (
                <fieldset key={criterion.key} className="space-y-1.5">
                    <legend className="text-sm font-semibold text-ink">{criterion.label}</legend>
                    {criterion.help && <p className="text-xs text-ink-muted">{criterion.help}</p>}
                    <div role="radiogroup" aria-label={criterion.label} className="space-y-1.5">
                        <div className="grid gap-1" style={{ gridTemplateColumns: `repeat(${scale.points}, minmax(0, 1fr))` }}>
                            {points.map((n) => {
                                const chosen = votes[criterion.key] === n;
                                const label = scale.labels[n - 1];
                                return (
                                    <button
                                        key={n}
                                        type="button"
                                        role="radio"
                                        aria-checked={chosen}
                                        aria-label={text('evaluations.vote', { n, points: scale.points, label: label ?? '' })}
                                        onClick={() => onVote(criterion.key, n)}
                                        className={cn(
                                            'flex min-h-control flex-col items-center justify-center rounded-control border px-1 py-1 text-sm font-semibold tabular-nums transition-colors',
                                            chosen ? 'border-brand bg-brand text-ink-on-brand' : 'border-line bg-surface text-ink-body hover:border-line-strong',
                                        )}
                                    >
                                        {n}
                                        {label && <span className={cn('hidden text-[11px] font-normal leading-tight sm:block', chosen ? 'text-ink-on-brand' : 'text-ink-muted')}>{label}</span>}
                                    </button>
                                );
                            })}
                        </div>
                        <button
                            type="button"
                            role="radio"
                            aria-checked={votes[criterion.key] === ABSTAIN_VOTE}
                            onClick={() => onVote(criterion.key, ABSTAIN_VOTE)}
                            className={cn(
                                'inline-flex min-h-8 items-center rounded-control border px-3 py-1 text-xs font-semibold transition-colors',
                                votes[criterion.key] === ABSTAIN_VOTE ? 'border-line-strong bg-surface-raised text-ink' : 'border-line bg-surface text-ink-muted hover:border-line-strong hover:text-ink-body',
                            )}
                        >
                            {text('evaluations.abstain')}
                        </button>
                    </div>
                </fieldset>
            ))}
        </div>
    );
}
