import type { ReactNode } from 'react';
import Link from 'next/link';
import { AlertTriangle, CheckCircle2, ChevronRight, CircleDashed, CirclePause, MinusCircle, RotateCcw, XCircle } from 'lucide-react';
import type { ResearchTextKey } from '@/lib/i18n-research';
import {
    baseline,
    changePhase,
    changeState,
    endEstimate,
    intervalWords,
    isProvisional,
    pairState,
    progressShare,
    type Change,
    type ChangePair,
    type ChangePhase,
    type ChangeState,
    type Criterion,
    type EndWindow,
    type FixMetric,
    type Progress,
} from '@/lib/research-experiments';
import { cn } from '@/lib/utils';
import { scaleColor } from '@/lib/value-scale';

type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

// Verdetto delle modifiche (Ricerca → Modifiche): la risposta a «ha funzionato?» viene
// prima di tutto il resto. Colori a semaforo (docs/design.md §2.9): verde funziona,
// rosso non funziona, giallo in misura, grigio fermata. Finché la misura non è finita
// (verdetto null) tutto resta neutro: «risultato provvisorio», mai il rosso di bocciatura.
// «Da ripetere» (metodo v2, #1216) è giallo: l'effetto non si distingue, non è una bocciatura.

const STATE_POSITION: Record<ChangeState, number | null> = { funziona: 1, parziale: 0.65, non_funziona: 0, da_ripetere: 0.5, in_misura: 0.5, fermata: null };
const STATE_ICON = { funziona: CheckCircle2, parziale: AlertTriangle, non_funziona: XCircle, da_ripetere: RotateCcw, in_misura: CircleDashed, fermata: CirclePause } as const;

export function StateBadge({ state, text, large = false, neutral = false }: { state: ChangeState; text: Text; large?: boolean; neutral?: boolean }) {
    const Icon = STATE_ICON[state];
    const position = neutral ? null : STATE_POSITION[state];
    return (
        <span
            className={cn('inline-flex items-center gap-1.5 rounded-control font-semibold uppercase tracking-wide text-ink',
                large ? 'px-3 py-1.5 text-sm' : 'px-2 py-0.5 text-xs')}
            style={{ background: position === null ? 'var(--surface-sunken)' : scaleColor(position) }}
        >
            <Icon className={large ? 'h-4 w-4' : 'h-3.5 w-3.5'} aria-hidden="true" />
            {text(`experiments.state.${state}` as ResearchTextKey)}
        </span>
    );
}

// Misura non finita: colore neutro e quanti blocchi sono fatti.
export function ProvisionalBadge({ done, total, text, large = false }: { done?: number; total?: number; text: Text; large?: boolean }) {
    return (
        <span
            className={cn('inline-flex items-center gap-1.5 rounded-control bg-surface-sunken font-semibold uppercase tracking-wide text-ink',
                large ? 'px-3 py-1.5 text-sm' : 'px-2 py-0.5 text-xs')}
        >
            <CircleDashed className={large ? 'h-4 w-4' : 'h-3.5 w-3.5'} aria-hidden="true" />
            {typeof done === 'number' && typeof total === 'number' && total > 0
                ? text('experiments.provisional', { done, total })
                : text('experiments.provisional.short')}
        </span>
    );
}

// Verdetto della modifica, oppure il risultato provvisorio se qualche blocco è ancora in coda.
export function ChangeBadge({ change, text, large = false }: { change: Change; text: Text; large?: boolean }) {
    return isProvisional(change)
        ? <ProvisionalBadge done={change.blocchi_fatti} total={change.blocchi_totali} text={text} large={large} />
        : <StateBadge state={changeState(change)} text={text} large={large} />;
}

// Fase calcolata (in coda → in produzione): sostituisce lo stato scritto a mano.
export function PhaseBadge({ phase, text }: { phase: ChangePhase; text: Text }) {
    return (
        <span className="inline-flex items-center rounded-full border border-line px-2 py-0.5 text-xs font-semibold text-ink-body">
            {text(`experiments.phase.${phase}` as ResearchTextKey)}
        </span>
    );
}

