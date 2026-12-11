'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { ChevronRight, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { ChartCard, SERIES_VARS } from '@/components/research/LeaderboardCharts';
import { BeforeAfterLegend, DefectLegend, DirectBars, Dumbbell, StackedDefects } from '@/components/research/ExperimentCharts';
import { ChangeExample, ChangeExplainer } from '@/components/research/ChangeCard';
import Link from 'next/link';
import { BaselinePanel, CardStatus, criterionLabel, criterionShort, EndEstimateLine, Fold, ModelDetails, outcomeText, ProvisionalBadge, StateBadge } from '@/components/research/ChangeVerdict';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { useLiveRefresh } from '@/lib/use-live-refresh';
import {
    changeHeadline,
    changePhase,
    compactMeasure,
    criterionArrow,
    directColumn,
    dataFreshness,
    isProvisional,
    judgeScores,
    linkedChangeId,
    modelLabels,
    nextStep,
    pairState,
    phaseGroups,
    prUrl,
    topDefects,
    type Change,
    type ChangeHeadline,
    type ChangePair,
    type ChangePhase,
    type Criterion,
    type Dimension,
    type Experiments,
    type RoundHistoryStep,
    type Side,
} from '@/lib/research-experiments';
import { ABSOLUTE_DOMAIN } from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { scaleColor, valueColor } from '@/lib/value-scale';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
// Pannello aperto sotto una scheda: dettagli per modello, cosa è cambiato, esempio dalle chat.
type Panel = 'models' | 'what' | 'example';
type Panels = Record<string, Panel | undefined>;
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
    // Pannelli aperti: tutti chiusi, tranne i dettagli della scheda chiesta dall'indirizzo (`?modifica=<id>`, home «Oggi»).
    const [panels, setPanels] = useState<Panels>({});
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
                if (linked) setPanels({ [linked]: 'models' });
                scrollTo.current = linked;
            }
            setLoad('ready');
            return true;
        } catch {
            if (!silent) setLoad('error');
            return false;
        }
    }, []);
    useLiveRefresh(fetchExperiments);

    // Porta alla scheda chiesta, una volta sola, appena è sulla pagina.
    useEffect(() => {
        const id = scrollTo.current;
        const card = id && load === 'ready' ? document.getElementById(cardId(id)) : null;
        if (!card) return;
        card.scrollIntoView({ block: 'start' });
        scrollTo.current = null;
    }, [load, panels, filter]);

    const toggle = useCallback((id: string, panel: Panel) => setPanels((current) => ({ ...current, [id]: current[id] === panel ? undefined : panel })), []);
    // Dalla base attuale: apre i dettagli della scheda e ci porta lì.
    const reveal = useCallback((id: string) => {
        setFilter('all');
        setPanels((current) => ({ ...current, [id]: 'models' }));
        scrollTo.current = id;
    }, []);
    // Una sola riga in alto con l'ora: dati delle…, prossimo aggiornamento, coda e blocco in corso.
    const fresh = load === 'ready' ? dataFreshness(data?.data_from ?? data?.updated, data?.next_update, lang) : null;
    const topLine = [
        fresh && `${text('estimate.data', { time: fresh.data })}${fresh.next ? `, ${text('estimate.next', { time: fresh.next })}` : ''}`,
        load === 'ready' && typeof data?.queued_blocks === 'number' && text('experiments.queue', { n: data.queued_blocks, minutes: data.minutes_per_block ?? '–' }),
        load === 'ready' && data?.running_block && text('home.dash.running', { id: data.running_block.id }),
    ].filter(Boolean).join(' · ');

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className={cn('page-wide space-y-6 px-4 py-8', SERIES_VARS)}>
                <PageHeader title={text('experiments.title')} subtitle={text('experiments.subtitle')} />
                {topLine && <p className="text-xs text-ink-muted first-letter:uppercase">{topLine}</p>}
                {load === 'ready' && <EndEstimateLine end={data?.end} locale={lang} text={text} className="text-sm text-ink-muted" />}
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
                        <PhaseCards data={data} panels={panels} onToggle={toggle} filter={filter} onFilter={setFilter} lang={lang} text={text} />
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

const cardId = (id: string) => `modifica-${id}`;

// Filtri e gruppi per fase (docs/proposte/riordino-test.md §3): in misura, da decidere,
// decise, in produzione, in coda; i gruppi vuoti non si mostrano.
function PhaseCards({ data, panels, onToggle, filter, onFilter, lang, text }: {
    data: Experiments; panels: Panels; onToggle: (id: string, panel: Panel) => void; filter: ChangePhase | 'all'; onFilter: (f: ChangePhase | 'all') => void; lang: string; text: Text;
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
                                <PhaseCard change={change} data={data} panel={panels[change.id]} onToggle={onToggle} lang={lang} text={text} />
                            </li>
                        ))}
                    </ul>
                </section>
            ))}
        </section>
    );
}

