'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { CheckCircle2, ChevronDown, CircleHelp, ExternalLink, XCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { ChartCard, SERIES_VARS } from '@/components/research/LeaderboardCharts';
import { BeforeAfterLegend, DefectLegend, DirectBars, Dumbbell, StackedDefects } from '@/components/research/ExperimentCharts';
import { ChangeExample, ChangeExplainer, ChangeOutcome } from '@/components/research/ChangeCard';
import Link from 'next/link';
import { BaselinePanel, ChangeBadge, EndEstimateLine, Fold, outcomeText, ProvisionalBadge, Recomputed, StateBadge, VerdictPanel } from '@/components/research/ChangeVerdict';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { useLiveRefresh } from '@/lib/use-live-refresh';
import {
    changePhase,
    compactMeasure,
    criterionArrow,
    knownCheck,
    dataFreshness,
    isProvisional,
    linkedChangeId,
    pairState,
    pairVerdict,
    phaseGroups,
    prUrl,
    topDefects,
    type Change,
    type ChangePair,
    type ChangePhase,
    type Criterion,
    type Dimension,
    type Experiments,
    type RoundHistoryStep,
    type Side,
    type Verdict,
} from '@/lib/research-experiments';
import { ABSOLUTE_DOMAIN } from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { valueColor } from '@/lib/value-scale';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const DIMENSIONS: Dimension[] = ['listen', 'clarity', 'autonomy'];
const BLOCKED_LIMIT = 0.2;

// Modifiche (Ricerca): prima e dopo di ogni modifica al counselor, con la regola
// di successo scritta prima della prova. Sola lettura; 404 se la ricerca è spenta.
export default function ResearchExperimentsPage() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const [load, setLoad] = useState<Load>('loading');
    const [data, setData] = useState<Experiments | null>(null);
    // Schede aperte: tutte chiuse, tranne quella chiesta dall'indirizzo (`?modifica=<id>`, home «Oggi»).
    const [open, setOpen] = useState<Set<string> | null>(null);
    const [filter, setFilter] = useState<ChangePhase | 'all'>('all');
    const scrollTo = useRef<string | null>(null);
    const linkedDone = useRef(false);

    const fetchExperiments = useCallback(async (silent = false): Promise<boolean> => {
        if (!silent) setLoad('loading');
        try {
            const res = await apiFetch('/api/research/experiments');
            if (res.status === 404) {
                setLoad('unavailable');
                return false;
            }
            if (!res.ok) {
                if (!silent) setLoad('error');
                return false;
            }
            const body = (await res.json()) as Experiments;
            setData(body);
            if (!linkedDone.current) {
                linkedDone.current = true;
                const linked = linkedChangeId(body.changes, window.location.search);
                setOpen(new Set(linked ? [linked] : []));
                scrollTo.current = linked;
            }
            setLoad('ready');
            return true;
        } catch {
            if (!silent) setLoad('error');
            return false;
        }
    }, []);
    const lastUpdated = useLiveRefresh(fetchExperiments);

    // Porta alla scheda chiesta, una volta sola, appena è sulla pagina.
    useEffect(() => {
        const id = scrollTo.current;
        const card = id && load === 'ready' ? document.getElementById(cardId(id)) : null;
        if (!card) return;
        card.scrollIntoView({ block: 'start' });
        scrollTo.current = null;
    }, [load, open, filter]);

    const toggle = useCallback((id: string) => setOpen((current) => {
        const next = new Set(current ?? []);
        if (next.has(id)) next.delete(id); else next.add(id);
        return next;
    }), []);
    // Dalla base attuale: apre la scheda e ci porta lì.
    const reveal = useCallback((id: string) => {
        setFilter('all');
        setOpen((current) => new Set([...(current ?? []), id]));
        scrollTo.current = id;
    }, []);
    // Riga in alto: ora dei dati e prossimo aggiornamento, così la pagina non sembra ferma.
    const fresh = load === 'ready' ? dataFreshness(data?.data_from, data?.next_update, lang) : null;
    const topLine = [
        fresh && `${text('estimate.data', { time: fresh.data })}${fresh.next ? `, ${text('estimate.next', { time: fresh.next })}` : ''}`,
        lastUpdated && text('live.updated', { time: lastUpdated.toLocaleTimeString(lang, { hour: '2-digit', minute: '2-digit' }) }),
        load === 'ready' && data?.running_block && text('home.dash.running', { id: data.running_block.id }),
    ].filter(Boolean).join(' · ');

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className={cn('page-wide space-y-6 px-4 py-8', SERIES_VARS)}>
                <PageHeader title={text('experiments.title')} subtitle={text('experiments.subtitle')} />
                {topLine && <p className="text-xs text-ink-muted first-letter:uppercase">{topLine}</p>}
                {load === 'ready' && data?.updated && <UpdatedLine data={data} lang={lang} text={text} />}
                {load === 'loading' && <SkeletonEntryList rows={3} />}
                {load === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {load === 'error' && (
                    <Callout variant="danger">
                        <p>{text('evaluations.loadError')}</p>
                        <Button variant="secondary" size="sm" className="mt-2" onClick={() => void fetchExperiments()}>{text('evaluations.retry')}</Button>
                    </Callout>
                )}
                {load === 'ready' && data && (!data.available || data.changes.length === 0) && <Callout>{text('experiments.missing')}</Callout>}
                {load === 'ready' && data?.available && data.changes.length > 0 && (
                    <>
                        <PhaseCards data={data} open={open ?? new Set()} onToggle={toggle} filter={filter} onFilter={setFilter} lang={lang} text={text} />
                        <BaselinePanel changes={data.changes} onSelect={reveal} text={text} />
                        {data.storia_giri && data.storia_giri.length > 0 && (
                            <Fold title={text('experiments.history.title')}>
                                <RoundHistoryPanel steps={data.storia_giri} text={text} />
                            </Fold>
                        )}
                        <Fold title={text('experiments.howTo')}>
                            <p className="text-sm text-ink-body">{text('experiments.howTo.body')}</p>
                        </Fold>
                    </>
                )}
            </section>
        </div>
    );
}

