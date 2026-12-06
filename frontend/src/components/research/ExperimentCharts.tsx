'use client';

import { useState } from 'react';
import { estimateTextWidth } from '@/lib/research-chart-labels';
import { TooltipBox, useWidth, type Hover } from '@/components/research/LeaderboardCharts';

// Grafici della pagina «Modifiche»: prima e dopo di ogni coppia di varianti.
// Prima = cerchio vuoto, dopo = cerchio pieno (forma, non solo colore).

const FONT = 11;
export const DEFECT_COLORS = ['var(--lb-s1)', 'var(--lb-s2)', 'var(--lb-s3)', 'var(--lb-s4)', 'var(--lb-s5)', 'var(--lb-s6)'] as const;

function labelWidth(labels: string[], fontSize: number, width: number) {
    return Math.min(Math.max(...labels.map((l) => estimateTextWidth(l, fontSize)), 80) + 10, Math.max(120, width * 0.4));
}

export interface DumbbellRow { id: string; label: string; before: number | null; after: number | null; tooltip: string[] }

// Manubrio prima → dopo su una scala comune; `limit` disegna la soglia (es. 20% di bloccanti).
export function Dumbbell({ rows, max, step, unit, format, limit, limitLabel, lowerIsBetter = true, expanded, ariaLabel }: {
    rows: DumbbellRow[];
    max: number;
    step: number;
    unit: string;
    format: (value: number) => string;
    limit?: number;
    limitLabel?: string;
    lowerIsBetter?: boolean;
    expanded: boolean;
    ariaLabel: string;
}) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const [hover, setHover] = useState<Hover | null>(null);
    const fontSize = expanded ? FONT + 2 : FONT;
    const rowH = expanded ? 48 : 36;
    const m = { top: limit !== undefined ? 20 : 8, right: 24, bottom: 26, left: labelWidth(rows.map((r) => r.label), fontSize, width) };
    const plotW = Math.max(0, width - m.left - m.right);
    const height = m.top + rows.length * rowH + m.bottom;
    const sx = (v: number) => m.left + (Math.min(v, max) / max) * plotW;
    const ticks = Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step);
    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block">
                    {ticks.map((t) => (
                        <g key={t}>
                            <line x1={sx(t)} x2={sx(t)} y1={m.top} y2={m.top + rows.length * rowH} stroke="var(--line)" />
                            <text x={sx(t)} y={height - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}{unit}</text>
                        </g>
                    ))}
                    {limit !== undefined && (
                        <g>
                            <line x1={sx(limit)} x2={sx(limit)} y1={m.top} y2={m.top + rows.length * rowH} stroke="var(--danger)" strokeDasharray="4 4" />
                            {limitLabel && <text x={sx(limit)} y={m.top - 6} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{limitLabel}</text>}
                        </g>
                    )}
                    {rows.map((r, i) => {
                        const cy = m.top + i * rowH + rowH / 2;
                        const better = r.before !== null && r.after !== null && (lowerIsBetter ? r.after < r.before : r.after > r.before);
                        const r_ = expanded ? 7 : 6;
                        return (
                            <g key={r.id}
                                onMouseEnter={() => setHover({ x: sx(r.after ?? r.before ?? 0), y: cy - 10, lines: r.tooltip })}
                                onMouseLeave={() => setHover(null)}>
                                <rect x={0} y={cy - rowH / 2} width={width} height={rowH} fill="transparent" />
                                <text x={m.left - 10} y={cy} dy="0.32em" textAnchor="end" fontSize={fontSize} fill="var(--ink-body)">{r.label}</text>
                                {r.before !== null && r.after !== null && (
                                    <line x1={sx(r.before)} x2={sx(r.after)} y1={cy} y2={cy} stroke={better ? 'var(--success)' : 'var(--danger)'} strokeWidth={3} />
                                )}
                                {r.before !== null && <circle cx={sx(r.before)} cy={cy} r={r_} fill="var(--surface)" stroke="var(--ink-muted)" strokeWidth={2} />}
                                {r.after !== null && <circle cx={sx(r.after)} cy={cy} r={r_} fill="var(--ink)" stroke="var(--surface)" strokeWidth={2} />}
                                {r.after !== null && (
                                    <text x={Math.min(sx(r.after) + r_ + 6, width - 4)} y={cy - r_ - 4} textAnchor={sx(r.after) + 60 > width ? 'end' : 'start'}
                                        fontSize={fontSize} fill="var(--ink-body)" className="tabular-nums">
                                        {r.before !== null ? `${format(r.before)} → ${format(r.after)}` : format(r.after)}
                                    </text>
                                )}
                            </g>
                        );
                    })}
                </svg>
            )}
            <TooltipBox hover={hover} />
        </div>
    );
}