// Scheda leggibile (#1228, schema approvato): titolo e stato (fase · decisione), un solo esito
// a parole ricavato dagli esiti per modello, la tabella per modello e criterio, il punteggio del
// giudice, decisione e chat gemelle per modello; sotto, a richiesta, dettagli, modifica, esempio.
function PhaseCard({ change, data, panel, onToggle, lang, text }: {
    change: Change; data: Experiments; panel: Panel | undefined; onToggle: (id: string, panel: Panel) => void; lang: string; text: Text;
}) {
    const phase = changePhase(change);
    const labels = modelLabels(change.coppie);
    const next = nextStep(change);
    const scores = change.tipo !== 'correzione' ? judgeScores(change.coppie) : null;
    const panelId = `${cardId(change.id)}-pannello`;
    const panelButtons: { id: Panel; label: string }[] = [
        { id: 'models', label: text('experiments.fold.models') },
        { id: 'what', label: text('experiments.fold.what') },
        ...(change.scheda?.esempio ? [{ id: 'example' as const, label: text('experiments.fold.example') }] : []),
    ];
    return (
        <article id={cardId(change.id)} className={cn('scroll-mt-4 rounded-card border bg-surface shadow-card', panel ? 'border-brand' : 'border-line')}>
            <div className="space-y-3 p-4">
                <div className="space-y-1">
                    <div className="flex flex-wrap items-start gap-2">
                        <h3 className="min-w-0 flex-1 text-base font-semibold text-ink">{change.titolo}</h3>
                        <CardStatus change={change} text={text} />
                    </div>
                    <p className="text-xs text-ink-muted tabular-nums">{change.data}{change.pr ? ` · ${text('experiments.pr', { n: change.pr })}` : ''}</p>
                    {change.cosa_cambia && <p className="truncate text-sm text-ink-body" title={change.cosa_cambia}>{change.cosa_cambia}</p>}
                </div>
                <Headline headline={changeHeadline(change)} lang={lang} text={text} />
                {phase === 'in_misura' && <EndEstimateLine end={change.fine_prevista} locale={lang} text={text} />}
                {change.tipo !== 'correzione' && change.coppie.length > 0 && <ChangeMatrix change={change} labels={labels} text={text} />}
                {scores && (
                    <p className="text-sm text-ink-body">
                        <span className="font-semibold text-ink-muted">{text('experiments.judgeScore')}: </span>
                        {scores.map((score, i) => (
                            <span key={change.coppie[i].dopo} title={change.coppie[i].etichetta} className="tabular-nums">
                                {i > 0 && ' · '}{score ? `${score.before}→${score.after}` : '–'}
                            </span>
                        ))}
                    </p>
                )}
                <DecisionRow change={change} labels={labels} text={text} />
                {next && (
                    <p className="text-sm text-ink-body"><span className="font-semibold text-ink-muted">{text('experiments.decision.next')}: </span>{next}</p>
                )}
                <div className="flex flex-wrap gap-x-4 gap-y-1">
                    {panelButtons.map((button) => (
                        <button key={button.id} type="button" aria-expanded={panel === button.id} aria-controls={panelId} onClick={() => onToggle(change.id, button.id)}
                            className="inline-flex min-h-control items-center gap-1 text-sm font-semibold text-link hover:underline">
                            <ChevronRight className={cn('h-4 w-4 shrink-0 transition-transform', panel === button.id && 'rotate-90')} aria-hidden="true" />
                            {button.label}
                        </button>
                    ))}
                </div>
            </div>
            {panel && (
                <div id={panelId} className="border-t border-line p-4">
                    {panel === 'models' && <ChangeDetail change={change} judge={data.judge ?? '–'} version={data.version ?? '–'} lang={lang} text={text} />}
                    {panel === 'what' && <ChangeExplainer card={change.scheda ?? {}} fallback={change.cosa_cambia} text={text} />}
                    {panel === 'example' && <ChangeExample card={change.scheda ?? {}} text={text} />}
                </div>
            )}
        </article>
    );
}

