'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { ClipboardCheck, FileText, GitCompare, MessageSquare, Trophy, type LucideIcon } from 'lucide-react';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { StateBadge } from '@/components/research/ChangeVerdict';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import type { EvaluationTaskSummary } from '@/lib/research-evaluations';
import { baseline, changeState, type Experiments } from '@/lib/research-experiments';
import {
    ABSOLUTE_DOMAIN,
    ALL_GIRI,
    FEW_CHATS,
    defaultGiro,
    discardedInGiro,
    giroProgress,
    giroRows,
    percent,
    shortName,
    tiedLeaders,
    type Leaderboard,
} from '@/lib/research-leaderboard';
import { valueColor } from '@/lib/value-scale';

type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const SECTIONS: { href: string; icon: LucideIcon; title: ResearchTextKey; body: ResearchTextKey }[] = [
    { href: '/ricerca/classifica', icon: Trophy, title: 'leaderboard.title', body: 'home.leaderboard' },
    { href: '/ricerca/modifiche', icon: GitCompare, title: 'experiments.title', body: 'home.experiments' },
    { href: '/ricerca/chat', icon: MessageSquare, title: 'chats.title', body: 'home.chats' },
    { href: '/ricerca/valutazioni', icon: ClipboardCheck, title: 'evaluations.title', body: 'home.evaluations' },
    { href: '/ricerca/documentazione', icon: FileText, title: 'docs.title', body: 'home.docs' },
];

