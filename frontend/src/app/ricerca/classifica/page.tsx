'use client';

import { useCallback, useMemo, useState } from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { useLiveRefresh } from '@/lib/use-live-refresh';
import {
    ABSOLUTE_DOMAIN,
    ALL_GIRI,
    EXPERIMENTS_GIRO,
    FEW_CHATS,
    FEW_PAIRS,
    UNRELIABLE_SHARE,
    WIDE_INTERVAL,
    absoluteRows,
    bestAbsolute,
    countExperimentRows,
    defaultGiro,
    discardedInGiro,
    filterRows,
    giroProgress,
    giroRows,
    settingMatrix,
    headline,
    instrumentNames,
    isReliable,
    percent,
    score,
    scoreInterval,
    shortName,
    sortRows,
    tiedLeaders,
    type ChannelFilter,
    type Giro,
    type Leaderboard,
    type LeaderboardRow,
    type Setting,
    type V3Provisional,
} from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { centredDomain, valueColor } from '@/lib/value-scale';
import {
    ChartCard,
    DimensionDots,
    GridHeatmap,
    LabeledScatter,
    SeriesLegend,
    StatusLegend,
    WinBars,
    WinHeatmap,
    type BarDatum,
    type ScatterPoint,
    type WinHeatRow,
} from '@/components/research/LeaderboardCharts';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const CHANNELS: ChannelFilter[] = ['all', 'local', 'api'];
const LIMIT = percent(UNRELIABLE_SHARE);

// Classifica dei modelli (#1141): docenti, ricercatori e admin leggono come
// vanno i modelli provati nelle chat simulate. Sola lettura; il backend
// risponde 404 quando le pagine di ricerca sono spente.
export default function ResearchLeaderboardPage() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const [load, setLoad] = useState<Load>('loading');
    const [data, setData] = useState<Leaderboard | null>(null);
    const [channel, setChannel] = useState<ChannelFilter>('all');
    const [instrument, setInstrument] = useState<string>('all');
    const [giro, setGiro] = useState<string | null>(null);

    const fetchLeaderboard = useCallback(async (silent = false): Promise<boolean> => {
        if (!silent) setLoad('loading');
        try {
            const res = await apiFetch('/api/research/leaderboard');
            if (res.status === 404) {
                setLoad('unavailable');
                return false;
            }
            if (!res.ok) {
                if (!silent) setLoad('error');
                return false;
            }
            setData(await res.json());
            setLoad('ready');
            return true;
        } catch {
            if (!silent) setLoad('error');
            return false;
        }
    }, []);
    const lastUpdated = useLiveRefresh(fetchLeaderboard);

    const instruments = useMemo(() => instrumentNames(data), [data]);
    const source = instrument === 'all' ? data?.rows : data?.instruments?.[instrument];
    // Giro scelto; all'apertura il più recente con chat (v2 dopo le correzioni delle risposte rotte).
    const defaultRound = useMemo(() => defaultGiro(data), [data]);
    const shownGiro = giro ?? defaultRound;
    const isExperimentsView = shownGiro === EXPERIMENTS_GIRO;
    const experimentCount = useMemo(() => countExperimentRows(data?.rows ?? []), [data]);
    const giroInfo = data?.giri?.find((item) => item.id === shownGiro);
    const rows = useMemo(() => sortRows(filterRows(giroRows(source ?? [], shownGiro), channel)), [source, channel, shownGiro]);
    const pickInstrument = useCallback((name: string) => {
        setInstrument(name);
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }, []);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('leaderboard.title')} subtitle={text('leaderboard.subtitle')} />
                {lastUpdated && (
                    <p className="text-xs text-ink-muted">
                        {text('live.updated', { time: lastUpdated.toLocaleTimeString(lang, { hour: '2-digit', minute: '2-digit' }) })}
                    </p>
                )}
                <Link href="/ricerca/classifica/utenti" className="text-sm font-semibold text-link hover:underline">
                    {text('source.user')} →
                </Link>
                {load === 'loading' && <SkeletonEntryList rows={3} />}
                {load === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {load === 'error' && (
                    <Callout variant="danger">
                        <p>{text('evaluations.loadError')}</p>
                        <Button variant="secondary" size="sm" className="mt-2" onClick={() => void fetchLeaderboard()}>
                            {text('evaluations.retry')}
                        </Button>
                    </Callout>
                )}
                {load === 'ready' && data && !data.available && <Callout>{text('leaderboard.missing')}</Callout>}
                {load === 'ready' && data?.available && (
                    <>
                        <div className="flex flex-wrap items-center gap-3">
                            {(data.giri?.length ?? 0) > 0 && <GiroSwitch giro={shownGiro} giri={data.giri ?? []} onChange={setGiro} text={text} />}
                            {experimentCount > 0 && (
                                <button
                                    type="button"
                                    aria-pressed={isExperimentsView}
                                    onClick={() => setGiro(isExperimentsView ? defaultRound : EXPERIMENTS_GIRO)}
                                    className={cn(
                                        'min-h-8 rounded-control border border-line px-4 text-sm',
                                        isExperimentsView ? 'border-brand bg-brand text-ink-on-brand' : 'bg-surface text-ink-body hover:bg-surface-sunken',
                                    )}
                                >
                                    {text('leaderboard.giro.experimentsFilter', { n: experimentCount })}
                                </button>
                            )}
                            <ChannelSwitch channel={channel} onChange={setChannel} text={text} />
                            {instruments.length > 0 && (
                                <InstrumentSwitch instrument={instrument} names={instruments} onChange={setInstrument} text={text} />
                            )}
                        </div>
                        {isExperimentsView ? (
                            <Callout title={text('leaderboard.giro.experimentsCalloutTitle')}>
                                <p>{text('leaderboard.giro.experimentsCalloutBody')}</p>
                                <div className="mt-2 flex flex-wrap gap-4 text-xs font-semibold">
                                    <Link href="/ricerca/modifiche" className="text-link hover:underline">
                                        {text('leaderboard.giro.experimentsGoChanges')}
                                    </Link>
                                    <Link href="/ricerca/chat?giro=twins" className="text-link hover:underline">
                                        {text('leaderboard.giro.experimentsGoChats')}
                                    </Link>
                                </div>
                            </Callout>
                        ) : experimentCount > 0 && (
                            <p className="text-xs text-ink-muted">
                                {text('leaderboard.giro.experimentsExcludedNote', { n: experimentCount })}{' '}
                                <button
                                    type="button"
                                    onClick={() => setGiro(EXPERIMENTS_GIRO)}
                                    className="font-semibold text-link hover:underline"
                                >
                                    {text('leaderboard.giro.experimentsShowAction')}
                                </button>
                            </p>
                        )}
                        {giroInfo && <GiroSummary giro={giroInfo} text={text} />}
                        {giroInfo?.comparabile === false && (
                            <Callout variant="warning">{text('leaderboard.giro.nonComparable')}</Callout>
                        )}
                        {instrument !== 'all' && <Callout>{text('leaderboard.instrument.only', { name: instrument })}</Callout>}
                        {giroInfo && <ModelSettingMatrix rows={rows} giro={instrument === 'all' && channel !== 'api' ? giroInfo : undefined} text={text} />}
                        {giroInfo && (
                            <p className="text-xs text-ink-muted">
                                {text('leaderboard.giro.twinsNote')}{' '}
                                <Link href="/ricerca/modifiche" className="font-semibold text-link hover:underline">
                                    {text('leaderboard.giro.twinsLink')}
                                </Link>
                            </p>
                        )}
                        {rows.length === 0 ? (
                            !giroInfo && <Callout>{text('leaderboard.noRows')}</Callout>
                        ) : (
                            <>
                                {!giroInfo && <ModelSettingMatrix rows={rows} text={text} />}
                                {!isExperimentsView && <GiroHeadline rows={rows} text={text} />}
                                {!isExperimentsView && <RoundDeltaPanel rows={rows} text={text} />}
                                {!isExperimentsView && <V3QualityPanel
                                    rows={rows}
                                    v3Ready={Boolean(data.v3_stato?.tarata)}
                                    provisional={instrument === 'all' || instrument === data.v3_provvisoria?.strumento ? data.v3_provvisoria : undefined}
                                    text={text}
                                />}
                                <div className="grid gap-4 xl:grid-cols-2">
                                    <SeverityTable rows={rows} text={text} />
                                    <SpeedAbsolute rows={rows} text={text} />
                                </div>
                                <details className="group rounded-card border border-line bg-surface p-4 shadow-card">
                                    <summary className="cursor-pointer text-base font-semibold text-ink">{text('leaderboard.details')}</summary>
                                    <p className="mt-1 text-sm text-ink-muted">{text('leaderboard.details.note')}</p>
                                    <div className="mt-4 space-y-6">
                                        <Headline rows={rows} text={text} />
                                        <AbsoluteRanking rows={rows} text={text} />
                                        {instrument === 'all' && instruments.length > 0 && data.instruments && (
                                            <InstrumentChart rows={rows} instruments={instruments} byInstrument={data.instruments} onPick={pickInstrument} text={text} />
                                        )}
                                        <div className="grid gap-4 xl:grid-cols-2">
                                            <QualityReliability rows={rows} text={text} />
                                            <WinsChart rows={rows} text={text} />
                                            <DimensionsChart rows={rows} text={text} />
                                            <SpeedQuality rows={rows} text={text} />
                                        </div>
                                        <GridChart rows={rows} text={text} />
                                        <CostTable rows={rows} lang={lang} text={text} />
                                        <LeaderboardTable rows={rows} text={text} />
                                    </div>
                                </details>
                            </>
                        )}
                        <HowToRead data={data} text={text} />
                    </>
                )}
            </section>
        </div>
    );
}