const pct = (value: number | null | undefined) => (typeof value === 'number' ? `${Math.round(value * 100)}%` : '–');

function when(iso: string | null | undefined, locale: string): string {
    if (!iso) return '–';
    const date = new Date(iso);
    return Number.isNaN(date.getTime()) ? iso : date.toLocaleString(locale, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

function Mark({ ok, neutral = false }: { ok: boolean | null; neutral?: boolean }) {
    if (ok === false && neutral) return <XCircle className="h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />;
    if (ok === null) return <CircleDashed className="h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />;
    return ok
        ? <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-hidden="true" />
        : <XCircle className="h-4 w-4 shrink-0 text-danger" aria-hidden="true" />;
}

// Esito a tre valori (metodo v2): verde migliora, rosso peggiora, neutro se non si distingue.
function OutcomeMark({ criterion, neutral }: { criterion: Criterion; neutral: boolean }) {
    if (!criterion.esito) return <CircleDashed className="h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />;
    if (criterion.esito === 'non_si_distingue' || criterion.riduzione_raggiunta === false)
        return <MinusCircle className="h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />;
    if (criterion.esito === 'migliora') return <CheckCircle2 className={cn('h-4 w-4 shrink-0', neutral ? 'text-ink-muted' : 'text-success')} aria-hidden="true" />;
    return <XCircle className={cn('h-4 w-4 shrink-0', neutral ? 'text-ink-muted' : 'text-danger')} aria-hidden="true" />;
}

// «Migliora · effetto cercato · cala di 30 punti, fra 18 e 41».
export function outcomeText(criterion: Criterion, text: Text): string | null {
    if (!criterion.esito) return null;
    const words = intervalWords(criterion);
    const interval = words
        ? text(words.key, words.key === 'experiments.interval.wins' && criterion.dimensione
            ? { ...words.values, dim: text(`experiments.dim.${criterion.dimensione}` as ResearchTextKey) }
            : words.values)
        : null;
    const missed = criterion.riduzione_raggiunta === false && typeof criterion.riduzione_min === 'number'
        ? text('experiments.reduction.missed', { n: Math.round(criterion.riduzione_min * 100) })
        : null;
    return [text(`experiments.outcome.${criterion.esito}` as ResearchTextKey),
        criterion.ruolo ? text(`experiments.role.${criterion.ruolo}` as ResearchTextKey) : null, interval, missed]
        .filter(Boolean).join(' · ');
}

// Etichetta «ricalcolato» e, sempre visibile, il verdetto dato con le regole vecchie.
export function Recomputed({ original, text }: { original: ChangeState | null | undefined; text: Text }) {
    return (
        <span className="inline-flex flex-wrap items-center gap-1.5 text-xs text-ink-muted">
            <span className="rounded-full border border-line px-2 py-0.5 font-semibold">{text('experiments.recomputed')}</span>
            {original && <span>{text('experiments.originalVerdict', { state: text(`experiments.state.${original}` as ResearchTextKey) })}</span>}
        </span>
    );
}

function criterionText(criterion: Criterion, text: Text): string {
    const value = criterion.valore;
    const shown = typeof value === 'number' ? (criterion.tipo === 'tempo_max' ? value.toFixed(2) : `${Math.round(value * 100)}%`) : '';
    return text(`experiments.crit.${criterion.tipo}` as ResearchTextKey, { value: shown, defect: criterion.difetto ?? '', check: criterion.controllo ?? '' });
}

// Una barra per variante: blocchi fatti sul totale previsto, oppure il motivo per cui si è fermata.
function ProgressRow({ label, progress, text }: { label: string; progress: Progress | undefined; text: Text }) {
    const share = progressShare(progress);
    if (!progress) return null;
    const stopped = Boolean(progress.motivo);
    const done = progress.in_coda === 0 && !stopped;
    return (
        <div className="grid gap-1 text-sm sm:grid-cols-[9rem_1fr] sm:items-center">
            <span className="text-ink-muted">{label}</span>
            <div className="min-w-0 space-y-1">
                <div className="flex items-center gap-2">
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-sunken" role="progressbar" aria-label={label}
                        aria-valuemin={0} aria-valuemax={progress.fatti + progress.in_coda} aria-valuenow={progress.fatti}>
                        <div className={cn('h-full rounded-full', stopped ? 'bg-ink-muted' : 'bg-brand')} style={{ width: `${Math.round((share ?? 0) * 100)}%` }} />
                    </div>
                    <span className="shrink-0 tabular-nums text-ink-body">{text('experiments.progress.blocks', { done: progress.fatti, total: progress.fatti + progress.in_coda })}</span>
                </div>
                {(stopped || done) && (
                    <p className={cn('text-xs', stopped ? 'text-danger' : 'text-ink-muted')}>
                        {stopped ? text('experiments.progress.stopped', { why: progress.motivo }) : text('experiments.progress.done')}
                    </p>
                )}
            </div>
        </div>
    );
}

function PairVerdict({ pair, text, provisional }: { pair: ChangePair; text: Text; provisional: boolean }) {
    return (
        <div className="space-y-3 rounded-control border border-line p-3">
            <div className="flex flex-wrap items-center gap-2">
                <p className="min-w-0 flex-1 font-semibold text-ink">{pair.etichetta}</p>
                <StateBadge state={pairState(pair)} text={text} neutral={provisional} />
            </div>
            {pair.ricalcolato && <Recomputed original={pair.verdetto_originale} text={text} />}
            <ul className="space-y-1.5 text-sm">
                {pair.criteri.map((criterion, index) => {
                    const outcome = outcomeText(criterion, text);
                    return (
                        <li key={`${criterion.tipo}-${index}`} className="flex items-start gap-2">
                            {criterion.esito !== undefined
                                ? <OutcomeMark criterion={criterion} neutral={provisional} />
                                : <Mark ok={criterion.superato ?? null} neutral={provisional} />}
                            <span className="min-w-0 flex-1 text-ink-body">
                                {criterionText(criterion, text)}
                                {outcome && <span className="block text-xs text-ink-muted">{outcome}</span>}
                            </span>
                            <span className="shrink-0 tabular-nums font-semibold text-ink">{criterion.valore_misurato || '–'}</span>
                        </li>
                    );
                })}
            </ul>
            <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2 text-xs text-ink-muted">
                    <span>{text('experiments.progress.chats', { n: pair.chat })}</span>
                    <Link href={`/ricerca/chat?folder=${encodeURIComponent(pair.dopo)}&compare=${encodeURIComponent(pair.prima)}`}
                        className="ml-auto font-semibold text-link hover:underline">
                        {text('experiments.compareTwins')}
                    </Link>
                </div>
                <ProgressRow label={text('experiments.before')} progress={pair.avanzamento?.prima} text={text} />
                <ProgressRow label={text('experiments.after')} progress={pair.avanzamento?.dopo} text={text} />
            </div>
        </div>
    );
}

function MetricVerdict({ metric, locale, text }: { metric: FixMetric; locale: string; text: Text }) {
    const needed = 40;
    return (
        <div className="space-y-2 rounded-control border border-line p-3">
            <div className="flex flex-wrap items-center gap-2">
                <p className="min-w-0 flex-1 font-semibold text-ink">{metric.nome}</p>
                <StateBadge state={metric.verdetto} text={text} />
            </div>
            <p className="text-2xl font-semibold tabular-nums text-ink">
                {pct(metric.prima)} <span className="text-ink-muted">→</span> {pct(metric.dopo)}
                <span className="ml-2 text-sm font-normal text-ink-muted">{text('experiments.fix.goal', { goal: pct(metric.obiettivo) })}</span>
            </p>
            <p className="text-xs text-ink-muted">
                {text('experiments.fix.counts', { before: metric.risposte_prima, after: metric.risposte_dopo })}
                {metric.strumenti?.length ? ` · ${metric.strumenti.join(', ')}` : ''}
            </p>
            <p className="text-xs text-ink-muted">
                {metric.attivo_dal ? text('experiments.fix.since', { when: when(metric.attivo_dal, locale) }) : text('experiments.fix.notLive')}
                {metric.verdetto === 'in_misura' && metric.attivo_dal ? ` · ${text('experiments.fix.need', { n: Math.max(0, needed - metric.risposte_dopo) })}` : ''}
            </p>
        </div>
    );
}

// Stima di fine scritta da experiment_rows.py, la stessa frase in home e in Modifiche; niente se manca.
export function EndEstimateLine({ end, dataFrom, nextUpdate, locale, text, className = 'text-xs text-ink-muted' }: {
    end: EndWindow | null | undefined; dataFrom?: string | null; nextUpdate?: string | null; locale: string; text: Text; className?: string;
}) {
    const estimate = endEstimate(end, dataFrom, nextUpdate, locale);
    if (!estimate) return null;
    const data = estimate.data ? ` · ${text('estimate.data', { time: estimate.data })}` : '';
    const next = estimate.next ? `${data ? ', ' : ' · '}${text('estimate.next', { time: estimate.next })}` : '';
    return <p className={className}>{text('estimate.end', { from: estimate.from, to: estimate.to })}{data}{next}</p>;
}

export function VerdictPanel({ change, locale, text, dataFrom, nextUpdate }: {
    change: Change; locale: string; text: Text; dataFrom?: string | null; nextUpdate?: string | null;
}) {
    const state = changeState(change);
    const provisional = isProvisional(change);
    const phase = changePhase(change);
    const decision = change.esito;
    const decided = phase === 'decisa' || phase === 'in_produzione';
    // Misura in corso: al posto del testo a mano (che può contenere stime di tempo) la fine prevista calcolata.
    const next = decision?.riprova ?? (provisional ? null : change.scheda?.decisione?.testo);
    const showEnd = !next && provisional && endEstimate(change.fine_prevista, dataFrom, nextUpdate, locale) !== null;
    return (
        <section className="space-y-4 rounded-card border border-line bg-surface p-4 shadow-card">
            <div className="flex flex-wrap items-center gap-3">
                <h3 className="min-w-0 flex-1 text-xs font-semibold uppercase tracking-wide text-ink-muted">{text('experiments.didItWork')}</h3>
                <PhaseBadge phase={phase} text={text} />
                <ChangeBadge change={change} text={text} large />
            </div>
            <p className="text-sm text-ink-body">
                {provisional
                    ? text('experiments.provisional.means', { state: text(`experiments.state.${state}` as ResearchTextKey) })
                    : text(`experiments.state.${state}.means` as ResearchTextKey)}
            </p>
            {(change.ricalcolato || typeof change.coppie_totali === 'number') && (
                <div className="flex flex-wrap items-center gap-3 text-xs text-ink-muted">
                    {change.ricalcolato && <Recomputed original={provisional ? null : change.verdetto_originale} text={text} />}
                    {typeof change.coppie_valide === 'number' && typeof change.coppie_totali === 'number' && (
                        <span>{text('experiments.validPairs', { valid: change.coppie_valide, total: change.coppie_totali })}</span>
                    )}
                </div>
            )}
            {phase === 'misurata' && <p className="text-sm font-semibold text-ink">{text('experiments.phase.misurata.means')}</p>}
            <div className="grid gap-3 md:grid-cols-2">
                {change.tipo === 'correzione'
                    ? (change.metriche ?? []).map((metric) => <MetricVerdict key={metric.difetto} metric={metric} locale={locale} text={text} />)
                    : change.coppie.map((pair) => <PairVerdict key={pair.dopo} pair={pair} text={text} provisional={provisional} />)}
            </div>
            {((decided && decision) || next || showEnd) && (
                <dl className="grid gap-x-4 gap-y-2 text-sm md:grid-cols-[10rem_1fr]">
                    {decided && decision && (
                        <>
                            <dt className="font-semibold text-ink-muted">{text('experiments.decision')}</dt>
                            <dd className="text-ink-body">
                                {text(`experiments.esito.${decision.stato}` as ResearchTextKey)}
                                {decision.data ? ` · ${decision.data}` : ''}
                                {decision.produzione ? ` · ${text('experiments.phase.production', { where: decision.produzione })}` : ''}
                            </dd>
                        </>
                    )}
                    {decided && decision?.motivo && <><dt className="font-semibold text-ink-muted">{text('experiments.decision.why')}</dt><dd className="text-ink-body">{decision.motivo}</dd></>}
                    {next && <><dt className="font-semibold text-ink-muted">{text('experiments.decision.next')}</dt><dd className="text-ink-body">{next}</dd></>}
                    {showEnd && (
                        <>
                            <dt className="font-semibold text-ink-muted">{text('experiments.decision.next')}</dt>
                            <dd className="text-ink-body">
                                <EndEstimateLine end={change.fine_prevista} dataFrom={dataFrom} nextUpdate={nextUpdate} locale={locale} text={text} className="" />
                            </dd>
                        </>
                    )}
                </dl>
            )}
        </section>
    );
}

function BaseRow({ change, onSelect, icon, note }: { change: Change; onSelect: (id: string) => void; icon: ReactNode; note: string }) {
    return (
        <li className="flex items-start gap-2 text-sm">
            {icon}
            <button type="button" onClick={() => onSelect(change.id)} className="min-w-0 flex-1 text-left text-link underline-offset-2 hover:underline">
                {change.titolo}
            </button>
            <span className="shrink-0 text-xs text-ink-muted">{note}</span>
        </li>
    );
}

// «Base attuale»: le modifiche promosse sono il punto di partenza di ogni nuova prova;
// le archiviate restano spente con il loro motivo; le altre sono ancora in prova.
export function BaselinePanel({ changes, onSelect, text }: { changes: Change[]; onSelect: (id: string) => void; text: Text }) {
    const { promoted, archived, trial } = baseline(changes);
    return (
        <section className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
            <div>
                <h2 className="text-base font-semibold text-ink">{text('experiments.base')}</h2>
                <p className="text-sm text-ink-muted">{text('experiments.base.note')}</p>
            </div>
            <ul className="space-y-1.5">
                {promoted.length === 0 && <li className="text-sm text-ink-muted">{text('experiments.base.none')}</li>}
                {promoted.map((change) => (
                    <BaseRow key={change.id} change={change} onSelect={onSelect}
                        icon={<CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" />}
                        note={[change.esito?.data, change.esito?.produzione].filter(Boolean).join(' · ')} />
                ))}
                {archived.map((change) => (
                    <BaseRow key={change.id} change={change} onSelect={onSelect}
                        icon={<XCircle className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden="true" />}
                        note={text('experiments.base.archived', { when: change.esito?.data ?? '' })} />
                ))}
                {trial.map((change) => (
                    <BaseRow key={change.id} change={change} onSelect={onSelect}
                        icon={<CircleDashed className="mt-0.5 h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />}
                        note={text('experiments.base.trial')} />
                ))}
            </ul>
        </section>
    );
}

// Sezione apribile: spiegazione, esempio e numeri restano sotto, a richiesta.
export function Fold({ title, children, open = false }: { title: string; children: ReactNode; open?: boolean }) {
    return (
        <details open={open} className="group rounded-card border border-line bg-surface shadow-card">
            <summary className="flex min-h-control cursor-pointer list-none items-center gap-2 px-4 py-2 text-sm font-semibold text-ink">
                <ChevronRight className="h-4 w-4 shrink-0 text-ink-muted transition-transform group-open:rotate-90" aria-hidden="true" />
                {title}
            </summary>
            <div className="space-y-4 border-t border-line p-4">{children}</div>
        </details>
    );
}