// Cruscotto «Ricerca»: stato live della coda, miglior configurazione, ultime modifiche e valutazioni umane.
export default function ResearchHomePage() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const [source, setSource] = useState<'simulated' | 'user'>('simulated');
    const [loading, setLoading] = useState(true);
    const [unavailable, setUnavailable] = useState(false);
    const [lb, setLb] = useState<Leaderboard | null>(null);
    const [exp, setExp] = useState<Experiments | null>(null);
    const [evals, setEvals] = useState<EvaluationTaskSummary[] | null>(null);

    useEffect(() => {
        let active = true;
        Promise.all([
            apiFetch('/api/research/leaderboard'),
            apiFetch('/api/research/experiments'),
            apiFetch('/api/research/evaluations'),
        ]).then(async ([rLb, rExp, rEval]) => {
            if (!active) return;
            if (rLb.status === 404 && rExp.status === 404 && rEval.status === 404) {
                setUnavailable(true);
                setLoading(false);
                return;
            }
            if (rLb.ok) setLb(await rLb.json());
            if (rExp.ok) setExp(await rExp.json());
            if (rEval.ok) setEvals(await rEval.json());
            setLoading(false);
        }).catch(() => {
            if (active) setLoading(false);
        });
        return () => { active = false; };
    }, []);

    const activeGiroId = useMemo(() => defaultGiro(lb), [lb]);
    const activeGiro = useMemo(() => lb?.giri?.find((g) => g.id === activeGiroId), [lb, activeGiroId]);
    const progress = useMemo(() => giroProgress(activeGiro), [activeGiro]);
    const discarded = useMemo(() => discardedInGiro(activeGiro), [activeGiro]);
    const activeRows = useMemo(
        () => (lb?.rows ? giroRows(lb.rows, activeGiroId === ALL_GIRI ? ALL_GIRI : activeGiroId) : []),
        [lb, activeGiroId],
    );
    const leaderState = useMemo(() => tiedLeaders(activeRows), [activeRows]);
    const expSummary = useMemo(() => (exp?.changes ? baseline(exp.changes) : null), [exp]);
    const evalTotals = useMemo(() => {
        if (!evals) return null;
        const matching = evals.filter((item) => (item.source ?? 'simulated') === source);
        return {
            tasks: matching.length,
            done: matching.reduce((acc, item) => acc + item.done, 0),
            total: matching.reduce((acc, item) => acc + item.total, 0),
            nextTask: matching.find((item) => item.done < item.total) ?? null,
        };
    }, [evals, source]);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('home.title')} subtitle={text('home.subtitle')} />
                <fieldset className="flex flex-wrap gap-4 rounded-card border border-line bg-surface px-4 py-3 text-sm text-ink">
                    <legend className="px-1 text-sm font-semibold">{text('source.legend')}</legend>
                    {(['simulated', 'user'] as const).map((value) => (
                        <label key={value} className="flex cursor-pointer items-center gap-2">
                            <input type="radio" name="research-chat-source" checked={source === value} onChange={() => setSource(value)} />
                            {text(value === 'simulated' ? 'source.simulated' : 'source.user')}
                        </label>
                    ))}
                </fieldset>
                {loading && <SkeletonEntryList rows={2} />}
                {unavailable && <Callout>{text('evaluations.unavailable')}</Callout>}
                {!loading && !unavailable && source === 'simulated' && (
                    <div className="grid gap-4 md:grid-cols-2">
                        <article className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                            <h2 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('home.dash.queue')}</h2>
                            {activeGiro ? (
                                <>
                                    <p className="text-base font-semibold text-ink">
                                        {activeGiro.titolo}{activeGiro.data ? ` · ${activeGiro.data}` : ''}
                                    </p>
                                    {progress.planned > 0 && (
                                        <div className="space-y-1">
                                            <div className="h-2.5 overflow-hidden rounded-full bg-surface-sunken" role="progressbar"
                                                aria-label={text('leaderboard.giro.progress')} aria-valuemin={0} aria-valuemax={progress.planned} aria-valuenow={progress.done}>
                                                <div className="h-full rounded-full bg-brand" style={{ width: `${Math.round((progress.done / progress.planned) * 100)}%` }} />
                                            </div>
                                            <p className="text-xs tabular-nums text-ink-muted">
                                                {text('leaderboard.giro.done', { done: progress.done, planned: progress.planned })}
                                            </p>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <p className="text-sm text-ink-muted">{text('leaderboard.missing')}</p>
                            )}
                            {exp?.running_block && (
                                <p className="text-sm text-ink-body">{text('home.dash.running', { id: exp.running_block.id })}</p>
                            )}
                            {!exp?.running_block && exp?.last_block && (
                                <p className="text-sm text-ink-body">{text('home.dash.last', { id: exp.last_block.id })}</p>
                            )}
                            {typeof exp?.queued_blocks === 'number' && exp.queued_blocks > 0 && (
                                <p className="text-xs text-ink-muted">
                                    {text('home.dash.eta', {
                                        n: exp.queued_blocks,
                                        hours: ((exp.queued_blocks * (exp.minutes_per_block ?? 10)) / 60).toFixed(1),
                                    })}
                                </p>
                            )}
                            {discarded.length > 0 && (
                                <p className="text-xs text-ink-muted">{text('home.dash.discarded', { n: discarded.length })}</p>
                            )}
                            <Link href="/ricerca/classifica" className="mt-auto pt-1 text-sm font-semibold text-link hover:underline">
                                {text('leaderboard.title')} →
                            </Link>
                        </article>

                        <article className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                            <div className="flex flex-wrap items-center gap-2">
                                <h2 className="min-w-0 flex-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                                    {text('home.dash.best', { giro: activeGiro?.titolo ?? '–' })}
                                </h2>
                                {leaderState.provisional && (
                                    <span className="rounded-control bg-surface-sunken px-2 py-0.5 text-xs text-ink-muted">
                                        {text('home.dash.provisional', { n: FEW_CHATS })}
                                    </span>
                                )}
                            </div>
                            {leaderState.leaders.length === 0 ? (
                                <p className="text-sm text-ink-muted">{text('leaderboard.giro.none', { n: FEW_CHATS, limit: '20%' })}</p>
                            ) : (
                                <>
                                    <p className="text-base font-semibold text-ink">
                                        {leaderState.leaders.length > 1
                                            ? text('home.dash.tied', { names: leaderState.leaders.map(shortName).join(' · ') })
                                            : shortName(leaderState.leaders[0])}
                                    </p>
                                    {typeof leaderState.leaders[0].assoluto === 'number' && (
                                        <div className="flex items-center gap-3">
                                            <span className="rounded-control px-2.5 py-1 text-sm font-semibold tabular-nums text-ink"
                                                style={{ background: valueColor(leaderState.leaders[0].assoluto, ABSOLUTE_DOMAIN) }}>
                                                {(leaderState.leaders[0].assoluto).toFixed(1)}
                                            </span>
                                            <span className="text-sm text-ink-body">
                                                {text('home.dash.score', {
                                                    score: leaderState.leaders[0].assoluto.toFixed(1),
                                                    grave: percent(leaderState.leaders[0].rotte_grave, 1),
                                                })}
                                            </span>
                                        </div>
                                    )}
                                </>
                            )}
                            <Link href="/ricerca/classifica" className="mt-auto pt-1 text-sm font-semibold text-link hover:underline">
                                {text('leaderboard.matrix')} →
                            </Link>
                        </article>

                        <article className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                            <h2 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('home.dash.changes')}</h2>
                            {expSummary ? (
                                <>
                                    <p className="text-sm text-ink-body">
                                        {text('home.dash.promoted', { promoted: expSummary.promoted.length, trial: expSummary.trial.length })}
                                    </p>
                                    {exp?.changes[0] && (
                                        <div className="flex flex-wrap items-center gap-2 text-sm">
                                            <StateBadge state={changeState(exp.changes[0])} text={text} />
                                            <span className="min-w-0 flex-1 truncate font-medium text-ink">
                                                {text('home.dash.latest', { title: exp.changes[0].titolo })}
                                            </span>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <p className="text-sm text-ink-muted">{text('experiments.missing')}</p>
                            )}
                            <Link href="/ricerca/modifiche" className="mt-auto pt-1 text-sm font-semibold text-link hover:underline">
                                {text('experiments.title')} →
                            </Link>
                        </article>

                        <article className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                            <h2 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('home.dash.evaluations')}</h2>
                            {evalTotals ? (
                                <>
                                    <p className="text-sm text-ink-body">
                                        {text('home.dash.evalProgress', { done: evalTotals.done, total: evalTotals.total, tasks: evalTotals.tasks })}
                                    </p>
                                    <p className="text-xs text-ink-muted">
                                        {evalTotals.nextTask ? text('home.dash.evalResume') : text('home.dash.evalDone')}
                                    </p>
                                </>
                            ) : (
                                <p className="text-sm text-ink-muted">{text('evaluations.empty')}</p>
                            )}
                            <Link href="/ricerca/valutazioni" className="mt-auto pt-1 text-sm font-semibold text-link hover:underline">
                                {text('evaluations.title')} →
                            </Link>
                        </article>
                    </div>
                )}

                {!loading && !unavailable && source === 'user' && (
                    <article className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
                        <h2 className="text-lg font-semibold text-ink">{text('source.user')}</h2>
                        <p className="text-sm text-ink-body">
                            {evalTotals?.tasks
                                ? text('home.dash.evalProgress', { done: evalTotals.done, total: evalTotals.total, tasks: evalTotals.tasks })
                                : text('source.noUserCases')}
                        </p>
                        <div className="flex flex-wrap gap-4 text-sm font-semibold text-link">
                            <Link href="/ricerca/valutazioni#chat-utenti" className="hover:underline">{text('evaluations.title')} →</Link>
                            <Link href="/ricerca/classifica/utenti" className="hover:underline">{text('leaderboard.title')} →</Link>
                        </div>
                    </article>
                )}
                {source === 'simulated' && <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
                    {SECTIONS.map(({ href, icon: Icon, title, body }) => (
                        <li key={href}>
                            <Link href={href} className="flex h-full flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card transition-colors hover:border-brand">
                                <Icon className="h-6 w-6 text-link" aria-hidden="true" />
                                <h2 className="text-lg font-semibold text-ink">{text(title)}</h2>
                                <p className="text-sm text-ink-muted">{text(body)}</p>
                                <span className="mt-auto pt-2 text-sm font-semibold text-link">{text('home.open')} →</span>
                            </Link>
                        </li>
                    ))}
                </ul>}
            </section>
        </div>
    );
}