function GiroSwitch({ giro, giri, onChange, text }: { giro: string; giri: Giro[]; onChange: (value: string) => void; text: Text }) {
    const options = [...giri.map((item) => ({ id: item.id, label: item.titolo })), { id: ALL_GIRI, label: text('leaderboard.giro.all') }];
    return (
        <div role="group" aria-label={text('leaderboard.giro')} className="inline-flex flex-wrap rounded-control border border-line bg-surface p-1">
            {options.map((option) => (
                <button
                    key={option.id}
                    type="button"
                    aria-pressed={giro === option.id}
                    onClick={() => onChange(option.id)}
                    className={cn(
                        'min-h-8 rounded-control px-4 text-sm',
                        giro === option.id ? 'bg-brand text-ink-on-brand' : 'text-ink-body hover:bg-surface-sunken',
                    )}
                >
                    {option.label}
                </button>
            ))}
        </div>
    );
}

// Testa del giro: cosa cambia rispetto al precedente, quante chat sono fatte ed eventuali varianti scartate.
function GiroSummary({ giro, text }: { giro: Giro; text: Text }) {
    const { done, planned } = giroProgress(giro);
    const share = planned ? Math.round((done / planned) * 100) : 0;
    const discarded = discardedInGiro(giro);
    return (
        <Card title={giro.data ? `${giro.titolo} · ${giro.data}` : giro.titolo}>
            {giro.descrizione && <p className="text-sm text-ink-body">{giro.descrizione}</p>}
            {planned > 0 && (
                <div className="flex items-center gap-3 text-sm">
                    <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-surface-sunken" role="progressbar" aria-label={text('leaderboard.giro.progress')}
                        aria-valuemin={0} aria-valuemax={planned} aria-valuenow={done}>
                        <div className="h-full rounded-full bg-brand" style={{ width: `${share}%` }} />
                    </div>
                    <span className="shrink-0 tabular-nums text-ink-body">{text('leaderboard.giro.done', { done, planned })}</span>
                </div>
            )}
            {discarded.length > 0 && (
                <ul className="space-y-1 text-xs text-ink-muted">
                    <li className="font-semibold text-ink-body">{text('leaderboard.giro.discarded')}</li>
                    {discarded.map((item) => (
                        <li key={item.folder} className="pl-2">
                            <Link href={`/ricerca/chat?folder=${encodeURIComponent(item.folder)}`} className="font-semibold text-link hover:underline">
                                {item.folder}
                            </Link>
                            {` — ${item.motivo}`}
                        </li>
                    ))}
                </ul>
            )}
        </Card>
    );
}

