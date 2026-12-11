import Link from 'next/link';
import { Card, type Text } from '@/components/research/ModelDetails';
import { shortName, type Giro, type LeaderboardRow, discardedInGiro } from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { centredDomain, valueColor } from '@/lib/value-scale';

export const DELTA_DOMAIN = centredDomain(0, 12);

// «Giri precedenti e modelli scartati» della pagina Modelli (#1225), chiusi in fondo: il confronto
// con il giro precedente, le varianti fermate dallo scarto precoce e le prove gemelle escluse.
export function PastRounds({ rows, giro, experimentCount, onShowExperiments, text }: {
    rows: LeaderboardRow[];
    giro?: Giro;
    experimentCount: number;
    onShowExperiments?: () => void;
    text: Text;
}) {
    const discarded = discardedInGiro(giro);
    return (
        <details className="rounded-card border border-line bg-surface p-4 shadow-card">
            <summary className="cursor-pointer text-base font-semibold text-ink">{text('models.past')}</summary>
            <p className="mt-1 text-sm text-ink-muted">{text('models.past.note')}</p>
            <div className="mt-4 space-y-6">
                <RoundDeltaPanel rows={rows} text={text} />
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
                {experimentCount > 0 && onShowExperiments && (
                    <p className="text-xs text-ink-muted">
                        {text('leaderboard.giro.experimentsExcludedNote', { n: experimentCount })}{' '}
                        <button type="button" onClick={onShowExperiments} className="font-semibold text-link hover:underline">
                            {text('leaderboard.giro.experimentsShowAction')}
                        </button>
                    </p>
                )}
            </div>
        </details>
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
