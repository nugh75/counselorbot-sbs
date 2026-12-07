import type { ReactNode } from 'react';
import Link from 'next/link';
import { ArrowDownRight, ArrowUpRight, MessageSquareQuote } from 'lucide-react';
import type { ResearchTextKey } from '@/lib/i18n-research';
import { pairOutcome, type Change, type ChangeCard, type ChangePair, type ExampleReply } from '@/lib/research-experiments';
import { cn } from '@/lib/utils';

type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

// Scheda della modifica (Ricerca → Modifiche): cosa è stato fatto, in parole semplici,
// prima dei numeri. Testi da esperimento.json → `scheda`; «Com'è andata» dai dati.

function Section({ title, children, className }: { title: string; children: ReactNode; className?: string }) {
    return (
        <section className={cn('space-y-3 rounded-card border border-line bg-surface p-4 shadow-card', className)}>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{title}</h3>
            {children}
        </section>
    );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
    return (
        <>
            <dt className="font-semibold text-ink-muted">{label}</dt>
            <dd className="text-ink-body">{children}</dd>
        </>
    );
}

export function ChangeExplainer({ card, fallback, text }: { card: ChangeCard; fallback: string; text: Text }) {
    return (
        <Section title={text('experiments.card')}>
            <dl className="grid gap-x-4 gap-y-3 text-sm md:grid-cols-[10rem_1fr]">
                {card.problema && <Row label={text('experiments.card.problem')}>{card.problema}</Row>}
                <Row label={text('experiments.what')}>
                    {card.passi?.length ? (
                        <ol className="list-decimal space-y-1 pl-5">{card.passi.map((step) => <li key={step}>{step}</li>)}</ol>
                    ) : fallback}
                </Row>
                {card.invariato && <Row label={text('experiments.card.same')}>{card.invariato}</Row>}
                {card.dove && <Row label={text('experiments.card.where')}>{card.dove}</Row>}
                {card.attese && (
                    <Row label={text('experiments.card.expect')}>
                        <div className="grid gap-2 sm:grid-cols-2">
                            <ul className="space-y-1">
                                {(card.attese.meglio ?? []).map((item) => (
                                    <li key={item} className="flex gap-1.5"><ArrowUpRight className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" /><span><span className="sr-only">{text('experiments.card.better')}: </span>{item}</span></li>
                                ))}
                            </ul>
                            <ul className="space-y-1">
                                {(card.attese.rischi ?? []).map((item) => (
                                    <li key={item} className="flex gap-1.5"><ArrowDownRight className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden="true" /><span><span className="sr-only">{text('experiments.card.risk')}: </span>{item}</span></li>
                                ))}
                            </ul>
                        </div>
                    </Row>
                )}
                {(card.prima || card.dopo) && (
                    <Row label={text('experiments.card.variants')}>
                        <span className="font-semibold">{text('experiments.before')}</span> = {card.prima ?? '–'}
                        <span className="mx-2 text-ink-muted">·</span>
                        <span className="font-semibold">{text('experiments.after')}</span> = {card.dopo ?? '–'}
                    </Row>
                )}
            </dl>
        </Section>
    );
}

function Quote({ who, children }: { who: string; children: ReactNode }) {
    return (
        <div className="space-y-1">
            <p className="text-xs font-semibold text-ink-muted">{who}</p>
            <blockquote className="rounded-control border-l-2 border-line-strong bg-surface-sunken px-3 py-2 text-sm text-ink-body">{children}</blockquote>
        </div>
    );
}

function ReplyColumn({ title, reply, text }: { title: string; reply: ExampleReply; text: Text }) {
    return (
        <div className="space-y-2">
            <p className="text-sm font-semibold text-ink">{title}</p>
            {reply.studente && <Quote who={text('experiments.example.student')}>{reply.studente}</Quote>}
            <Quote who={text('experiments.example.counselor')}>{reply.risposta}</Quote>
        </div>
    );
}

export function ChangeExample({ card, text }: { card: ChangeCard; text: Text }) {
    const example = card.esempio;
    if (!example) return null;
    return (
        <Section title={text('experiments.example')}>
            {example.situazione && (
                <p className="flex items-start gap-1.5 text-sm text-ink-muted">
                    <MessageSquareQuote className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />{example.situazione}
                </p>
            )}
            {example.studente && <Quote who={text('experiments.example.student')}>{example.studente}</Quote>}
            {example.passaggi?.length ? (
                <ol className="list-decimal space-y-1 pl-5 text-sm text-ink-body">{example.passaggi.map((step) => <li key={step}>{step}</li>)}</ol>
            ) : null}
            {(example.prima || example.dopo) && (
                <div className="grid gap-4 md:grid-cols-2">
                    {example.prima && <ReplyColumn title={text('experiments.before')} reply={example.prima} text={text} />}
                    {example.dopo && <ReplyColumn title={text('experiments.after')} reply={example.dopo} text={text} />}
                </div>
            )}
            {example.nota && <p className="text-xs text-ink-muted">{example.nota}</p>}
        </Section>
    );
}

