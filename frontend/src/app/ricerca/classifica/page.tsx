'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import {
    Bar,
    BarChart,
    CartesianGrid,
    Cell,
    LabelList,
    ReferenceLine,
    ResponsiveContainer,
    Scatter,
    ScatterChart,
    Tooltip,
    XAxis,
    YAxis,
} from 'recharts';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import {
    UNRELIABLE_SHARE,
    filterRows,
    headline,
    isReliable,
    percent,
    sortRows,
    type ChannelFilter,
    type Leaderboard,
    type LeaderboardRow,
} from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const CHANNELS: ChannelFilter[] = ['all', 'local', 'api'];
const LIMIT = percent(UNRELIABLE_SHARE);
const RELIABLE_COLOR = 'var(--success)';
const UNRELIABLE_COLOR = 'var(--danger)';

// Classifica dei modelli (#1141): docenti, ricercatori e admin leggono come
// vanno i modelli provati nelle chat simulate. Sola lettura; il backend
// risponde 404 quando le pagine di ricerca sono spente.
export default function ResearchLeaderboardPage() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const [load, setLoad] = useState<Load>('loading');
    const [data, setData] = useState<Leaderboard | null>(null);
    const [channel, setChannel] = useState<ChannelFilter>('all');

    const fetchLeaderboard = useCallback(async () => {
        setLoad('loading');
        try {
            const res = await apiFetch('/api/research/leaderboard');
            if (res.status === 404) return setLoad('unavailable');
            if (!res.ok) return setLoad('error');
            setData(await res.json());
            setLoad('ready');
        } catch {
            setLoad('error');
        }
    }, []);

    useEffect(() => {
        // eslint-disable-next-line react-hooks/set-state-in-effect -- first load of the page data
        void fetchLeaderboard();
    }, [fetchLeaderboard]);

    const rows = useMemo(() => sortRows(filterRows(data?.rows ?? [], channel)), [data, channel]);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('leaderboard.title')} subtitle={text('leaderboard.subtitle')} />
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
                        <ChannelSwitch channel={channel} onChange={setChannel} text={text} />
                        {rows.length === 0 ? (
                            <Callout>{text('leaderboard.noRows')}</Callout>
                        ) : (
                            <>
                                <Headline rows={rows} text={text} />
                                <div className="grid gap-4 lg:grid-cols-2">
                                    <QualityReliability rows={rows} text={text} />
                                    <WinsBars rows={rows} text={text} />
                                </div>
                                <LeaderboardTable rows={rows} text={text} />
                            </>
                        )}
                        <HowToRead data={data} text={text} />
                    </>
                )}
            </section>
        </div>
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