// «Esito: funziona su 2 modelli su 3, peggiora autonomia su qwen3.8 27B», sul semaforo comune;
// neutro e marcato «provvisorio» finché la misura non è finita.
function Headline({ headline, lang, text }: { headline: ChangeHeadline; lang: string; text: Text }) {
    const { unit, works, measured: n } = headline;
    let main: string;
    if (unit === 'fixes') main = text(works > 0 ? 'experiments.headline.fixes.some' : 'experiments.headline.fixes.none', { works, n });
    else if (n === 0) main = text('experiments.headline.noData');
    else if (works === 0) main = text(n === 1 ? 'experiments.headline.models.noneSingle' : 'experiments.headline.models.none', { n });
    else if (n === 1) main = text('experiments.headline.models.single');
    else if (works === n) main = text('experiments.headline.models.all', { n });
    else main = text(works === 1 ? 'experiments.headline.models.one' : 'experiments.headline.models.some', { works, n });
    const what = (criterion: Criterion) => (criterion.tipo === 'confronto_min' && criterion.dimensione
        ? text(`experiments.dim.${criterion.dimensione}` as ResearchTextKey) : criterionShort(criterion, text)).toLocaleLowerCase(lang);
    const worse = headline.worse.length
        ? text('experiments.headline.worse', { list: headline.worse.map((w) => text('experiments.headline.worseItem', { what: what(w.criterion), model: w.model })).join(', ') })
        : null;
    const sentence = [main, worse].filter(Boolean).join(', ');
    return (
        <p className="rounded-control px-3 py-2 text-base text-ink"
            style={{ background: headline.position === null ? 'var(--surface-sunken)' : scaleColor(headline.position) }}>
            <span className="font-semibold">{text(headline.provisional ? 'experiments.headline.provisional' : 'experiments.verdict')}: </span>
            {sentence}
            {headline.stopped > 0 && <span className="text-sm text-ink-muted"> · {text('experiments.headline.stopped', { n: headline.stopped })}</span>}
        </p>
    );
}

// «Decisione: da prendere» e, a destra, le chat gemelle di ogni modello.
function DecisionRow({ change, labels, text }: { change: Change; labels: string[]; text: Text }) {
    const phase = changePhase(change);
    const decision = change.esito;
    const decided = phase === 'decisa' || phase === 'in_produzione';
    const word = decided && decision ? text(`experiments.esito.${decision.stato}` as ResearchTextKey)
        : phase === 'misurata' ? text('experiments.decision.pending') : text('experiments.decision.afterMeasure');
    return (
        <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
                <p className="min-w-0 flex-1 text-ink-body">
                    <span className="font-semibold text-ink-muted">{text('experiments.decision')}: </span>
                    <span className="rounded-control border border-line px-2 py-0.5 font-semibold">{word}</span>
                    {phase === 'in_produzione' && decision && (decision.data
                        ? ` · ${text('experiments.liveSince', { when: decision.data })}${decision.produzione ? ` (${decision.produzione})` : ''}`
                        : decision.produzione ? ` · ${text('experiments.phase.production', { where: decision.produzione })}` : '')}
                </p>
                {change.coppie.length > 0 && (
                    <p className="text-ink-muted">
                        {text('experiments.compareChats')}:{' '}
                        {change.coppie.map((pair, i) => (
                            <span key={pair.dopo}>
                                {i > 0 && ' · '}
                                <Link href={`/ricerca/chat?folder=${encodeURIComponent(pair.dopo)}&compare=${encodeURIComponent(pair.prima)}`}
                                    className="font-semibold text-link hover:underline" title={`${text('experiments.compareTwins')} ${pair.etichetta}`}>
                                    {labels[i]}
                                </Link>
                            </span>
                        ))}
                    </p>
                )}
            </div>
            {decided && decision?.motivo && <p className="line-clamp-2 text-xs text-ink-muted">{text('experiments.decision.why')}: {decision.motivo}</p>}
        </div>
    );
}

const ARROW = { down: '↓', up: '↑', same: '=' } as const;

// Tooltip del confronto diretto: per dimensione la quota di vittorie, l'intervallo e i casi.
function directTitle(pair: ChangePair, text: Text): string {
    const pct = (v: number) => Math.round(v * 100);
    return DIMENSIONS.flatMap((d) => {
        const cell = pair.confronto[d];
        if (!cell || cell.vinti === null) return [];
        const dim = text(`experiments.dim.${d}` as ResearchTextKey);
        return typeof cell.min === 'number' && typeof cell.max === 'number'
            ? [text('experiments.direct.cell', { dim, n: pct(cell.vinti), from: pct(cell.min), to: pct(cell.max), cases: cell.n })]
            : [`${dim}: ${pct(cell.vinti)}% · ${text('experiments.cases', { n: cell.n })}`];
    }).join('\n');
}