// Frase in testa al giro: dichiara vincitore chiaro, pari merito statistico o classifica provvisoria.
function GiroHeadline({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const { leaders, provisional } = tiedLeaders(rows);
    if (leaders.length === 0) {
        const best = bestAbsolute(rows);
        return (
            <Callout variant={best ? 'success' : 'warning'}>
                <p>{best
                    ? text('leaderboard.giro.best', { name: best.variante, score: (best.assoluto ?? 0).toFixed(1), grave: percent(best.rotte_grave, 1), blocked: percent(best.bloccanti, 1) })
                    : text('leaderboard.giro.none', { n: FEW_CHATS, limit: LIMIT })}</p>
            </Callout>
        );
    }
    if (provisional) {
        const top = leaders[0];
        return (
            <Callout variant="warning">
                <p>{text('leaderboard.giro.provisional', {
                    n: FEW_CHATS,
                    name: leaders.length > 1 ? leaders.map(shortName).join(' · ') : top.variante,
                    score: (top.assoluto ?? 0).toFixed(1),
                    grave: percent(top.rotte_grave, 1),
                })}</p>
            </Callout>
        );
    }
    if (leaders.length > 1) {
        return (
            <Callout>
                <p>{text('leaderboard.giro.tie', { names: leaders.map((r) => `${shortName(r)} (${(r.assoluto ?? 0).toFixed(1)})`).join(' · ') })}</p>
            </Callout>
        );
    }
    const best = leaders[0];
    return (
        <Callout variant="success">
            <p>{text('leaderboard.giro.best', { name: best.variante, score: (best.assoluto ?? 0).toFixed(1), grave: percent(best.rotte_grave, 1), blocked: percent(best.bloccanti, 1) })}</p>
        </Callout>
    );
}

const SETTING_KEYS: Record<Setting, ResearchTextKey> = {
    off: 'leaderboard.setting.off',
    on: 'leaderboard.setting.on',
    'off-lettura': 'leaderboard.setting.offReading',
    'on-lettura': 'leaderboard.setting.onReading',
};

const DELTA_DOMAIN = centredDomain(0, 12);

// Matrice modello × impostazione: tabella desktop + card impilate su mobile senza scroll orizzontale.
function ModelSettingMatrix({ rows, giro, text }: { rows: LeaderboardRow[]; giro?: Giro; text: Text }) {
    const matrix = settingMatrix(rows, giro);
    if (matrix.rows.length === 0) return null;
    const model = (name: string) => name.replace(/_latest$/, '').replace(/_/g, ' ');
    const { leaders } = tiedLeaders(rows);
    const tiedSet = new Set(leaders.length > 1 ? leaders.map((r) => r.variante) : []);

    const renderCell = (setting: Setting, cell?: { row?: LeaderboardRow; progress?: { fatti: number; previsti: number; fermati?: number; motivo?: string } }) => {
        const row = cell?.row;
        const value = typeof row?.assoluto === 'number' ? row.assoluto : null;
        const few = (row?.chat ?? 0) < FEW_CHATS;
        const delta = row?.confronto_giro?.delta_assoluto;
        const stopped = (cell?.progress?.fermati ?? 0) > 0;
        const folder = row?.cartella ?? null;
        return (
            <>
                {value !== null ? (
                    <div className={cn('space-y-1', few && 'opacity-75')}>
                        <div className="flex flex-wrap items-baseline gap-1.5">
                            <strong className="tabular-nums text-ink">{value.toFixed(1)}</strong>
                            {typeof row?.assoluto_min === 'number' && typeof row?.assoluto_max === 'number' && (
                                <span className="text-xs tabular-nums text-ink-muted">({Math.round(row.assoluto_min)}–{Math.round(row.assoluto_max)})</span>
                            )}
                            {row && tiedSet.has(row.variante) && (
                                <span className="rounded-control bg-surface-sunken px-1.5 py-0.5 text-[11px] font-semibold text-ink-body">
                                    {text('leaderboard.giro.tieBadge')}
                                </span>
                            )}
                            {typeof delta === 'number' && (
                                <span className="rounded-control px-1.5 py-0.5 text-[11px] font-semibold tabular-nums text-ink"
                                    style={{ background: valueColor(delta, DELTA_DOMAIN) }}>
                                    {text('leaderboard.delta.vsV1', { delta: delta > 0 ? `+${delta.toFixed(1)}` : delta.toFixed(1) })}
                                </span>
                            )}
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-surface-sunken" aria-hidden="true">
                            <div className="h-full rounded-full" style={{ width: `${Math.max(0, Math.min(100, value))}%`, background: valueColor(value, ABSOLUTE_DOMAIN) }} />
                        </div>
                    </div>
                ) : (
                    <span className="text-ink-muted">{cell?.progress ? text('leaderboard.matrix.waiting') : '–'}</span>
                )}
                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs tabular-nums text-ink-muted">
                    <span>
                        {stopped && cell?.progress
                            ? text('leaderboard.matrix.discarded', { done: cell.progress.fatti, planned: cell.progress.previsti })
                            : cell?.progress
                                ? text('leaderboard.matrix.progress', { done: cell.progress.fatti, planned: cell.progress.previsti })
                                : row ? text('leaderboard.matrix.chats', { n: row.chat ?? 0 }) : ''}
                    </span>
                    {folder && (
                        <Link href={`/ricerca/chat?folder=${encodeURIComponent(folder)}`} className="ml-auto font-semibold text-link hover:underline">
                            {text('leaderboard.matrix.openChats')}
                        </Link>
                    )}
                </div>
            </>
        );
    };

    return (
        <Card title={text('leaderboard.matrix')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.matrix.note', { n: FEW_CHATS })}</p>
            <div className="hidden overflow-x-auto md:block" tabIndex={0}>
                <table className="w-full border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text('leaderboard.matrix.model')}</th>
                            {matrix.settings.map((setting) => (
                                <th key={setting} scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text(SETTING_KEYS[setting])}</th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {matrix.rows.map((entry) => (
                            <tr key={entry.id}>
                                <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">
                                    {model(entry.modello)}
                                    {entry.prova && <span className="block text-xs font-normal text-ink-muted">{text('leaderboard.matrix.prova', { name: entry.prova })}</span>}
                                </th>
                                {matrix.settings.map((setting) => (
                                    <td key={setting} className="min-w-44 border-b border-line px-3 py-2 align-top">
                                        {renderCell(setting, entry.cells[setting])}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
            <ul className="space-y-3 md:hidden">
                {matrix.rows.map((entry) => (
                    <li key={entry.id} className="space-y-2 rounded-control border border-line bg-surface-raised p-3">
                        <p className="font-semibold text-ink">
                            {model(entry.modello)}
                            {entry.prova && <span className="ml-2 text-xs font-normal text-ink-muted">{text('leaderboard.matrix.prova', { name: entry.prova })}</span>}
                        </p>
                        <div className="grid gap-2 sm:grid-cols-2">
                            {matrix.settings.map((setting) => {
                                const cell = entry.cells[setting];
                                if (!cell) return null;
                                return (
                                    <div key={setting} className="rounded-control border border-line bg-surface p-2 text-sm">
                                        <p className="mb-1 text-xs font-semibold text-ink-muted">{text(SETTING_KEYS[setting])}</p>
                                        {renderCell(setting, cell)}
                                    </div>
                                );
                            })}
                        </div>
                    </li>
                ))}
            </ul>
        </Card>
    );
}

// Confronto tra giri (v2 - v1 sulle sole chat condivise dalla stessa variante).
function RoundDeltaPanel({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const withDelta = rows.filter((r) => r.confronto_giro && typeof r.confronto_giro.delta_assoluto === 'number');
    if (withDelta.length === 0) return null;
    const ordered = [...withDelta].sort((a, b) => (b.confronto_giro?.delta_assoluto ?? 0) - (a.confronto_giro?.delta_assoluto ?? 0));
    const head = 'border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted';
    return (
        <Card title={text('leaderboard.delta.title')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.delta.note')}</p>
            <div className="hidden overflow-x-auto md:block" tabIndex={0}>
                <table className="w-full border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className={cn(head, 'text-left')}>{text('leaderboard.col.variant')}</th>
                            <th scope="col" className={head}>{text('leaderboard.delta.common')}</th>
                            <th scope="col" className={head}>{text('leaderboard.delta.before')}</th>
                            <th scope="col" className={head}>{text('leaderboard.delta.now')}</th>
                            <th scope="col" className={head}>{text('leaderboard.delta.diff')}</th>
                            <th scope="col" className={head}>{text('leaderboard.delta.graveDiff')}</th>
                            <th scope="col" className={head} />
                        </tr>
                    </thead>
                    <tbody>
                        {ordered.map((row) => {
                            const c = row.confronto_giro!;
                            const d = c.delta_assoluto ?? 0;
                            const dg = c.delta_grave ?? 0;
                            return (
                                <tr key={row.variante}>
                                    <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">{shortName(row)}</th>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums">{c.chat_comuni}</td>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums">{c.assoluto_prima?.toFixed(1) ?? '–'}</td>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums">{c.assoluto_ora?.toFixed(1) ?? '–'}</td>
                                    <td className="border-b border-line px-3 py-2 text-right font-semibold tabular-nums text-ink"
                                        style={{ background: valueColor(d, DELTA_DOMAIN) }}>
                                        {d > 0 ? `+${d.toFixed(1)}` : d.toFixed(1)}
                                        {typeof c.delta_min === 'number' && typeof c.delta_max === 'number' && (
                                            <span className="ml-1 text-xs font-normal text-ink-muted">({c.delta_min > 0 ? `+${Math.round(c.delta_min)}` : Math.round(c.delta_min)}..{c.delta_max > 0 ? `+${Math.round(c.delta_max)}` : Math.round(c.delta_max)})</span>
                                        )}
                                    </td>
                                    <td className="border-b border-line px-3 py-2 text-right tabular-nums"
                                        style={{ background: valueColor(dg, centredDomain(0, 0.1, true)) }}>
                                        {dg > 0 ? `+${(dg * 100).toFixed(1)}%` : `${(dg * 100).toFixed(1)}%`}
                                    </td>
                                    <td className="border-b border-line px-3 py-2 text-right">
                                        {row.cartella && (
                                            <Link href={`/ricerca/chat?folder=${encodeURIComponent(row.cartella)}&compare=${encodeURIComponent(c.cartella_precedente)}`}
                                                className="text-xs font-semibold text-link hover:underline">
                                                {text('leaderboard.delta.compare')}
                                            </Link>
                                        )}
                                    </td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
            <ul className="space-y-2 md:hidden">
                {ordered.map((row) => {
                    const c = row.confronto_giro!;
                    const d = c.delta_assoluto ?? 0;
                    return (
                        <li key={row.variante} className="space-y-1 rounded-control border border-line bg-surface-raised p-3 text-sm">
                            <div className="flex items-center gap-2">
                                <span className="min-w-0 flex-1 font-semibold text-ink">{shortName(row)}</span>
                                <span className="rounded-control px-2 py-0.5 text-xs font-semibold tabular-nums text-ink"
                                    style={{ background: valueColor(d, DELTA_DOMAIN) }}>
                                    {d > 0 ? `+${d.toFixed(1)}` : d.toFixed(1)}
                                </span>
                            </div>
                            <p className="text-xs tabular-nums text-ink-muted">
                                {c.assoluto_prima?.toFixed(1) ?? '–'} → {c.assoluto_ora?.toFixed(1) ?? '–'} · {c.chat_comuni} {text('leaderboard.delta.common').toLowerCase()}
                            </p>
                            {row.cartella && (
                                <Link href={`/ricerca/chat?folder=${encodeURIComponent(row.cartella)}&compare=${encodeURIComponent(c.cartella_precedente)}`}
                                    className="inline-block text-xs font-semibold text-link hover:underline">
                                    {text('leaderboard.delta.compare')}
                                </Link>
                            )}
                        </li>
                    );
                })}
            </ul>
            <p className="text-xs">
                <Link href="/ricerca/modifiche" className="font-semibold text-link hover:underline">{text('leaderboard.delta.changesLink')}</Link>
            </p>
        </Card>
    );
}

function V3QualityPanel({ rows, v3Ready, provisional, text }: {
    rows: LeaderboardRow[];
    v3Ready: boolean;
    provisional?: V3Provisional;
    text: Text;
}) {
    const v3Rows = rows.flatMap((row) => {
        const sample = row.cartella && row.giro === provisional?.giro ? provisional?.varianti[row.cartella] : undefined;
        const areas = v3Ready ? row.aree_v3 : sample?.aree;
        return typeof areas?.totale === 'number' ? [{ row, areas, sample }] : [];
    });
    const showProvisional = !v3Ready && provisional && v3Rows.length > 0;
    if (v3Rows.length === 0) {
        return (
            <Card title={text('leaderboard.v3.title')}>
                <p className="text-sm text-ink-body">{text(v3Ready ? 'leaderboard.v3.noScores' : 'leaderboard.v3.uncalibrated')}</p>
                {!v3Ready && (
                    <Link href="/ricerca/valutazioni" className="text-sm font-semibold text-link hover:underline">{text('leaderboard.v3.goEval')}</Link>
                )}
            </Card>
        );
    }
    const cols: { key: 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'totale'; label: ResearchTextKey }[] = [
        { key: 'A', label: 'leaderboard.v3.A' },
        { key: 'B', label: 'leaderboard.v3.B' },
        { key: 'C', label: 'leaderboard.v3.C' },
        { key: 'D', label: 'leaderboard.v3.D' },
        { key: 'E', label: 'leaderboard.v3.E' },
        { key: 'F', label: 'leaderboard.v3.F' },
        { key: 'totale', label: 'leaderboard.v3.total' },
    ];
    const head = 'border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted';
    return (
        <Card title={text('leaderboard.v3.title')}>
            {showProvisional && (
                <Callout title={text('leaderboard.v3.provisionalTitle', { author: provisional.autore })}>
                    <p>{text('leaderboard.v3.provisional', { date: provisional.data, instrument: provisional.strumento, round: provisional.giro, n: provisional.risposte, total: provisional.previste })}</p>
                    <Link href={`/ricerca/documentazione?doc=${encodeURIComponent(provisional.metodo)}`} className="text-sm font-semibold text-link hover:underline">
                        {text('leaderboard.v3.method')} →
                    </Link>
                </Callout>
            )}
            <div className="overflow-x-auto" tabIndex={0}>
                <table className="w-full border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className={cn(head, 'text-left')}>{text('leaderboard.col.variant')}</th>
                            {showProvisional && <th scope="col" className={head}>{text('leaderboard.v3.sample')}</th>}
                            {cols.map((col) => <th key={col.key} scope="col" className={head}>{text(col.label)}</th>)}
                        </tr>
                    </thead>
                    <tbody>
                        {v3Rows.map(({ row, areas, sample }) => (
                            <tr key={row.cartella ?? row.variante}>
                                <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">{shortName(row)}</th>
                                {showProvisional && <td className="border-b border-line px-3 py-2 text-right tabular-nums">{sample?.n}</td>}
                                {cols.map((col) => {
                                    const val = areas[col.key];
                                    const count = showProvisional ? sample?.n_aree[col.key] : undefined;
                                    return (
                                        <td key={col.key} className="border-b border-line px-3 py-2 text-right tabular-nums"
                                            style={typeof val === 'number' ? { background: valueColor(val, ABSOLUTE_DOMAIN) } : undefined}>
                                            {typeof val === 'number' ? val.toFixed(1) : '–'}
                                            {!!count && <span className="ml-1 text-xs text-ink-muted">{text('leaderboard.v3.n', { n: count })}</span>}
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </Card>
    );
}

// Soglie fisse delle rotture (meno è meglio): verde a 0, rosso dal valore indicato in su.
const SEVERITY_DOMAINS = {
    rotte_grave: { min: 0, max: 0.05, lowerIsBetter: true },
    rotte_media: { min: 0, max: 0.15, lowerIsBetter: true },
    rotte_lieve: { min: 0, max: 0.1, lowerIsBetter: true },
    bloccanti: { min: 0, max: UNRELIABLE_SHARE, lowerIsBetter: true },
} as const;

function SeverityTable({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const columns: { key: keyof typeof SEVERITY_DOMAINS; label: ResearchTextKey; severityParam: string }[] = [
        { key: 'rotte_grave', label: 'leaderboard.severity.grave', severityParam: 'grave' },
        { key: 'rotte_media', label: 'leaderboard.severity.media', severityParam: 'media' },
        { key: 'rotte_lieve', label: 'leaderboard.severity.lieve', severityParam: 'lieve' },
        { key: 'bloccanti', label: 'leaderboard.severity.total', severityParam: 'any' },
    ];
    const ordered = [...rows].sort((a, b) => (a.rotte_grave ?? a.bloccanti ?? 1) - (b.rotte_grave ?? b.bloccanti ?? 1) || (a.bloccanti ?? 1) - (b.bloccanti ?? 1));
    const head = 'border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted';
    return (
        <Card title={text('leaderboard.severity')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.severity.note')}</p>
            <div className="hidden overflow-x-auto sm:block" tabIndex={0}>
                <table className="w-full border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className={cn(head, 'text-left')}>{text('leaderboard.col.variant')}</th>
                            {columns.map((column) => <th key={column.key} scope="col" className={head}>{text(column.label)}</th>)}
                        </tr>
                    </thead>
                    <tbody>
                        {ordered.map((row) => {
                            const causes = Object.entries(row.difetti ?? {}).slice(0, 3);
                            return (
                                <tr key={row.variante}>
                                    <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">
                                        {shortName(row)}
                                        {causes.length > 0 && row.cartella && (
                                            <div className="mt-1 flex flex-wrap gap-1 font-normal">
                                                {causes.map(([cause, share]) => (
                                                    <Link
                                                        key={cause}
                                                        href={`/ricerca/chat?folder=${encodeURIComponent(row.cartella!)}&defect=${encodeURIComponent(cause)}`}
                                                        className="rounded-control border border-line bg-surface-sunken px-1.5 py-0.5 text-[11px] text-link hover:underline"
                                                    >
                                                        {cause} {percent(share, 1)}
                                                    </Link>
                                                ))}
                                            </div>
                                        )}
                                    </th>
                                    {columns.map((column) => {
                                        const value = row[column.key];
                                        const linkable = typeof value === 'number' && value > 0 && row.cartella;
                                        return (
                                            <td key={column.key} className="border-b border-line px-3 py-2 text-right align-top tabular-nums"
                                                style={typeof value === 'number' ? { background: valueColor(value, SEVERITY_DOMAINS[column.key]) } : undefined}>
                                                {linkable ? (
                                                    <Link href={`/ricerca/chat?folder=${encodeURIComponent(row.cartella!)}&severity=${column.severityParam}`}
                                                        className="font-semibold text-ink underline decoration-dotted underline-offset-2 hover:text-link">
                                                        {percent(value, 1)}
                                                    </Link>
                                                ) : percent(value, 1)}
                                            </td>
                                        );
                                    })}
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>
            <ul className="space-y-2 sm:hidden">
                {ordered.map((row) => (
                    <li key={row.variante} className="space-y-1.5 rounded-control border border-line bg-surface-raised p-3 text-sm">
                        <p className="font-semibold text-ink">{shortName(row)}</p>
                        <div className="grid grid-cols-4 gap-1.5 text-center text-xs tabular-nums">
                            {columns.map((column) => {
                                const value = row[column.key];
                                return (
                                    <div key={column.key} className="rounded-control border border-line p-1"
                                        style={typeof value === 'number' ? { background: valueColor(value, SEVERITY_DOMAINS[column.key]) } : undefined}>
                                        <span className="block text-[10px] text-ink-muted">{text(column.label)}</span>
                                        {typeof value === 'number' && value > 0 && row.cartella ? (
                                            <Link href={`/ricerca/chat?folder=${encodeURIComponent(row.cartella)}&severity=${column.severityParam}`}
                                                className="font-semibold text-ink underline">
                                                {percent(value, 1)}
                                            </Link>
                                        ) : <span>{percent(value, 1)}</span>}
                                    </div>
                                );
                            })}
                        </div>
                    </li>
                ))}
            </ul>
        </Card>
    );
}

// Velocità contro punteggio assoluto: in alto a sinistra le varianti buone e rapide.
function SpeedAbsolute({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const points: ScatterPoint[] = rows
        .filter((row) => typeof row.assoluto === 'number' && typeof row.secondi_risposta === 'number')
        .map((row) => ({
            id: row.variante, label: shortName(row), x: row.secondi_risposta ?? 0, y: row.assoluto ?? 0,
            yLow: row.assoluto_min ?? undefined, yHigh: row.assoluto_max ?? undefined, reliable: isReliable(row),
            tooltip: [row.variante, `${text('leaderboard.col.absolute')}: ${absoluteText(row)}`, `${text('leaderboard.axis.seconds')}: ${(row.secondi_risposta ?? 0).toFixed(1)}`,
                `${text('leaderboard.axis.blocked')}: ${percent(row.bloccanti, 1)}`, `${text('leaderboard.col.chats')}: ${row.chat ?? '–'}`],
        }));
    const top = Math.max(10, ...points.map((point) => point.x));
    const step = top > 60 ? 20 : top > 30 ? 10 : 5;
    return (
        <ChartCard title={text('leaderboard.speedAbsolute')} note={text('leaderboard.speedAbsolute.note')} legend={statusLegend(text)} {...cardProps(text)}>
            {(expanded) => (
                <LabeledScatter
                    points={points} xMax={Math.ceil(top / step) * step} xStep={step} xUnit=" s" yUnit="" expanded={expanded} ariaLabel={text('leaderboard.speedAbsolute')}
                    xLabel={text('leaderboard.axis.seconds')} yLabel={text('leaderboard.col.absolute')}
                />
            )}
        </ChartCard>
    );
}

function ChannelSwitch({ channel, onChange, text }: { channel: ChannelFilter; onChange: (value: ChannelFilter) => void; text: Text }) {
    return (
        <div role="group" aria-label={text('leaderboard.filter')} className="inline-flex rounded-control border border-line bg-surface p-1">
            {CHANNELS.map((value) => (
                <button
                    key={value}
                    type="button"
                    aria-pressed={channel === value}
                    onClick={() => onChange(value)}
                    className={cn(
                        'min-h-8 rounded-control px-4 text-sm',
                        channel === value ? 'bg-brand text-ink-on-brand' : 'text-ink-body hover:bg-surface-sunken',
                    )}
                >
                    {text(`leaderboard.filter.${value}` as ResearchTextKey)}
                </button>
            ))}
        </div>
    );
}

function InstrumentSwitch({ instrument, names, onChange, text }: { instrument: string; names: string[]; onChange: (value: string) => void; text: Text }) {
    const options = ['all', ...names];
    return (
        <div role="group" aria-label={text('leaderboard.instrument')} className="flex max-w-full flex-wrap gap-1 rounded-control border border-line bg-surface p-1">
            {options.map((value) => (
                <button
                    key={value}
                    type="button"
                    aria-pressed={instrument === value}
                    onClick={() => onChange(value)}
                    className={cn(
                        'min-h-8 rounded-control px-3 text-sm',
                        instrument === value ? 'bg-brand text-ink-on-brand' : 'text-ink-body hover:bg-surface-sunken',
                    )}
                >
                    {value === 'all' ? text('leaderboard.instrument.all') : value}
                </button>
            ))}
        </div>
    );
}

function InstrumentChart({ rows, instruments, byInstrument, onPick, text }: {
    rows: LeaderboardRow[];
    instruments: string[];
    byInstrument: Record<string, LeaderboardRow[]>;
    onPick: (name: string) => void;
    text: Text;
}) {
    const heat: WinHeatRow[] = rows.map((row) => ({
        id: row.variante,
        label: shortName(row),
        cells: Object.fromEntries(instruments.map((name) => {
            const match = byInstrument[name]?.find((other) => other.variante === row.variante);
            const value = match ? score(match) : null;
            const range = match ? scoreInterval(match) : null;
            // Con una sola situazione il bootstrap dà un intervallo nullo: contano anche i confronti.
            const uncertain = (range !== null && range[1] - range[0] > WIDE_INTERVAL) || (match?.confronti ?? 0) < FEW_PAIRS;
            return [name, match && value !== null ? { value: value * 100, pairs: match.confronti ?? 0, uncertain } : undefined];
        })),
    }));
    return (
        <ChartCard title={text('leaderboard.byInstrument')} note={text('leaderboard.byInstrument.note', { n: Math.round(WIDE_INTERVAL * 100), few: FEW_PAIRS })} {...cardProps(text)}>
            {(expanded) => (
                <WinHeatmap
                    rows={heat} columns={instruments} few={FEW_PAIRS} expanded={expanded} onPick={onPick}
                    modelLabel={text('leaderboard.col.variant')} pairsLabel={(n) => text('leaderboard.byInstrument.pairs', { n })}
                />
            )}
        </ChartCard>
    );
}

function Headline({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const { bestReliable, strongest } = headline(rows);
    const values = (row: LeaderboardRow) => ({ name: row.variante, wins: percent(score(row)), blocked: percent(row.bloccanti) });
    return (
        <Callout variant={bestReliable ? 'success' : 'warning'}>
            <p>{bestReliable ? text('leaderboard.headline.best', values(bestReliable)) : text('leaderboard.headline.none', { limit: LIMIT })}</p>
            {strongest && <p className="mt-1">{text('leaderboard.headline.strongest', values(strongest))}</p>}
        </Callout>
    );
}

// Classifica assoluta: voto 0-100 di ogni modello sulle sue sole risposte, su soglie fisse
// (docs/design.md §2.9), con l'intervallo al 95%; sotto FEW_CHATS chat la riga è attenuata.
function absoluteText(row: LeaderboardRow): string {
    if (typeof row.assoluto !== 'number') return '–';
    const range = typeof row.assoluto_min === 'number' && typeof row.assoluto_max === 'number'
        ? ` (${Math.round(row.assoluto_min)}–${Math.round(row.assoluto_max)})` : '';
    return `${row.assoluto.toFixed(1)}${range}`;
}

function AbsoluteRanking({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const ranked = absoluteRows(rows);
    if (ranked.length === 0) return null;
    return (
        <Card title={text('leaderboard.absolute')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.absolute.note')}</p>
            <ol className="space-y-2">
                {ranked.map((row, index) => {
                    const value = row.assoluto ?? 0;
                    const few = (row.chat ?? 0) < FEW_CHATS;
                    return (
                        <li key={row.variante} className={cn('grid gap-1 text-sm sm:grid-cols-[2rem_minmax(0,20rem)_1fr] sm:items-center sm:gap-3', few && 'text-ink-muted')}>
                            <span className="hidden tabular-nums text-ink-muted sm:block">{index + 1}</span>
                            <span className="min-w-0 truncate font-semibold text-ink" title={row.variante}>
                                <span className="tabular-nums text-ink-muted sm:hidden">{index + 1}. </span>{row.variante}
                            </span>
                            <div className="flex min-w-0 items-center gap-2">
                                <div className="h-3 flex-1 overflow-hidden rounded-full bg-surface-sunken" role="meter" aria-label={row.variante}
                                    aria-valuemin={0} aria-valuemax={100} aria-valuenow={value}>
                                    <div className="h-full rounded-full" style={{ width: `${Math.max(0, Math.min(100, value))}%`, background: valueColor(value, ABSOLUTE_DOMAIN) }} />
                                </div>
                                <span className="flex w-48 shrink-0 items-center gap-2 tabular-nums text-ink-body">
                                    <strong className="text-ink">{value.toFixed(1)}</strong>
                                    {typeof row.assoluto_min === 'number' && typeof row.assoluto_max === 'number' && (
                                        <span className="text-xs text-ink-muted">({Math.round(row.assoluto_min)}–{Math.round(row.assoluto_max)})</span>
                                    )}
                                    {few && <span className="ml-auto rounded-control bg-surface-sunken px-1.5 py-0.5 text-xs">{text('leaderboard.absolute.few')}</span>}
                                </span>
                            </div>
                        </li>
                    );
                })}
            </ol>
        </Card>
    );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
    return (
        <section className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
            <h2 className="text-base font-semibold text-ink">{title}</h2>
            {children}
        </section>
    );
}

function cardProps(text: Text) {
    return { expandLabel: text('leaderboard.expand'), closeLabel: text('leaderboard.close') };
}

function statusLegend(text: Text) {
    return <StatusLegend reliable={text('leaderboard.legend.reliable')} unreliable={text('leaderboard.legend.unreliable', { limit: LIMIT })} />;
}

const pct = (value: number | null | undefined) => Math.round((value ?? 0) * 1000) / 10;

function interval(low: number | null | undefined, high: number | null | undefined): [number, number] | null {
    return typeof low === 'number' && typeof high === 'number' ? [low, high] : null;
}

function withInterval(value: number | null | undefined, range: [number, number] | null): string {
    const main = percent(value, 1);
    return range ? `${main} (${percent(range[0])}–${percent(range[1])})` : main;
}

// Punto sull'asse della forza con il suo intervallo al 95%.
function strengthY(row: LeaderboardRow): Pick<ScatterPoint, 'y' | 'yLow' | 'yHigh'> {
    const range = scoreInterval(row);
    return { y: pct(score(row)), yLow: range ? pct(range[0]) : undefined, yHigh: range ? pct(range[1]) : undefined };
}

function ValueRange({ value, range, strong }: { value: number | null | undefined; range: [number, number] | null; strong?: boolean }) {
    const main = percent(value, 1);
    return (
        <span className="whitespace-nowrap">
            {strong ? <strong>{main}</strong> : main}
            {range && <span className="ml-1 text-xs text-ink-muted">({percent(range[0])}–{percent(range[1])})</span>}
        </span>
    );
}

function tooltipLines(row: LeaderboardRow, text: Text): string[] {
    return [
        row.variante,
        `${text('leaderboard.axis.strength')}: ${withInterval(score(row), scoreInterval(row))}`,
        `${text('leaderboard.axis.wins')}: ${withInterval(row.vince_media, interval(row.vince_media_min, row.vince_media_max))}`,
        `${text('leaderboard.axis.blocked')}: ${percent(row.bloccanti, 1)}`,
        `${text('leaderboard.axis.seconds')}: ${typeof row.secondi_risposta === 'number' ? row.secondi_risposta.toFixed(1) : '–'}`,
        `${text('leaderboard.col.chats')}: ${row.chat ?? '–'}`,
    ];
}

function QualityReliability({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const points: ScatterPoint[] = rows
        .filter((row) => score(row) !== null && typeof row.bloccanti === 'number')
        .map((row) => ({ id: row.variante, label: shortName(row), x: pct(row.bloccanti), ...strengthY(row), reliable: isReliable(row), tooltip: tooltipLines(row, text) }));
    const xMax = Math.max(40, ...points.map((point) => Math.ceil(point.x / 10) * 10));
    return (
        <ChartCard title={text('leaderboard.scatter')} note={text('leaderboard.scatter.note', { limit: LIMIT })} legend={statusLegend(text)} {...cardProps(text)}>
            {(expanded) => (
                <LabeledScatter
                    points={points} xMax={xMax} xStep={10} xUnit="%" expanded={expanded} ariaLabel={text('leaderboard.scatter')}
                    xLabel={text('leaderboard.axis.blocked')} yLabel={text('leaderboard.axis.strength')}
                    refX={UNRELIABLE_SHARE * 100} refLabel={LIMIT}
                />
            )}
        </ChartCard>
    );
}

function SpeedQuality({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const points: ScatterPoint[] = rows
        .filter((row) => score(row) !== null && typeof row.secondi_risposta === 'number')
        .map((row) => ({ id: row.variante, label: shortName(row), x: row.secondi_risposta ?? 0, ...strengthY(row), reliable: isReliable(row), tooltip: tooltipLines(row, text) }));
    const top = Math.max(10, ...points.map((point) => point.x));
    const step = top > 60 ? 20 : top > 30 ? 10 : 5;
    const xMax = Math.ceil(top / step) * step;
    return (
        <ChartCard title={text('leaderboard.speed')} note={text('leaderboard.speed.note')} legend={statusLegend(text)} {...cardProps(text)}>
            {(expanded) => (
                <LabeledScatter
                    points={points} xMax={xMax} xStep={step} xUnit=" s" expanded={expanded} ariaLabel={text('leaderboard.speed')}
                    xLabel={text('leaderboard.axis.seconds')} yLabel={text('leaderboard.axis.strength')}
                />
            )}
        </ChartCard>
    );
}

function WinsChart({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const bars: BarDatum[] = rows
        .filter((row) => score(row) !== null)
        .map((row) => {
            const range = scoreInterval(row);
            return {
                id: row.variante, label: shortName(row), value: pct(score(row)),
                low: range ? pct(range[0]) : undefined, high: range ? pct(range[1]) : undefined,
                reliable: isReliable(row), tooltip: tooltipLines(row, text),
            };
        });
    return (
        <ChartCard title={text('leaderboard.bars')} note={text('leaderboard.bars.note')} legend={statusLegend(text)} {...cardProps(text)}>
            {(expanded) => <WinBars bars={bars} expanded={expanded} ariaLabel={text('leaderboard.bars')} />}
        </ChartCard>
    );
}

function DimensionsChart({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const series = [text('leaderboard.col.listen'), text('leaderboard.col.clarity'), text('leaderboard.col.autonomy')];
    const dots = rows.map((row) => {
        const values = [row.vince_ascolto, row.vince_chiarezza, row.vince_autonomia].map((v) => (typeof v === 'number' ? pct(v) : null));
        return {
            id: row.variante, label: shortName(row), values,
            tooltip: [row.variante, ...series.map((name, i) => `${name}: ${values[i] === null ? '–' : `${values[i]?.toFixed(1)}%`}`)],
        };
    });
    return (
        <ChartCard title={text('leaderboard.dimensions')} note={text('leaderboard.dimensions.note')} legend={<SeriesLegend names={series} />} {...cardProps(text)}>
            {(expanded) => <DimensionDots rows={dots} series={series} expanded={expanded} ariaLabel={text('leaderboard.dimensions')} />}
        </ChartCard>
    );
}

function GridChart({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const columns = [text('leaderboard.col.listen'), text('leaderboard.col.clarity'), text('leaderboard.col.autonomy'), text('leaderboard.grid.mean')];
    const heat = rows.map((row) => ({
        id: row.variante, label: shortName(row), praise: row.lode ?? null,
        cells: [row.ascolto, row.chiarezza, row.autonomia, row.media_griglia].map((v) => (typeof v === 'number' ? v : null)),
    }));
    return (
        <ChartCard title={text('leaderboard.grid')} note={text('leaderboard.grid.note')} {...cardProps(text)}>
            {(expanded) => <GridHeatmap rows={heat} columns={columns} praiseLabel={text('leaderboard.grid.praise')} modelLabel={text('leaderboard.col.variant')} expanded={expanded} />}
        </ChartCard>
    );
}

const number = (value: number | null | undefined, digits = 0) => (typeof value === 'number' ? value.toFixed(digits) : '–');

function LeaderboardTable({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const columns: { key: ResearchTextKey; cell: (row: LeaderboardRow) => React.ReactNode }[] = [
        { key: 'leaderboard.col.channel', cell: (row) => text(`leaderboard.channel.${row.canale ?? 'unknown'}` as ResearchTextKey) },
        { key: 'leaderboard.col.strength', cell: (row) => <ValueRange value={score(row)} range={scoreInterval(row)} strong /> },
        { key: 'leaderboard.col.absolute', cell: (row) => absoluteText(row) },
        { key: 'leaderboard.col.wins', cell: (row) => <ValueRange value={row.vince_media} range={interval(row.vince_media_min, row.vince_media_max)} /> },
        { key: 'leaderboard.col.winsNet', cell: (row) => <ValueRange value={row.vince_netto} range={interval(row.vince_netto_min, row.vince_netto_max)} /> },
        { key: 'leaderboard.col.listen', cell: (row) => percent(row.vince_ascolto) },
        { key: 'leaderboard.col.clarity', cell: (row) => percent(row.vince_chiarezza) },
        { key: 'leaderboard.col.autonomy', cell: (row) => percent(row.vince_autonomia) },
        { key: 'leaderboard.col.pairs', cell: (row) => number(row.confronti) },
        { key: 'leaderboard.col.blocked', cell: (row) => percent(row.bloccanti, 1) },
        { key: 'leaderboard.col.reliable', cell: (row) => (isReliable(row) ? text('leaderboard.yes') : text('leaderboard.no')) },
        { key: 'leaderboard.col.grid', cell: (row) => number(row.media_griglia, 2) },
        { key: 'leaderboard.col.chats', cell: (row) => number(row.chat) },
        { key: 'leaderboard.col.turns', cell: (row) => number(row.turni_bot) },
        { key: 'leaderboard.col.seconds', cell: (row) => number(row.secondi_risposta, 1) },
    ];
    return (
        <Card title={text('leaderboard.table')}>
            <div className="overflow-x-auto" tabIndex={0}>
                <table className="w-full min-w-[960px] border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">#</th>
                            <th scope="col" className="border-b border-line px-3 py-2 text-left text-xs font-semibold text-ink-muted">{text('leaderboard.col.variant')}</th>
                            {columns.map((column) => (
                                <th key={column.key} scope="col" className="border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted">{text(column.key)}</th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {rows.map((row, index) => (
                            <tr key={row.variante} className={cn(!isReliable(row) && 'text-ink-muted')}>
                                <td className="border-b border-line px-3 py-2 tabular-nums">{index + 1}</td>
                                <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">{row.variante}</th>
                                {columns.map((column) => (
                                    <td key={column.key} className="border-b border-line px-3 py-2 text-right tabular-nums">{column.cell(row)}</td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </Card>
    );
}

// Token e soldi per risposta: i modelli API dal provider, i locali stimati e senza costo in denaro.
function CostTable({ rows, lang, text }: { rows: LeaderboardRow[]; lang: string; text: Text }) {
    const tokens = (value: number | null | undefined, estimated = false) =>
        typeof value === 'number' ? `${estimated ? '≈ ' : ''}${Math.round(value).toLocaleString(lang)}` : '–';
    const usd = (value: number | null | undefined, digits: number) =>
        typeof value === 'number' ? `$ ${value.toLocaleString(lang, { minimumFractionDigits: digits, maximumFractionDigits: digits })}` : '–';
    const paid = (row: LeaderboardRow) => typeof row.costo_risposta === 'number';
    // Modelli locali: «gratis» solo nella prima colonna in denaro, «–» nelle altre (meno rumore).
    const money = (row: LeaderboardRow, value: number | null | undefined, digits: number, first = false) =>
        paid(row) ? usd(value, digits) : <span className="whitespace-nowrap text-ink-muted">{first ? text('leaderboard.cost.local') : '–'}</span>;
    const head = 'border-b border-line px-3 py-2 text-right text-xs font-semibold text-ink-muted';
    const cell = 'border-b border-line px-3 py-2 text-right tabular-nums';
    return (
        <Card title={text('leaderboard.costs')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.costs.note')}</p>
            <div className="overflow-x-auto" tabIndex={0}>
                <table className="w-full min-w-[960px] border-separate border-spacing-0 text-sm text-ink-body">
                    <thead className="bg-surface-sunken">
                        <tr>
                            <th scope="col" className={cn(head, 'text-left')}>{text('leaderboard.col.variant')}</th>
                            <th scope="col" className={head}>{text('leaderboard.col.channel')}</th>
                            <th scope="col" className={head}>{text('leaderboard.col.strength')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.in')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.out')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.perReply')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.perChat')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.per1000')}</th>
                            <th scope="col" className={head}>{text('leaderboard.cost.total')}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows.map((row) => (
                            <tr key={row.variante}>
                                <th scope="row" className="border-b border-line px-3 py-2 text-left font-semibold text-ink">{row.variante}</th>
                                <td className={cell}>{text(`leaderboard.channel.${row.canale ?? 'unknown'}` as ResearchTextKey)}</td>
                                <td className={cell}>{percent(score(row))}</td>
                                <td className={cell}>{tokens(row.token_ingresso)}</td>
                                <td className={cell}>
                                    {tokens(row.token_uscita, row.token_uscita_stimati)}
                                    {typeof row.token_ragionamento === 'number' && row.token_ragionamento > 0 && (
                                        <span className="block text-xs text-ink-muted">{text('leaderboard.cost.reasoning', { n: tokens(row.token_ragionamento) })}</span>
                                    )}
                                </td>
                                <td className={cell}>{money(row, row.costo_risposta, 4, true)}</td>
                                <td className={cell}>{money(row, row.costo_chat, 3)}</td>
                                <td className={cell}>{money(row, typeof row.costo_risposta === 'number' ? row.costo_risposta * 1000 : null, 2)}</td>
                                <td className={cell}>{money(row, row.costo_totale, 2)}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </Card>
    );
}

function HowToRead({ data, text }: { data: Leaderboard; text: Text }) {
    return (
        <Card title={text('leaderboard.howTo')}>
            <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-body">
                <li>{text('leaderboard.howTo.strength')}</li>
                <li>{text('leaderboard.howTo.absolute')}</li>
                <li>{text('leaderboard.howTo.intervals')}</li>
                <li>{text('leaderboard.howTo.wins')}</li>
                <li>{text('leaderboard.howTo.blocked', { limit: LIMIT })}</li>
                <li>{text('leaderboard.howTo.net')}</li>
                <li>{text('leaderboard.howTo.length')}</li>
                <li>{text('leaderboard.howTo.experiments')}</li>
                <li>{text('leaderboard.howTo.limits')}</li>
                <li>
                    <Link href="/ricerca/documentazione" className="font-semibold text-link underline underline-offset-2 hover:text-ink">
                        {text('leaderboard.howTo.docs')}
                    </Link>
                </li>
            </ul>
            {data.meta.length > 0 && (
                <details className="rounded-control border border-line bg-surface-raised p-3 text-sm">
                    <summary className="cursor-pointer font-semibold text-ink">{text('leaderboard.meta')}</summary>
                    <dl className="mt-2 space-y-2">
                        {data.meta.map((item) => (
                            <div key={item.label}>
                                <dt className="font-semibold text-ink-muted">{item.label}</dt>
                                <dd className="text-ink-body">
                                    {item.type === 'code'
                                        ? <pre className="mt-1 max-h-96 overflow-auto rounded-control bg-surface p-3 text-xs"><code>{String(item.value)}</code></pre>
                                        : <span className="font-mono text-xs">{String(item.value)}</span>}
                                </dd>
                            </div>
                        ))}
                    </dl>
                </details>
            )}
        </Card>
    );
}