function Headline({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const { bestReliable, strongest } = headline(rows);
    const values = (row: LeaderboardRow) => ({ name: row.variante, wins: percent(row.vince_media), blocked: percent(row.bloccanti) });
    return (
        <Callout variant={bestReliable ? 'success' : 'warning'}>
            <p>{bestReliable ? text('leaderboard.headline.best', values(bestReliable)) : text('leaderboard.headline.none', { limit: LIMIT })}</p>
            {strongest && <p className="mt-1">{text('leaderboard.headline.strongest', values(strongest))}</p>}
        </Callout>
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

const AXIS_TICK = { fontSize: 11, fill: 'var(--ink-muted)' };

function QualityReliability({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const points = rows
        .filter((row) => typeof row.vince_media === 'number' && typeof row.bloccanti === 'number')
        .map((row) => ({
            name: row.variante,
            x: Math.round((row.bloccanti ?? 0) * 1000) / 10,
            y: Math.round((row.vince_media ?? 0) * 1000) / 10,
            reliable: isReliable(row),
        }));
    const maxX = Math.max(30, ...points.map((point) => Math.ceil(point.x / 10) * 10));
    return (
        <Card title={text('leaderboard.scatter')}>
            <p className="text-sm text-ink-muted">{text('leaderboard.scatter.note', { limit: LIMIT })}</p>
            <div className="h-80" role="img" aria-label={text('leaderboard.scatter')}>
                <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart margin={{ top: 16, right: 24, bottom: 24, left: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                        <XAxis
                            type="number" dataKey="x" domain={[0, maxX]} unit="%" tick={AXIS_TICK}
                            label={{ value: text('leaderboard.axis.blocked'), position: 'insideBottom', offset: -12, fontSize: 12, fill: 'var(--ink-muted)' }}
                        />
                        <YAxis
                            type="number" dataKey="y" domain={[0, 100]} unit="%" tick={AXIS_TICK}
                            label={{ value: text('leaderboard.axis.wins'), angle: -90, position: 'insideLeft', fontSize: 12, fill: 'var(--ink-muted)' }}
                        />
                        <ReferenceLine x={UNRELIABLE_SHARE * 100} stroke="var(--danger)" strokeDasharray="4 4" label={{ value: LIMIT, position: 'top', fontSize: 11, fill: 'var(--danger)' }} />
                        <Tooltip
                            cursor={{ strokeDasharray: '3 3' }}
                            formatter={(value, name) => [`${value}%`, name === 'x' ? text('leaderboard.axis.blocked') : text('leaderboard.axis.wins')]}
                            labelFormatter={() => ''}
                        />
                        <Scatter data={points}>
                            {points.map((point) => <Cell key={point.name} fill={point.reliable ? RELIABLE_COLOR : UNRELIABLE_COLOR} />)}
                            <LabelList dataKey="name" position="right" style={{ fontSize: 10, fill: 'var(--ink-body)' }} />
                        </Scatter>
                    </ScatterChart>
                </ResponsiveContainer>
            </div>
        </Card>
    );
}

function WinsBars({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const bars = rows
        .filter((row) => typeof row.vince_media === 'number')
        .map((row) => ({ name: row.variante, value: Math.round((row.vince_media ?? 0) * 1000) / 10, reliable: isReliable(row) }));
    return (
        <Card title={text('leaderboard.bars')}>
            <div style={{ height: Math.max(160, bars.length * 36 + 40) }} role="img" aria-label={text('leaderboard.bars')}>
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={bars} layout="vertical" margin={{ top: 4, right: 40, bottom: 4, left: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--line)" />
                        <XAxis type="number" domain={[0, 100]} unit="%" tick={AXIS_TICK} />
                        <YAxis type="category" dataKey="name" width={200} tick={{ fontSize: 11, fill: 'var(--ink-body)' }} />
                        <ReferenceLine x={50} stroke="var(--line-strong)" />
                        <Bar dataKey="value" isAnimationActive={false}>
                            {bars.map((bar) => <Cell key={bar.name} fill={bar.reliable ? RELIABLE_COLOR : UNRELIABLE_COLOR} />)}
                            <LabelList dataKey="value" position="right" formatter={(value) => `${value}%`} style={{ fontSize: 10, fill: 'var(--ink-body)' }} />
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            </div>
        </Card>
    );
}

const number = (value: number | null | undefined, digits = 0) => (typeof value === 'number' ? value.toFixed(digits) : '–');

function LeaderboardTable({ rows, text }: { rows: LeaderboardRow[]; text: Text }) {
    const columns: { key: ResearchTextKey; cell: (row: LeaderboardRow) => React.ReactNode }[] = [
        { key: 'leaderboard.col.channel', cell: (row) => text(`leaderboard.channel.${row.canale ?? 'unknown'}` as ResearchTextKey) },
        { key: 'leaderboard.col.wins', cell: (row) => <strong>{percent(row.vince_media, 1)}</strong> },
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

function HowToRead({ data, text }: { data: Leaderboard; text: Text }) {
    return (
        <Card title={text('leaderboard.howTo')}>
            <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-ink-body">
                <li>{text('leaderboard.howTo.wins')}</li>
                <li>{text('leaderboard.howTo.blocked', { limit: LIMIT })}</li>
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