// Storia dei giri (in fondo, chiusa): grafico a gradini e riepilogo, giro per giro, sulle sole chat comuni al giro precedente.
function RoundHistoryPanel({ steps, text }: { steps: RoundHistoryStep[]; text: Text }) {
    const scored = steps.filter((s) => typeof s.assoluto === 'number');
    return (
        <div className="space-y-3">
            <p className="text-sm text-ink-muted">{text('experiments.history.note')}</p>
            {scored.length >= 2 && (
                <div className="overflow-x-auto">
                    <svg viewBox={`0 0 ${Math.max(360, scored.length * 160)} 110`} className="h-28 w-full max-w-2xl" role="img" aria-label={text('experiments.history.title')}>
                        {[50, 75, 100].map((v) => {
                            const y = 92 - ((v - 40) / 60) * 76;
                            return (
                                <g key={v}>
                                    <line x1={32} x2={scored.length * 160} y1={y} y2={y} stroke="var(--line)" strokeWidth={1} />
                                    <text x={26} y={y} dy="0.32em" textAnchor="end" fontSize={10} fill="var(--ink-muted)">{v}</text>
                                </g>
                            );
                        })}
                        {scored.map((step, idx) => {
                            const x = 60 + idx * 140;
                            const val = step.assoluto ?? 0;
                            const y = 92 - ((Math.max(40, Math.min(100, val)) - 40) / 60) * 76;
                            const next = scored[idx + 1];
                            const nextX = 60 + (idx + 1) * 140;
                            const nextY = next ? 92 - ((Math.max(40, Math.min(100, next.assoluto ?? 0)) - 40) / 60) * 76 : y;
                            return (
                                <g key={step.id}>
                                    {next && (
                                        <path d={`M ${x} ${y} H ${nextX} V ${nextY}`} fill="none" stroke="var(--brand)" strokeWidth={2.5} />
                                    )}
                                    <circle cx={x} cy={y} r={5} fill="var(--brand)" stroke="var(--surface)" strokeWidth={1.5} />
                                    <text x={x} y={y - 9} textAnchor="middle" fontSize={11} fontWeight="bold" fill="var(--ink)">{val.toFixed(1)}</text>
                                    <text x={x} y={106} textAnchor="middle" fontSize={11} fill="var(--ink-muted)">{step.id}</text>
                                </g>
                            );
                        })}
                    </svg>
                </div>
            )}
            <div className="grid gap-3 md:grid-cols-2">
                {steps.map((step) => (
                    <div key={step.id} className="space-y-1.5 rounded-control border border-line bg-surface-raised p-3 text-sm">
                        <div className="flex flex-wrap items-center gap-2">
                            <strong className="text-ink">{step.titolo}</strong>
                            <span className="text-xs text-ink-muted">{step.data}</span>
                            {typeof step.assoluto === 'number' && (
                                <span className="ml-auto rounded-control px-2 py-0.5 text-xs font-semibold tabular-nums text-ink"
                                    style={{ background: valueColor(step.assoluto, ABSOLUTE_DOMAIN) }}>
                                    {step.assoluto.toFixed(1)}
                                    {typeof step.assoluto_min === 'number' && typeof step.assoluto_max === 'number'
                                        ? ` (${Math.round(step.assoluto_min)}–${Math.round(step.assoluto_max)})` : ''}
                                </span>
                            )}
                        </div>
                        <p className="text-xs text-ink-muted">
                            {text('experiments.history.step', { n: step.chat_comuni, variants: step.varianti_comuni })}
                            {typeof step.rotte_grave === 'number' && ` · ${text('experiments.outcome.grave')}: ${(step.rotte_grave * 100).toFixed(1)}%`}
                        </p>
                        {step.modifiche.length > 0 && (
                            <div className="space-y-1">
                                <p className="text-xs font-semibold text-ink-muted">{text('experiments.history.changes')}</p>
                                <ul className="space-y-1">
                                    {step.modifiche.map((m) => (
                                        <li key={m.id} className="flex flex-wrap items-center gap-2 text-xs">
                                            {m.verdetto ? <StateBadge state={m.verdetto} text={text} /> : <ProvisionalBadge text={text} />}
                                            <span className="text-ink-body">{m.titolo}</span>
                                            {m.esito && (
                                                <span className="ml-auto text-ink-muted">
                                                    {text(`experiments.esito.${m.esito}` as ResearchTextKey)}
                                                </span>
                                            )}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}

// «Aggiornato alle 21:03 · 330 blocchi in coda, uno ogni ~20 min» e sotto la stessa stima di fine della home
// (ora dei dati e prossimo aggiornamento stanno nella riga in alto).
function UpdatedLine({ data, lang, text }: { data: Experiments; lang: string; text: Text }) {
    const date = data.updated ? new Date(data.updated) : null;
    const shown = date && !Number.isNaN(date.getTime())
        ? date.toLocaleString(lang, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : data.updated ?? '–';
    return (
        <>
            <p className="text-sm text-ink-muted">
                {text('experiments.updated', { when: shown })}
                {typeof data.queued_blocks === 'number' && ` · ${text('experiments.queue', { n: data.queued_blocks, minutes: data.minutes_per_block ?? '–' })}`}
            </p>
            <EndEstimateLine end={data.end} locale={lang} text={text} className="text-sm text-ink-muted" />
        </>
    );
}

// `neutral`: misura non finita, niente colori di promozione o bocciatura.
function VerdictBadge({ verdict, text, neutral = false }: { verdict: Verdict; text: Text; neutral?: boolean }) {
    const Icon = verdict === 'passed' ? CheckCircle2 : verdict === 'failed' ? XCircle : CircleHelp;
    return (
        <span className={cn(
            'inline-flex items-center gap-1 rounded-control px-2 py-0.5 text-xs font-semibold',
            !neutral && verdict === 'passed' && 'bg-success-soft text-success',
            !neutral && verdict === 'failed' && 'bg-danger-soft text-danger',
            !neutral && verdict === 'repeat' && 'bg-warning-soft text-warning',
            (neutral || verdict === 'few' || verdict === 'unknown') && 'bg-surface-sunken text-ink-muted',
        )}>
            <Icon className="h-3.5 w-3.5" aria-hidden="true" />
            {text(`experiments.verdict.${verdict}` as ResearchTextKey)}
        </span>
    );
}

const cardId = (id: string) => `modifica-${id}`;

// Filtri e gruppi per fase (docs/proposte/riordino-test.md §3): in misura, da decidere,
// decise, in produzione, in coda; i gruppi vuoti non si mostrano.
function PhaseCards({ data, open, onToggle, filter, onFilter, lang, text }: {
    data: Experiments; open: Set<string>; onToggle: (id: string) => void; filter: ChangePhase | 'all'; onFilter: (f: ChangePhase | 'all') => void; lang: string; text: Text;
}) {
    const groups = phaseGroups(data.changes);
    const shown = groups.filter((group) => filter === 'all' || group.phase === filter);
    const chip = (active: boolean) => cn('min-h-control rounded-full border px-3 py-1 text-sm font-semibold first-letter:uppercase transition-colors',
        active ? 'border-brand bg-brand-soft text-ink' : 'border-line bg-surface text-ink-body hover:border-line-strong');
    return (
        <section className="space-y-6" aria-label={text('experiments.list')}>
            {groups.length > 1 && (
                <div role="group" aria-label={text('experiments.filter')} className="flex flex-wrap gap-2">
                    {groups.map((group) => (
                        <button key={group.phase} type="button" aria-pressed={filter === group.phase} onClick={() => onFilter(group.phase)} className={chip(filter === group.phase)}>
                            {text('experiments.group', { phase: text(`experiments.phase.${group.phase}` as ResearchTextKey), n: group.changes.length })}
                        </button>
                    ))}
                    <button type="button" aria-pressed={filter === 'all'} onClick={() => onFilter('all')} className={chip(filter === 'all')}>
                        {text('experiments.filter.all')}
                    </button>
                </div>
            )}
            {shown.map((group) => (
                <section key={group.phase} className="space-y-3" aria-labelledby={`fase-${group.phase}`}>
                    <h2 id={`fase-${group.phase}`} className="text-base font-semibold text-ink first-letter:uppercase">
                        {text('experiments.group', { phase: text(`experiments.phase.${group.phase}` as ResearchTextKey), n: group.changes.length })}
                    </h2>
                    <ul className="space-y-3">
                        {group.changes.map((change) => (
                            <li key={change.id}>
                                <PhaseCard change={change} data={data} open={open.has(change.id)} onToggle={onToggle} lang={lang} text={text} />
                            </li>
                        ))}
                    </ul>
                </section>
            ))}
        </section>
    );
}

// Scheda chiusa in poche righe: titolo, che cosa cambia, verdetto (o risultato provvisorio
// neutro), coppie, ricalcolo, fine prevista se in misura, decisione o produzione se decisa.
// Aperta: i dettagli di sempre (coppie, criteri, scheda dell'esperimento, avvisi, grafici).
function PhaseCard({ change, data, open, onToggle, lang, text }: {
    change: Change; data: Experiments; open: boolean; onToggle: (id: string) => void; lang: string; text: Text;
}) {
    const phase = changePhase(change);
    const provisional = isProvisional(change);
    const decision = change.esito;
    const decided = phase === 'decisa' || phase === 'in_produzione';
    const detailId = `${cardId(change.id)}-dettagli`;
    return (
        <article id={cardId(change.id)} className={cn('scroll-mt-4 rounded-card border bg-surface shadow-card', open ? 'border-brand' : 'border-line')}>
            <div className="space-y-1.5 p-4">
                <div className="flex flex-wrap items-center gap-2">
                    <ChangeBadge change={change} text={text} />
                    <span className="text-xs text-ink-muted tabular-nums">{change.data}{change.pr ? ` · ${text('experiments.pr', { n: change.pr })}` : ''}</span>
                </div>
                <h3>
                    <button type="button" aria-expanded={open} aria-controls={detailId} onClick={() => onToggle(change.id)}
                        className="flex min-h-control w-full items-start gap-3 text-left text-base font-semibold text-ink hover:text-link">
                        <span className="min-w-0 flex-1">{change.titolo}</span>
                        <span className="sr-only">{text(open ? 'experiments.close' : 'experiments.open')}</span>
                        <ChevronDown className={cn('mt-0.5 h-5 w-5 shrink-0 text-ink-muted transition-transform', open && 'rotate-180')} aria-hidden="true" />
                    </button>
                </h3>
                {change.cosa_cambia && <p className="truncate text-sm text-ink-body" title={change.cosa_cambia}>{change.cosa_cambia}</p>}
                {(change.ricalcolato || (typeof change.coppie_valide === 'number' && typeof change.coppie_totali === 'number')) && (
                    <div className="flex flex-wrap items-center gap-3 text-xs text-ink-muted">
                        {typeof change.coppie_valide === 'number' && typeof change.coppie_totali === 'number' && (
                            <span>{text('experiments.validPairs', { valid: change.coppie_valide, total: change.coppie_totali })}</span>
                        )}
                        {change.ricalcolato && <Recomputed original={provisional ? null : change.verdetto_originale} text={text} />}
                    </div>
                )}
                {phase === 'in_misura' && <EndEstimateLine end={change.fine_prevista} locale={lang} text={text} />}
                {decided && decision && (
                    <div className="text-sm text-ink-body">
                        <p>
                            <span className="font-semibold text-ink-muted">{text('experiments.decision')}: </span>
                            {text(`experiments.esito.${decision.stato}` as ResearchTextKey)}
                            {phase === 'in_produzione' && (decision.data
                                ? ` · ${text('experiments.liveSince', { when: decision.data })}${decision.produzione ? ` (${decision.produzione})` : ''}`
                                : decision.produzione ? ` · ${text('experiments.phase.production', { where: decision.produzione })}` : '')}
                        </p>
                        {decision.motivo && <p className="line-clamp-2 text-xs text-ink-muted">{text('experiments.decision.why')}: {decision.motivo}</p>}
                    </div>
                )}
                {change.tipo !== 'correzione' && change.coppie.length > 0 && <ChangeMatrix change={change} open={open} text={text} />}
                <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-ink-muted">
                    {change.tipo !== 'correzione' && (
                        <span className={cn('min-w-0 flex-1', change.regola_fissata === 'dopo' && 'text-warning')}>
                            {text('experiments.rule')}: {text(change.regola_fissata === 'prima' ? 'experiments.rule.before' : 'experiments.rule.after')}
                        </span>
                    )}
                    <button type="button" aria-expanded={open} aria-controls={detailId} onClick={() => onToggle(change.id)}
                        className="ml-auto font-semibold text-link hover:underline">
                        [{text('experiments.link.card')}]
                    </button>
                    {change.coppie[0] && (
                        <Link href={`/ricerca/chat?folder=${encodeURIComponent(change.coppie[0].dopo)}&compare=${encodeURIComponent(change.coppie[0].prima)}`}
                            className="font-semibold text-link hover:underline" title={text('experiments.compareTwins')}>
                            [{text('experiments.link.chat')}]
                        </Link>
                    )}
                </div>
            </div>
            {open && (
                <div id={detailId} className="border-t border-line p-4">
                    <ChangeDetail change={change} judge={data.judge ?? '–'} version={data.version ?? '–'} dataFrom={data.data_from} nextUpdate={data.next_update} lang={lang} text={text} />
                </div>
            )}
        </article>
    );
}

const ARROW = { down: '↓', up: '↑', same: '=' } as const;

// Tabella dello schema (riordino-test.md §3): una riga per modello (coppia), una colonna per
// criterio; in ogni cella «prima → dopo» e la freccia dell'esito a tre valori, l'intervallo in
// parole nel testo accessibile e, a scheda aperta, anche sotto il numero. Coppie fermate o con
// pochi dati marcate in chiaro; risultato provvisorio senza colori di promozione o bocciatura.
function ChangeMatrix({ change, open, text }: { change: Change; open: boolean; text: Text }) {
    const criteria = change.coppie[0]?.criteri ?? [];
    const provisional = isProvisional(change);
    if (criteria.length === 0) return null;
    const shortLabel = (criterion: Criterion) => {
        const check = knownCheck(criterion.controllo);
        return check ? text(`experiments.check.${check}`)
            : text(`experiments.short.${criterion.tipo}` as ResearchTextKey, { defect: criterion.difetto ?? '', check: criterion.controllo ?? '' });
    };
    return (
        <div className="space-y-1 pt-1">
            {provisional && <p className="text-xs text-ink-muted">{text('experiments.matrix.provisional')}</p>}
            <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={text('experiments.matrix')}>
                <table className="w-full min-w-[34rem] border-separate border-spacing-0 text-sm text-ink-body">
                    <thead>
                        <tr>
                            <th scope="col" className="border-b border-line px-2 py-1 text-left text-xs font-semibold text-ink-muted">{text('experiments.matrix.model')}</th>
                            {criteria.map((criterion, index) => (
                                <th key={`${criterion.tipo}-${index}`} scope="col" title={criterionLabel(criterion, text)}
                                    className="border-b border-line px-2 py-1 text-left text-xs font-semibold text-ink-muted">
                                    {shortLabel(criterion)}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {change.coppie.map((pair) => {
                            const stopped = pairState(pair) === 'fermata';
                            const why = pair.avanzamento?.dopo.motivo || pair.avanzamento?.prima.motivo || undefined;
                            return (
                                <tr key={pair.dopo}>
                                    <th scope="row" className="border-b border-line px-2 py-1.5 text-left align-top font-normal">
                                        <span className="block text-ink">{pair.etichetta}</span>
                                        {(stopped || pair.pochi_dati) && (
                                            <span className="mt-0.5 flex flex-wrap gap-1">
                                                {stopped && <span title={why} className="rounded-full border border-line px-1.5 text-xs font-semibold text-ink-muted">{text('experiments.state.fermata')}</span>}
                                                {pair.pochi_dati && <span className="rounded-full border border-line px-1.5 text-xs font-semibold text-ink-muted">{text('experiments.verdict.few')}</span>}
                                            </span>
                                        )}
                                    </th>
                                    {criteria.map((_, index) => {
                                        const criterion = pair.criteri[index];
                                        if (!criterion) return <td key={index} className="border-b border-line px-2 py-1.5 text-ink-muted">–</td>;
                                        const arrow = criterionArrow(criterion);
                                        const words = outcomeText(criterion, text);
                                        const tone = provisional || !arrow || arrow === 'same' || criterion.esito === 'non_si_distingue'
                                            ? 'text-ink-muted' : criterion.esito === 'migliora' ? 'text-success' : 'text-danger';
                                        const dim = criterion.tipo === 'confronto_min' && criterion.dimensione && criterion.intervallo
                                            ? text(`experiments.dim.${criterion.dimensione}` as ResearchTextKey) : null;
                                        return (
                                            <td key={index} className="border-b border-line px-2 py-1.5 align-top"
                                                title={[criterion.valore_misurato, words].filter(Boolean).join(' · ') || undefined}>
                                                <span className="whitespace-nowrap tabular-nums">
                                                    {compactMeasure(criterion)}
                                                    {dim && <span className="text-xs text-ink-muted"> {dim}</span>}
                                                    {arrow && <span className={cn('ml-1.5 font-semibold', tone)} aria-hidden="true">{ARROW[arrow]}</span>}
                                                </span>
                                                {words && <span className={open ? 'block text-xs text-ink-muted' : 'sr-only'}>{words}</span>}
                                            </td>
                                        );
                                    })}
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

// «Prima: 18% (12–26%)»: quota di bloccanti con il suo intervallo al 95%.
function blockedRange(label: string, side: Side): string {
    const share = (v: number) => `${Math.round(v * 100)}%`;
    if (side.bloccanti === null) return `${label}: –`;
    const range = typeof side.bloccanti_min === 'number' && typeof side.bloccanti_max === 'number'
        ? ` (${share(side.bloccanti_min)}–${share(side.bloccanti_max)})` : '';
    return `${label}: ${share(side.bloccanti)}${range}`;
}

function criterionLabel(criterion: Criterion, text: Text): string {
    const value = criterion.valore;
    const shown = typeof value === 'number' ? (criterion.tipo === 'tempo_max' ? value.toFixed(2) : `${Math.round(value * 100)}%`) : '';
    return text(`experiments.crit.${criterion.tipo}` as ResearchTextKey, { value: shown, defect: criterion.difetto ?? '', check: criterion.controllo ?? '' });
}

function ChangeDetail({ change, judge, version, dataFrom, nextUpdate, lang, text }: {
    change: Change; judge: string; version: string; dataFrom?: string | null; nextUpdate?: string | null; lang: string; text: Text;
}) {
    const pct = (v: number | null) => (v === null ? null : Math.round(v * 1000) / 10);
    const blockedMax = Math.max(40, ...change.coppie.flatMap((p) => [pct(p.valori_prima.bloccanti) ?? 0, pct(p.valori_dopo.bloccanti) ?? 0]).map((v) => Math.ceil(v / 10) * 10));
    const secondsTop = Math.max(10, ...change.coppie.flatMap((p) => [p.valori_prima.secondi ?? 0, p.valori_dopo.secondi ?? 0]));
    const secondsStep = secondsTop > 60 ? 20 : secondsTop > 30 ? 10 : 5;
    const defects = topDefects(change.coppie);
    const directLimit = change.coppie[0]?.criteri.find((c) => c.tipo === 'confronto_min')?.valore ?? 0.45;
    const defectBars = change.coppie.flatMap((pair) => (['prima', 'dopo'] as const).map((when) => {
        const side = when === 'prima' ? pair.valori_prima : pair.valori_dopo;
        const named = defects.map((name) => (side.difetti[name] ?? 0) * 100);
        const other = Object.entries(side.difetti).filter(([name]) => !defects.includes(name)).reduce((a, [, v]) => a + v * 100, 0);
        return {
            id: `${pair.dopo}-${when}`,
            group: pair.etichetta,
            label: text(when === 'prima' ? 'experiments.before' : 'experiments.after'),
            segments: [...named, other],
            tooltip: [`${pair.etichetta} · ${text(when === 'prima' ? 'experiments.before' : 'experiments.after')}`,
                ...Object.entries(side.difetti).map(([name, v]) => `${name}: ${(v * 100).toFixed(1)}%`)],
        };
    }));
    const defectMax = Math.max(10, ...defectBars.map((b) => Math.ceil(b.segments.reduce((a, c) => a + c, 0) / 5) * 5));
    const legend = <BeforeAfterLegend before={text('experiments.before')} after={text('experiments.after')} />;
    const card = { expandLabel: text('leaderboard.expand'), closeLabel: text('leaderboard.close') };

    const scheda = change.scheda ?? {};
    return (
        <div className="space-y-4">
            <div className="flex flex-wrap items-start gap-2">
                {change.pr && (
                    <a href={prUrl(change.pr)} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-semibold text-link underline underline-offset-2">
                        {text('experiments.pr', { n: change.pr })}<ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </a>
                )}
            </div>
            {change.avvisi && change.avvisi.length > 0 && (
                <Callout variant="warning">{text('experiments.card.warnings', { list: change.avvisi.join(', ') })}</Callout>
            )}
            <VerdictPanel change={change} locale={lang} text={text} dataFrom={dataFrom} nextUpdate={nextUpdate} />
            <Fold title={text('experiments.fold.what')}>
                <ChangeExplainer card={scheda} fallback={change.cosa_cambia} text={text} />
            </Fold>
            {scheda.esempio && (
                <Fold title={text('experiments.fold.example')}>
                    <ChangeExample card={scheda} text={text} />
                </Fold>
            )}
            {change.tipo !== 'correzione' && change.coppie.length > 0 && (
                <Fold title={text('experiments.fold.numbers')}>
                    <ChangeOutcome change={change} locale={lang} verdict={(pair) => <VerdictBadge verdict={pairVerdict(pair)} text={text} neutral={isProvisional(change)} />} text={text} />
                    <section className="space-y-4 rounded-card border border-line bg-surface p-4 shadow-card">
                        <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('experiments.numbers')}</h3>
                        <dl className="grid gap-3 text-sm md:grid-cols-[10rem_1fr]">
                            <dt className="font-semibold text-ink-muted">{text('experiments.rule')}</dt>
                            <dd className={cn(change.regola_fissata === 'dopo' ? 'text-warning' : 'text-ink-body')}>
                                {text(change.regola_fissata === 'prima' ? 'experiments.rule.before' : 'experiments.rule.after')}
                                {change.regola_fonte && <span className="block text-xs text-ink-muted">{change.regola_fonte}</span>}
                            </dd>
                        </dl>
                        <p className="text-xs text-ink-muted">{text('experiments.ruler', { judge, version })}</p>
                        <CriteriaTable change={change} text={text} />
                    </section>

                    <div className="grid gap-4 xl:grid-cols-2">
                        <ChartCard title={text('experiments.blocked')} note={text('experiments.blocked.note')} legend={legend} {...card}>
                            {(expanded) => (
                                <Dumbbell
                                    rows={change.coppie.map((pair) => ({
                                        id: pair.dopo, label: pair.etichetta,
                                        before: pct(pair.valori_prima.bloccanti), after: pct(pair.valori_dopo.bloccanti),
                                        tooltip: [pair.etichetta, `${pair.prima} → ${pair.dopo}`, blockedRange(text('experiments.before'), pair.valori_prima), blockedRange(text('experiments.after'), pair.valori_dopo), text('experiments.chats', { n: pair.chat, instruments: pair.strumenti.join(', ') })],
                                    }))}
                                    max={blockedMax} step={10} unit="%" format={(v) => `${v.toFixed(0)}%`}
                                    limit={BLOCKED_LIMIT * 100} limitLabel="20%" expanded={expanded} ariaLabel={text('experiments.blocked')}
                                />
                            )}
                        </ChartCard>
                        <ChartCard title={text('experiments.direct')} note={text('experiments.direct.note')} {...card}>
                            {(expanded) => (
                                <DirectBars
                                    rows={change.coppie.map((pair) => ({
                                        id: pair.dopo, label: pair.etichetta,
                                        values: DIMENSIONS.map((d) => ({ name: text(`experiments.dim.${d}` as ResearchTextKey), value: pair.confronto[d]?.vinti ?? null, low: pair.confronto[d]?.min, high: pair.confronto[d]?.max, n: pair.confronto[d]?.n ?? 0 })),
                                    }))}
                                    limit={directLimit} limitLabel={`${Math.round(directLimit * 100)}%`} countLabel={(n) => text('leaderboard.byInstrument.pairs', { n })}
                                    expanded={expanded} ariaLabel={text('experiments.direct')}
                                />
                            )}
                        </ChartCard>
                        <ChartCard title={text('experiments.defects')} note={text('experiments.defects.note')}
                            legend={<DefectLegend names={defects} other={text('experiments.defects.other')} />} {...card}>
                            {(expanded) => <StackedDefects bars={defectBars} max={defectMax} expanded={expanded} ariaLabel={text('experiments.defects')} />}
                        </ChartCard>
                        <ChartCard title={text('experiments.time')} note={text('experiments.time.note')} legend={legend} {...card}>
                            {(expanded) => (
                                <Dumbbell
                                    rows={change.coppie.map((pair) => ({
                                        id: pair.dopo, label: pair.etichetta, before: pair.valori_prima.secondi, after: pair.valori_dopo.secondi,
                                        tooltip: [pair.etichetta, `${pair.valori_prima.secondi ?? '–'} s → ${pair.valori_dopo.secondi ?? '–'} s`],
                                    }))}
                                    max={Math.ceil(secondsTop / secondsStep) * secondsStep} step={secondsStep} unit=" s" format={(v) => `${v.toFixed(1)} s`}
                                    expanded={expanded} ariaLabel={text('experiments.time')}
                                />
                            )}
                        </ChartCard>
                    </div>
                </Fold>
            )}
        </div>
    );
}

function CriteriaTable({ change, text }: { change: Change; text: Text }) {
    const criteria = change.coppie[0]?.criteri ?? [];
    const neutral = isProvisional(change);
    const mark = (criterion: Criterion | undefined) => {
        if (!criterion) return '–';
        // Metodo v2: decide l'esito sull'intervallo; nei file vecchi la regola `superato`.
        const ok = criterion.esito !== undefined
            ? (criterion.esito === 'peggiora' ? false : criterion.esito === 'migliora' && criterion.riduzione_raggiunta !== false ? true : null)
            : criterion.superato ?? null;
        const Icon = ok === true ? CheckCircle2 : ok === false ? XCircle : CircleHelp;
        const tone = neutral || ok === null ? 'text-ink-muted' : ok ? 'text-success' : 'text-danger';
        return (
            <span className={cn('inline-flex items-center gap-1', tone)}>
                <Icon className="h-4 w-4" aria-hidden="true" />
                <span className="text-ink-body tabular-nums">{criterion.valore_misurato || '–'}</span>
            </span>
        );
    };
    const pairHead = (pair: ChangePair) => (
        <th key={pair.dopo} scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">
            {pair.etichetta}
            <span className="block font-normal">{text('experiments.chats', { n: pair.chat, instruments: pair.strumenti.join(', ') })}</span>
        </th>
    );
    return (
        <div className="overflow-x-auto" tabIndex={0}>
            <table className="w-full min-w-[640px] border-separate border-spacing-0 text-sm text-ink-body">
                <thead className="bg-surface-sunken">
                    <tr>
                        <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text('experiments.criterion')}</th>
                        {change.coppie.map(pairHead)}
                    </tr>
                </thead>
                <tbody>
                    {criteria.map((criterion, index) => (
                        <tr key={`${criterion.tipo}-${index}`}>
                            <th scope="row" className="border-b border-line px-3 py-2 text-left font-normal">{criterionLabel(criterion, text)}</th>
                            {change.coppie.map((pair) => <td key={pair.dopo} className="border-b border-line px-3 py-2">{mark(pair.criteri[index])}</td>)}
                        </tr>
                    ))}
                    <tr>
                        <th scope="row" className="px-3 py-2 text-left font-semibold text-ink">{text('experiments.verdict')}</th>
                        {change.coppie.map((pair) => <td key={pair.dopo} className="px-3 py-2"><VerdictBadge verdict={pairVerdict(pair)} text={text} neutral={neutral} /></td>)}
                    </tr>
                </tbody>
            </table>
        </div>
    );
}
