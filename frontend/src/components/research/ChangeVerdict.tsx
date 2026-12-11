import type { ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, ChevronRight, CircleDashed, CirclePause, MinusCircle, RotateCcw, XCircle } from 'lucide-react';
import type { ResearchTextKey } from '@/lib/i18n-research';
import {
    baseline,
    changePhase,
    changeState,
    endEstimate,
    intervalWords,
    isProvisional,
    knownCheck,
    modelLabels,
    pairResult,
    pairState,
    progressShare,
    type Change,
    type ChangePair,
    type ChangeState,
    type Criterion,
    type EndWindow,
    type FixMetric,
    type PairResult,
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

// Stato della scheda in alto a destra: fase e decisione («misurata · da decidere»), mai un
// verdetto. In misura il risultato provvisorio con i blocchi fatti.
export function CardStatus({ change, text }: { change: Change; text: Text }) {
    const phase = changePhase(change);
    if (phase === 'in_misura') return <ProvisionalBadge done={change.blocchi_fatti} total={change.blocchi_totali} text={text} />;
    const label = phase === 'misurata' ? text('experiments.status.misurata')
        : phase === 'decisa' && change.esito ? text('experiments.status.decisa', { esito: text(`experiments.esito.${change.esito.stato}` as ResearchTextKey) })
            : text(`experiments.phase.${phase}` as ResearchTextKey);
    return (
        <span className="inline-flex items-center rounded-control border border-line px-2 py-0.5 text-xs font-semibold uppercase tracking-wide text-ink-body">
            {label}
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

// Nome del criterio in parole semplici: il controllo del simulatore se noto, altrimenti il tipo.
export function criterionShort(criterion: Criterion, text: Text): string {
    const check = knownCheck(criterion.controllo);
    return check ? text(`experiments.check.${check}`)
        : text(`experiments.short.${criterion.tipo}` as ResearchTextKey, { defect: criterion.difetto ?? '', check: criterion.controllo ?? '' });
}

// Criterio per esteso. Metodo a tre esiti: il nome semplice e il ruolo, senza la soglia
// assoluta della regola vecchia (che non decide più). File vecchi: la regola con la soglia.
export function criterionLabel(criterion: Criterion, text: Text): string {
    if (criterion.esito !== undefined) {
        const name = criterionShort(criterion, text);
        const role = criterion.ruolo ? text(`experiments.role.${criterion.ruolo}` as ResearchTextKey) : null;
        return [name.charAt(0).toLocaleUpperCase() + name.slice(1), role].filter(Boolean).join(' · ');
    }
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

const RESULT_POSITION: Record<PairResult, number | null> = { works: 1, none: 0.5, worse: 0, fails: 0, stopped: null, unknown: null };

// Esito del modello in una parola, sul semaforo comune; neutro finché la misura non è finita.
export function ResultBadge({ result, text, neutral = false }: { result: PairResult; text: Text; neutral?: boolean }) {
    const position = neutral ? null : RESULT_POSITION[result];
    return (
        <span className="inline-flex items-center rounded-control px-2 py-0.5 text-xs font-semibold uppercase tracking-wide text-ink"
            style={{ background: position === null ? 'var(--surface-sunken)' : scaleColor(position) }}>
            {text(`experiments.model.${result}` as ResearchTextKey)}
        </span>
    );
}

// Dettagli di un modello: l'esito in una parola, poi (in piccolo) il verdetto della regola,
// con «ricalcolato» e il verdetto originale; i criteri per esteso con l'intervallo.
function PairVerdict({ pair, label, text, provisional }: { pair: ChangePair; label: string; text: Text; provisional: boolean }) {
    return (
        <div className="space-y-3 rounded-control border border-line p-3">
            <div className="flex flex-wrap items-center gap-2">
                <p className="min-w-0 flex-1 font-semibold text-ink" title={pair.etichetta}>{label}</p>
                <ResultBadge result={pairResult(pair)} text={text} neutral={provisional} />
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-ink-muted">
                <span>{text('experiments.ruleVerdict', { state: text(`experiments.state.${pairState(pair)}` as ResearchTextKey) })}</span>
                {pair.ricalcolato && <Recomputed original={pair.verdetto_originale} text={text} />}
            </div>
            <ul className="space-y-1.5 text-sm">
                {pair.criteri.map((criterion, index) => {
                    const outcome = outcomeText(criterion, text);
                    return (
                        <li key={`${criterion.tipo}-${index}`} className="flex items-start gap-2">
                            {criterion.esito !== undefined
                                ? <OutcomeMark criterion={criterion} neutral={provisional} />
                                : <Mark ok={criterion.superato ?? null} neutral={provisional} />}
                            <span className="min-w-0 flex-1 text-ink-body">
                                {criterionShort(criterion, text)}
                                {outcome && <span className="block text-xs text-ink-muted">{outcome}</span>}
                            </span>
                            <span className="shrink-0 tabular-nums font-semibold text-ink">{criterion.valore_misurato || '–'}</span>
                        </li>
                    );
                })}
            </ul>
            <div className="space-y-2">
                <p className="text-xs text-ink-muted">{text('experiments.chats', { n: pair.chat, instruments: pair.strumenti.join(', ') })}</p>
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

// «Dettagli per modello» (chiuso): qui, e solo qui, il verdetto della regola, «ricalcolato»
// e il verdetto originale; poi un riquadro per modello (o per metrica, nelle correzioni).
export function ModelDetails({ change, judge, version, locale, text }: { change: Change; judge: string; version: string; locale: string; text: Text }) {
    const provisional = isProvisional(change);
    const labels = modelLabels(change.coppie);
    return (
        <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 text-xs text-ink-muted">
                <span>{text('experiments.ruleVerdict', { state: text(`experiments.state.${changeState(change)}` as ResearchTextKey) })}</span>
                {change.ricalcolato && <Recomputed original={provisional ? null : change.verdetto_originale} text={text} />}
                {typeof change.coppie_valide === 'number' && typeof change.coppie_totali === 'number' && (
                    <span>{text('experiments.validPairs', { valid: change.coppie_valide, total: change.coppie_totali })}</span>
                )}
            </div>
            <div className="grid gap-3 md:grid-cols-2">
                {change.tipo === 'correzione'
                    ? (change.metriche ?? []).map((metric) => <MetricVerdict key={metric.difetto} metric={metric} locale={locale} text={text} />)
                    : change.coppie.map((pair, i) => <PairVerdict key={pair.dopo} pair={pair} label={labels[i]} text={text} provisional={provisional} />)}
            </div>
            {change.tipo !== 'correzione' && (
                <div className="space-y-1 text-xs text-ink-muted">
                    <p className={cn(change.regola_fissata === 'dopo' && 'text-warning')}>
                        {text('experiments.rule')}: {text(change.regola_fissata === 'prima' ? 'experiments.rule.before' : 'experiments.rule.after')}
                        {change.regola_fonte ? ` · ${change.regola_fonte}` : ''}
                    </p>
                    <p>{text('experiments.ruler', { judge, version })}</p>
                </div>
            )}
        </div>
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