export function BeforeAfterLegend({ before, after }: { before: string; after: string }) {
    return (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-body">
            <li className="flex items-center gap-2">
                <svg width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="var(--surface)" stroke="var(--ink-muted)" strokeWidth="2" /></svg>{before}
            </li>
            <li className="flex items-center gap-2">
                <svg width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="6" fill="var(--ink)" /></svg>{after}
            </li>
        </ul>
    );
}

export function DefectLegend({ names, other }: { names: string[]; other: string }) {
    return (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-body">
            {[...names, other].map((name, i) => (
                <li key={name} className="flex items-center gap-2">
                    <svg width="12" height="12" aria-hidden="true"><rect width="12" height="12" rx="3" fill={DEFECT_COLORS[i] ?? 'var(--ink-muted)'} /></svg>{name}
                </li>
            ))}
        </ul>
    );
}

export interface DefectBar { id: string; group: string; label: string; segments: number[]; tooltip: string[] }

// Barre impilate: per ogni coppia un titolo e due barre, «prima» e «dopo»; segmenti =
// quota di risposte con quel difetto (una risposta può averne più d'uno).
export function StackedDefects({ bars, max, expanded, ariaLabel }: { bars: DefectBar[]; max: number; expanded: boolean; ariaLabel: string }) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const [hover, setHover] = useState<Hover | null>(null);
    const fontSize = expanded ? FONT + 2 : FONT;
    const rowH = expanded ? 34 : 26;
    const headH = fontSize + 10;
    const m = { top: 6, right: 48, bottom: 26, left: labelWidth(bars.map((b) => b.label), fontSize, width) };
    const plotW = Math.max(0, width - m.left - m.right);
    const layout = bars.map((bar, i) => {
        const groupsBefore = new Set(bars.slice(0, i + 1).map((b) => b.group)).size;
        return { bar, y: m.top + groupsBefore * headH + i * rowH, first: i === 0 || bars[i - 1].group !== bar.group };
    });
    const height = m.top + new Set(bars.map((b) => b.group)).size * headH + bars.length * rowH + m.bottom;
    const sx = (v: number) => (Math.min(v, max) / max) * plotW;
    const step = max > 40 ? 10 : 5;
    const ticks = Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step);
    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block">
                    {ticks.map((t) => (
                        <g key={t}>
                            <line x1={m.left + sx(t)} x2={m.left + sx(t)} y1={m.top} y2={height - m.bottom} stroke="var(--line)" />
                            <text x={m.left + sx(t)} y={height - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}%</text>
                        </g>
                    ))}
                    {layout.map(({ bar: b, y: rowTop, first }) => {
                        const y = rowTop + 4;
                        const h = rowH - 8;
                        let x = m.left;
                        const total = b.segments.reduce((a, c) => a + c, 0);
                        return (
                            <g key={b.id} onMouseEnter={() => setHover({ x: m.left + sx(total) / 2, y, lines: b.tooltip })} onMouseLeave={() => setHover(null)}>
                                {first && <text x={4} y={rowTop - 6} fontSize={fontSize} fontWeight={600} fill="var(--ink)">{b.group}</text>}
                                <rect x={0} y={rowTop} width={width} height={rowH} fill="transparent" />
                                <text x={m.left - 10} y={y + h / 2} dy="0.32em" textAnchor="end" fontSize={fontSize} fill="var(--ink-body)">{b.label}</text>
                                {b.segments.map((v, s) => {
                                    if (v <= 0) return null;
                                    const w = sx(v);
                                    const rect = <rect key={s} x={x} y={y} width={Math.max(1, w - 2)} height={h} rx={2} fill={DEFECT_COLORS[s] ?? 'var(--ink-muted)'} />;
                                    x += w;
                                    return rect;
                                })}
                                <text x={m.left + sx(total) + 6} y={y + h / 2} dy="0.32em" fontSize={fontSize} fill="var(--ink-body)" className="tabular-nums">{total.toFixed(0)}%</text>
                            </g>
                        );
                    })}
                </svg>
            )}
            <TooltipBox hover={hover} />
        </div>
    );
}

