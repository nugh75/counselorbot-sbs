'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { ClipboardCheck, FileText, GitCompare, MessageSquare, MessagesSquare, Trophy, type LucideIcon } from 'lucide-react';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { EndEstimateLine, Recomputed, StateBadge } from '@/components/research/ChangeVerdict';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import type { EvaluationTaskSummary } from '@/lib/research-evaluations';
import { changeHref, changeState, todaySummary, type Change, type Experiments } from '@/lib/research-experiments';
import {
    ABSOLUTE_DOMAIN,
    ALL_GIRI,
    FEW_CHATS,
    defaultGiro,
    giroRows,
    percent,
    shortName,
    tiedLeaders,
    type Leaderboard,
} from '@/lib/research-leaderboard';
import { valueColor } from '@/lib/value-scale';

type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const SECTIONS: { href: string; icon: LucideIcon; title: ResearchTextKey; body: ResearchTextKey }[] = [
    { href: '/ricerca/modifiche', icon: GitCompare, title: 'experiments.title', body: 'home.experiments' },
    { href: '/ricerca/classifica', icon: Trophy, title: 'leaderboard.title', body: 'home.leaderboard' },
    { href: '/ricerca/chat', icon: MessageSquare, title: 'chats.title', body: 'home.chats' },
    { href: '/ricerca/valutazioni', icon: ClipboardCheck, title: 'evaluations.title', body: 'home.evaluations' },
    { href: '/ricerca/documentazione', icon: FileText, title: 'docs.title', body: 'home.docs' },
    { href: '/ricerca/prova', icon: MessagesSquare, title: 'playground.title', body: 'home.playground' },
];

// Giorno della decisione (AAAA-MM-GG) come giorno/mese nella lingua della pagina.
function shortDay(day: string | null | undefined, locale: string): string {
    const match = day?.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (!match) return '';
    return new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3])).toLocaleDateString(locale, { day: '2-digit', month: '2-digit' });
}

const CARD = 'flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card';
const CARD_TITLE = 'text-xs font-semibold uppercase tracking-wide text-ink-muted';

// Una modifica in misura: blocchi fatti sul totale, senza verdetto (la misura non è finita).
function MeasuringRow({ change, text }: { change: Change; text: Text }) {
    const done = change.blocchi_fatti ?? 0;
    const total = change.blocchi_totali ?? 0;
    return (
        <div className="space-y-1">
            <div className="flex flex-wrap items-baseline gap-2">
                <Link href={changeHref(change.id)} className="min-w-0 flex-1 text-base font-semibold text-ink hover:underline">{change.titolo}</Link>
                {total > 0 && <span className="text-sm tabular-nums text-ink-body">{text('experiments.progress.blocks', { done, total })}</span>}
            </div>
            {total > 0 && (
                <div className="h-2.5 overflow-hidden rounded-full bg-surface-sunken" role="progressbar"
                    aria-label={change.titolo} aria-valuemin={0} aria-valuemax={total} aria-valuenow={done}>
                    <div className="h-full rounded-full bg-brand" style={{ width: `${Math.round((done / total) * 100)}%` }} />
                </div>
            )}
        </div>
    );
}

// Home «Oggi» (docs/proposte/riordino-test.md §3): che cosa gira, quando finisce, che cosa aspetta
// una decisione, le ultime decisioni, il modello di riferimento e le valutazioni aperte.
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
    const activeRows = useMemo(
        () => (lb?.rows ? giroRows(lb.rows, activeGiroId === ALL_GIRI ? ALL_GIRI : activeGiroId) : []),
        [lb, activeGiroId],
    );
    const leaderState = useMemo(() => tiedLeaders(activeRows), [activeRows]);
    const today = useMemo(() => todaySummary(exp?.changes ?? []), [exp]);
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
                        <article className={`${CARD} md:col-span-2`}>
                            <h2 className={CARD_TITLE}>{text('home.now.title')}</h2>
                            {today.measuring.length > 0
                                ? today.measuring.map((change) => <MeasuringRow key={change.id} change={change} text={text} />)
                                : <p className="text-sm text-ink-muted">{text('home.now.none')}</p>}
                            <EndEstimateLine end={exp?.end} dataFrom={exp?.data_from} nextUpdate={exp?.next_update} locale={lang} text={text} />
                        </article>

                        <article className={CARD}>
                            <h2 className={CARD_TITLE}>{text('home.decide.title', { n: today.toDecide.length })}</h2>
                            {today.toDecide.length > 0 ? (
                                <ul className="space-y-2">
                                    {today.toDecide.map((change) => (
                                        <li key={change.id} className="space-y-1">
                                            <div className="flex flex-wrap items-center gap-2 text-sm">
                                                <Link href={changeHref(change.id)} className="min-w-0 flex-1 font-medium text-link hover:underline">{change.titolo}</Link>
                                                <StateBadge state={changeState(change)} text={text} />
                                            </div>
                                            {change.ricalcolato && <Recomputed original={change.verdetto_originale} text={text} />}
                                        </li>
                                    ))}
                                </ul>
                            ) : (
                                <p className="text-sm text-ink-muted">{text('home.decide.none')}</p>
                            )}
                        </article>

                        <article className={CARD}>
                            <h2 className={CARD_TITLE}>{text('home.decisions.title')}</h2>
                            {today.decided.length > 0 ? (
                                <ul className="space-y-2">
                                    {today.decided.map((change) => (
                                        <li key={change.id} className="text-sm">
                                            <div className="flex flex-wrap items-center gap-2">
                                                <Link href={changeHref(change.id)} className="min-w-0 flex-1 font-medium text-link hover:underline">{change.titolo}</Link>
                                                {change.esito && (
                                                    <span className="text-xs text-ink-muted">
                                                        {text(`experiments.esito.${change.esito.stato}` as ResearchTextKey)} {shortDay(change.esito.data, lang)}
                                                    </span>
                                                )}
                                            </div>
                                            {change.esito?.produzione && (
                                                <p className="text-xs text-ink-muted">{text('experiments.phase.production', { where: change.esito.produzione })}</p>
                                            )}
                                        </li>
                                    ))}
                                </ul>
                            ) : (
                                <p className="text-sm text-ink-muted">{text('home.decisions.none')}</p>
                            )}
                        </article>

                        <article className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card">
                            <div className="flex flex-wrap items-center gap-2">
                                <h2 className="min-w-0 flex-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                                    {text('home.dash.reference', { giro: activeGiro?.titolo ?? '–' })}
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
