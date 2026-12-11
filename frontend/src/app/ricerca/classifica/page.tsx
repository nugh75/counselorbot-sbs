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
    UNRELIABLE_SHARE,
    bestAbsolute,
    countExperimentRows,
    defaultGiro,
    filterRows,
    giroProgress,
    giroRows,
    settingMatrix,
    instrumentNames,
    modelsDistinct,
    percent,
    shortName,
    sortRows,
    tiedLeaders,
    type ChannelFilter,
    type Giro,
    type Leaderboard,
    type LeaderboardRow,
    type Setting,
} from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { valueColor } from '@/lib/value-scale';
import { Card, ModelDetails, SpeedAbsolute, type Text } from '@/components/research/ModelDetails';
import { DELTA_DOMAIN, PastRounds } from '@/components/research/ModelHistory';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';

const CHANNELS: ChannelFilter[] = ['all', 'local', 'api'];
const LIMIT = percent(UNRELIABLE_SHARE);

// Modelli (ex Classifica, #1141; snella #1225): docenti, ricercatori e admin leggono come
// vanno i modelli provati nelle chat simulate. In alto tre risposte (quale modello usare, quanto
// è buono, si distinguono davvero?), poi Dettagli e Giri precedenti chiusi. Sola lettura; il
// backend risponde 404 quando le pagine di ricerca sono spente.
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
                            <ChannelSwitch channel={channel} onChange={setChannel} text={text} />
                            {instruments.length > 0 && (
                                <InstrumentSwitch instrument={instrument} names={instruments} onChange={setInstrument} text={text} />
                            )}
                        </div>
                        {isExperimentsView && (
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
                        )}
                        {giroInfo && <GiroSummary giro={giroInfo} text={text} />}
                        {giroInfo?.comparabile === false && (
                            <Callout variant="warning">{text('leaderboard.giro.nonComparable')}</Callout>
                        )}
                        {instrument !== 'all' && <Callout>{text('leaderboard.instrument.only', { name: instrument })}</Callout>}
                        {rows.length > 0 && !isExperimentsView && (
                            <Question title={text('models.q1')}>
                                <GiroHeadline rows={rows} text={text} />
                            </Question>
                        )}
                        {rows.length === 0 && !giroInfo ? (
                            <Callout>{text('leaderboard.noRows')}</Callout>
                        ) : (
                            <Question title={isExperimentsView ? undefined : text('models.q2')}>
                                <ModelSettingMatrix rows={rows} giro={giroInfo && instrument === 'all' && channel !== 'api' ? giroInfo : undefined} text={text} />
                                {giroInfo && (
                                    <p className="text-xs text-ink-muted">
                                        {text('leaderboard.giro.twinsNote')}{' '}
                                        <Link href="/ricerca/modifiche" className="font-semibold text-link hover:underline">
                                            {text('leaderboard.giro.twinsLink')}
                                        </Link>
                                    </p>
                                )}
                            </Question>
                        )}
                        {rows.length > 0 && <SpeedAbsolute rows={rows} text={text} />}
                        {!isExperimentsView && <DistinctAnswer rows={rows} text={text} />}
                        <ModelDetails
                            data={data} rows={rows} instrument={instrument} instruments={instruments}
                            showV3={!isExperimentsView} lang={lang} onPick={pickInstrument} text={text}
                        />
                        <PastRounds
                            rows={rows} giro={giroInfo} experimentCount={isExperimentsView ? 0 : experimentCount}
                            onShowExperiments={() => setGiro(EXPERIMENTS_GIRO)} text={text}
                        />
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

// Testa del giro: cosa cambia rispetto al precedente e quante chat sono fatte (le scartate in «Giri precedenti»).
function GiroSummary({ giro, text }: { giro: Giro; text: Text }) {
    const { done, planned } = giroProgress(giro);
    const share = planned ? Math.round((done / planned) * 100) : 0;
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

// Una delle tre risposte in testa alla pagina; senza titolo (vista prove gemelle) solo il contenuto.
function Question({ title, children }: { title?: string; children: React.ReactNode }) {
    if (!title) return <div className="space-y-3">{children}</div>;
    return (
        <section className="space-y-3">
            <h2 className="text-lg font-semibold text-ink">{title}</h2>
            {children}
        </section>
    );
}

// «Si distinguono davvero?»: sì / no / in parte dagli intervalli al 95% già calcolati; senza intervalli niente frase.
function DistinctAnswer({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const answer = modelsDistinct(rows);
    if (!answer) return null;
    const names = (list: LeaderboardRow[]) => list.map(shortName).join(', ');
    return (
        <Question title={text('models.q3')}>
            <Callout variant={answer.kind === 'yes' ? 'success' : undefined}>
                <p>{text(`models.distinct.${answer.kind}`, { top: shortName(answer.top), tied: names(answer.tied), below: names(answer.below) })}</p>
            </Callout>
        </Question>
    );
}

const SETTING_KEYS: Record<Setting, ResearchTextKey> = {
    off: 'leaderboard.setting.off',
    on: 'leaderboard.setting.on',
    'off-lettura': 'leaderboard.setting.offReading',
    'on-lettura': 'leaderboard.setting.onReading',
};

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