// low/high: intervallo al 95% della quota vinta (0–1), disegnato come baffo.
export interface DirectRow { id: string; label: string; values: { name: string; value: number | null; low?: number | null; high?: number | null; n: number }[] }

// Confronto diretto dopo contro prima: una barra per dimensione, soglia `limit`.
export function DirectBars({ rows, limit, limitLabel, countLabel, expanded, ariaLabel }: {
    rows: DirectRow[];
    limit: number;
    limitLabel: string;
    countLabel: (n: number) => string;
    expanded: boolean;
    ariaLabel: string;
}) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const fontSize = expanded ? FONT + 2 : FONT;
    const barH = expanded ? 20 : 15;
    const blockH = (r: DirectRow) => r.values.length * (barH + 4) + 14 + fontSize + 6;
    const groups = rows.map((r, i) => ({ ...r, top: 20 + rows.slice(0, i).reduce((a, prev) => a + blockH(prev), 0) }));
    const labels = rows.flatMap((r) => r.values.map((v) => v.name));
    const m = { top: 20, right: 90, bottom: 26, left: labelWidth([...labels, ...rows.map((r) => r.label)], fontSize, width) };
    const plotW = Math.max(0, width - m.left - m.right);
    const height = m.top + rows.reduce((a, r) => a + blockH(r), 0) + m.bottom;
    const sx = (v: number) => m.left + (v / 100) * plotW;
    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block">
                    {[0, 25, 50, 75, 100].map((t) => (
                        <g key={t}>
                            <line x1={sx(t)} x2={sx(t)} y1={m.top} y2={height - m.bottom} stroke="var(--line)" />
                            <text x={sx(t)} y={height - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}%</text>
                        </g>
                    ))}
                    <line x1={sx(limit * 100)} x2={sx(limit * 100)} y1={m.top} y2={height - m.bottom} stroke="var(--danger)" strokeDasharray="4 4" />
                    <text x={sx(limit * 100)} y={m.top - 6} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{limitLabel}</text>
                    {groups.map((g) => {
                        const top = g.top;
                        return (
                            <g key={g.id}>
                                <text x={4} y={top + fontSize} fontSize={fontSize} fontWeight={600} fill="var(--ink)">{g.label}</text>
                                {g.values.map((v, i) => {
                                    const by = top + fontSize + 8 + i * (barH + 4);
                                    const ok = v.value !== null && v.value >= limit;
                                    return (
                                        <g key={v.name}>
                                            <text x={m.left - 10} y={by + barH / 2} dy="0.32em" textAnchor="end" fontSize={fontSize} fill="var(--ink-body)">{v.name}</text>
                                            {v.value !== null && (
                                                <rect x={m.left} y={by} width={Math.max(2, sx(v.value * 100) - m.left)} height={barH} rx={3}
                                                    fill={ok ? 'var(--success)' : 'var(--danger)'} />
                                            )}
                                            {typeof v.low === 'number' && typeof v.high === 'number' && (
                                                <g stroke="var(--ink-body)" strokeWidth={1.25}>
                                                    <line x1={sx(v.low * 100)} x2={sx(v.high * 100)} y1={by + barH / 2} y2={by + barH / 2} />
                                                    <line x1={sx(v.low * 100)} x2={sx(v.low * 100)} y1={by + 2} y2={by + barH - 2} />
                                                    <line x1={sx(v.high * 100)} x2={sx(v.high * 100)} y1={by + 2} y2={by + barH - 2} />
                                                </g>
                                            )}
                                            <text x={sx(Math.max(v.value ?? 0, v.high ?? 0) * 100) + 6} y={by + barH / 2} dy="0.32em" fontSize={fontSize} fill="var(--ink-body)" className="tabular-nums">
                                                {`${v.value === null ? '–' : `${(v.value * 100).toFixed(0)}%`} · ${countLabel(v.n)}`}
                                            </text>
                                        </g>
                                    );
                                })}
                            </g>
                        );
                    })}
                </svg>
            )}
        </div>
    );
}