const pct = (value: number | null | undefined) => (typeof value === 'number' ? `${Math.round(value * 100)}%` : '–');

function PairStory({ pair, verdict, locale, text }: { pair: ChangePair; verdict: ReactNode; locale: string; text: Text }) {
    const out = pairOutcome(pair);
    const times = (x: number, digits: number) => x.toLocaleString(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
    const speed = out.speed === null ? '–'
        : out.speed > 1.05 ? text('experiments.outcome.slower', { x: times(out.speed, 2) })
            : out.speed < 0.95 ? text('experiments.outcome.faster', { x: times(1 / out.speed, 1) })
                : text('experiments.outcome.sameSpeed');
    return (
        <div className="space-y-2 rounded-control border border-line p-3">
            <div className="flex flex-wrap items-center gap-2">
                <p className="min-w-0 flex-1 text-sm font-semibold text-ink">{pair.etichetta}</p>
                {verdict}
            </div>
            <ul className="space-y-1 text-sm text-ink-body">
                {typeof pair.valori_prima.assoluto === 'number' && typeof pair.valori_dopo.assoluto === 'number' && (
                    <li>
                        <span className="font-semibold">{text('experiments.outcome.absolute')}</span>: {pair.valori_prima.assoluto.toFixed(1)} → {pair.valori_dopo.assoluto.toFixed(1)}
                    </li>
                )}
                {typeof pair.valori_prima.rotte_grave === 'number' && typeof pair.valori_dopo.rotte_grave === 'number' && (
                    <li>
                        <span className="font-semibold">{text('experiments.outcome.grave')}</span>: {pct(pair.valori_prima.rotte_grave)} → {pct(pair.valori_dopo.rotte_grave)}
                    </li>
                )}
                <li>
                    <span className="font-semibold">{text('experiments.outcome.blocked')}</span>: {pct(out.blocked.before)} → {pct(out.blocked.after)}
                    {' — '}{text(`experiments.outcome.trend.${out.blocked.trend}` as ResearchTextKey)}
                </li>
                {out.defect && (
                    <li>
                        <span className="font-semibold">«{out.defect.name}»</span>: {pct(out.defect.before)} → {pct(out.defect.after)}
                    </li>
                )}
                <li>
                    <span className="font-semibold">{text('experiments.outcome.quality')}</span>: {text(`experiments.outcome.quality.${out.quality}` as ResearchTextKey)}
                    <span className="text-ink-muted"> ({out.shares.map(pct).join(' · ')})</span>
                </li>
                <li><span className="font-semibold">{text('experiments.outcome.speed')}</span>: {speed}</li>
            </ul>
            <div className="flex flex-wrap items-center gap-2 text-xs text-ink-muted">
                <span>{text('experiments.chats', { n: pair.chat, instruments: pair.strumenti.join(', ') })}</span>
                <Link href={`/ricerca/chat?folder=${encodeURIComponent(pair.dopo)}&compare=${encodeURIComponent(pair.prima)}`}
                    className="ml-auto font-semibold text-link hover:underline">
                    {text('experiments.compareTwins')}
                </Link>
            </div>
        </div>
    );
}

export function ChangeOutcome({ change, verdict, locale, text }: { change: Change; verdict: (pair: ChangePair) => ReactNode; locale: string; text: Text }) {
    const decision = change.scheda?.decisione;
    return (
        <Section title={text('experiments.outcome')}>
            <p className="text-xs text-ink-muted">{text('experiments.outcome.note')}</p>
            <div className="grid gap-3 md:grid-cols-2">
                {change.coppie.map((pair) => <PairStory key={pair.dopo} pair={pair} verdict={verdict(pair)} locale={locale} text={text} />)}
            </div>
            {(decision?.testo || change.stato) && (
                <dl className="grid gap-x-4 gap-y-2 text-sm md:grid-cols-[10rem_1fr]">
                    <Row label={text('experiments.decision')}>
                        {decision?.stato && <span className="mr-2 rounded-full bg-surface-sunken px-2 py-0.5 text-xs font-semibold text-ink">{decision.stato}</span>}
                        {decision?.testo ?? change.stato}
                    </Row>
                </dl>
            )}
        </Section>
    );
}