// Tabella della scheda: una riga per modello, una colonna per criterio (in parole semplici) e
// il confronto diretto con le tre dimensioni. In ogni cella «prima→dopo» e il segno dell'esito
// (↓✓ migliora, = non si distingue, ↓✗ peggiora) sul semaforo comune; intervallo e casi al
// passaggio del mouse e nel testo accessibile. Provvisorio: niente colori. File vecchi: solo i numeri.
function ChangeMatrix({ change, labels, text }: { change: Change; labels: string[]; text: Text }) {
    const criteria = change.coppie[0]?.criteri ?? [];
    const provisional = isProvisional(change);
    const extraDirect = directColumn(change);
    if (criteria.length === 0 && !extraDirect) return null;
    const anyOutcome = change.coppie.some((p) => p.criteri.some((c) => c.esito));
    const head = 'border-b border-line px-2 py-1 text-left text-xs font-semibold text-ink-muted first-letter:uppercase';
    return (
        <div className="space-y-1">
            {provisional && <p className="text-xs text-ink-muted">{text('experiments.matrix.provisional')}</p>}
            <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={text('experiments.matrix')}>
                <table className="w-full min-w-[34rem] border-separate border-spacing-0 text-sm text-ink-body">
                    <thead>
                        <tr>
                            <th scope="col" className={head}>{text('experiments.matrix.model')}</th>
                            {criteria.map((criterion, index) => (
                                <th key={`${criterion.tipo}-${index}`} scope="col" title={criterionLabel(criterion, text)} className={head}>
                                    {criterionShort(criterion, text)}
                                </th>
                            ))}
                            {extraDirect && <th scope="col" className={head}>{text('experiments.short.confronto_min')}</th>}
                        </tr>
                    </thead>
                    <tbody>
                        {change.coppie.map((pair, row) => {
                            const stopped = pairState(pair) === 'fermata';
                            const why = pair.avanzamento?.dopo.motivo || pair.avanzamento?.prima.motivo || undefined;
                            return (
                                <tr key={pair.dopo}>
                                    <th scope="row" className="border-b border-line px-2 py-1.5 text-left align-top font-normal">
                                        <span className="block whitespace-nowrap text-ink" title={pair.etichetta}>{labels[row]}</span>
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
                                        const good = arrow !== null && arrow !== 'same' && criterion.esito === 'migliora';
                                        const bad = arrow !== null && arrow !== 'same' && criterion.esito === 'peggiora';
                                        const words = outcomeText(criterion, text);
                                        const direct = criterion.tipo === 'confronto_min' ? directTitle(pair, text) : '';
                                        const title = [direct || criterion.valore_misurato, words].filter(Boolean).join('\n');
                                        return (
                                            <td key={index} className="border-b border-line px-2 py-1.5 align-top"
                                                style={!provisional && (good || bad) ? { background: scaleColor(good ? 1 : 0) } : undefined}
                                                title={title || undefined}>
                                                <span className="whitespace-nowrap tabular-nums">
                                                    {compactMeasure(criterion, pair.confronto)}
                                                    {arrow && (
                                                        <span className="ml-1.5 font-semibold" aria-hidden="true">
                                                            {arrow === 'same' ? '=' : `${ARROW[arrow]}${good ? '✓' : bad ? '✗' : ''}`}
                                                        </span>
                                                    )}
                                                </span>
                                                {words && <span className="sr-only">{words}</span>}
                                            </td>
                                        );
                                    })}
                                    {extraDirect && (
                                        <td className="border-b border-line px-2 py-1.5 align-top" title={directTitle(pair, text) || undefined}>
                                            <span className="whitespace-nowrap tabular-nums">{compactMeasure({ tipo: 'confronto_min', valore_misurato: '' }, pair.confronto)}</span>
                                        </td>
                                    )}
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
            {anyOutcome && <p className="text-xs text-ink-muted">{text('experiments.legend')}</p>}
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

// «Dettagli per modello»: esito per modello con il verdetto della regola, poi i grafici.
function ChangeDetail({ change, judge, version, lang, text }: { change: Change; judge: string; version: string; lang: string; text: Text }) {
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

    return (
        <div className="space-y-4">
            {change.pr && (
                <a href={prUrl(change.pr)} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-semibold text-link underline underline-offset-2">
                    {text('experiments.pr', { n: change.pr })}<ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
            )}
            {change.avvisi && change.avvisi.length > 0 && (
                <Callout variant="warning">{text('experiments.card.warnings', { list: change.avvisi.join(', ') })}</Callout>
            )}
            <ModelDetails change={change} judge={judge} version={version} locale={lang} text={text} />
            {change.tipo !== 'correzione' && change.coppie.length > 0 && (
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
            )}
        </div>
    );
}
