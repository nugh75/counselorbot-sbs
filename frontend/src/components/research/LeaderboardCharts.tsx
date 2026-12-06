'use client';

import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Maximize2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Dialog, DialogBody } from '@/components/ui/Dialog';
import { estimateTextWidth, placeLabels } from '@/lib/research-chart-labels';
import { cn } from '@/lib/utils';

// Grafici della Classifica (#1141), in SVG semplice: le etichette dei punti non
// si sovrappongono (research-chart-labels), ogni grafico si apre a schermo
// intero, ogni segno ha il suo tooltip. Colori: stato (affidabile / no) con
// forma diversa, serie con la palette categoriale validata (blu, arancio, acqua).

const FONT = 11;
const SERIES = ['var(--lb-s1)', 'var(--lb-s2)', 'var(--lb-s3)'] as const;
// Palette categoriale (validata in chiaro su #ffffff e in scuro su #1e293b).
export const SERIES_VARS = '[--lb-s1:#257de0] [--lb-s2:#f47230] [--lb-s3:#00b894] [--lb-s4:#f2a600] [--lb-s5:#ee7fac] [--lb-s6:#008a17] dark:[--lb-s1:#338ced] dark:[--lb-s2:#e76624] dark:[--lb-s3:#00a888] dark:[--lb-s4:#d28e05] dark:[--lb-s5:#e24d8b] dark:[--lb-s6:#0aac23]';

export function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
    const ref = useRef<T>(null);
    const [width, setWidth] = useState(0);
    useEffect(() => {
        const node = ref.current;
        if (!node) return;
        const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
        observer.observe(node);
        return () => observer.disconnect();
    }, []);
    return [ref, width];
}

export interface Hover { x: number; y: number; lines: string[] }

export function TooltipBox({ hover }: { hover: Hover | null }) {
    if (!hover) return null;
    return (
        <div
            role="status"
            className="pointer-events-none absolute z-10 max-w-64 -translate-x-1/2 -translate-y-full rounded-control border border-line bg-surface px-3 py-2 text-xs text-ink-body shadow-card"
            style={{ left: hover.x, top: hover.y - 10 }}
        >
            <p className="font-semibold text-ink">{hover.lines[0]}</p>
            {hover.lines.slice(1).map((line) => <p key={line}>{line}</p>)}
        </div>
    );
}

// Scheda di un grafico con «Schermo intero»: lo stesso grafico, più grande, in
// un dialogo che occupa lo schermo.
export function ChartCard({ title, note, legend, expandLabel, closeLabel, className, children }: {
    title: string;
    note?: string;
    legend?: ReactNode;
    expandLabel: string;
    closeLabel: string;
    className?: string;
    children: (expanded: boolean) => ReactNode;
}) {
    const [open, setOpen] = useState(false);
    return (
        <section className={cn('space-y-3 rounded-card border border-line bg-surface p-4 shadow-card', SERIES_VARS, className)}>
            <div className="flex items-start gap-2">
                <h2 className="min-w-0 flex-1 text-base font-semibold text-ink">{title}</h2>
                <Button type="button" variant="ghost" size="sm" onClick={() => setOpen(true)} aria-label={`${expandLabel}: ${title}`}>
                    <Maximize2 className="h-4 w-4" aria-hidden="true" />
                    <span className="hidden sm:inline">{expandLabel}</span>
                </Button>
            </div>
            {note && <p className="text-sm text-ink-muted">{note}</p>}
            {legend}
            {children(false)}
            {open && (
                <Dialog title={title} closeLabel={closeLabel} onClose={() => setOpen(false)} width="full">
                    <DialogBody className={SERIES_VARS}>
                        {note && <p className="text-sm text-ink-muted">{note}</p>}
                        {legend}
                        {children(true)}
                    </DialogBody>
                </Dialog>
            )}
        </section>
    );
}

export function StatusLegend({ reliable, unreliable }: { reliable: string; unreliable: string }) {
    return (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-body">
            <li className="flex items-center gap-2">
                <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" fill="var(--success)" /></svg>{reliable}
            </li>
            <li className="flex items-center gap-2">
                <svg width="12" height="12" aria-hidden="true"><path d="M6 0.5 L11.5 6 L6 11.5 L0.5 6 Z" fill="var(--danger)" /></svg>{unreliable}
            </li>
        </ul>
    );
}

export function SeriesLegend({ names }: { names: string[] }) {
    return (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-body">
            {names.map((name, index) => (
                <li key={name} className="flex items-center gap-2">
                    <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="5" fill={SERIES[index]} /></svg>{name}
                </li>
            ))}
        </ul>
    );
}

function StatusMark({ x, y, reliable, r = 6 }: { x: number; y: number; reliable: boolean; r?: number }) {
    return reliable
        ? <circle cx={x} cy={y} r={r} fill="var(--success)" stroke="var(--surface)" strokeWidth={2} />
        : <path d={`M${x} ${y - r - 1} L${x + r + 1} ${y} L${x} ${y + r + 1} L${x - r - 1} ${y} Z`} fill="var(--danger)" stroke="var(--surface)" strokeWidth={2} />;
}

const ticks = (max: number, step: number) => Array.from({ length: Math.floor(max / step) + 1 }, (_, i) => i * step);

export interface ScatterPoint {
    id: string;
    label: string;
    x: number;
    y: number;
    // Intervallo al 95% del valore sull'asse verticale, disegnato come baffo.
    yLow?: number;
    yHigh?: number;
    reliable: boolean;
    tooltip: string[];
}

// Grafico a punti con etichette che non si sovrappongono: se il posto accanto
// è occupato l'etichetta si sposta e una linea la collega al suo punto.
export function LabeledScatter({ points, xMax, xStep, yMax = 100, yStep = 25, xUnit, yUnit = '%', xLabel, yLabel, refX, refLabel, expanded, ariaLabel }: {
    points: ScatterPoint[];
    xMax: number;
    xStep: number;
    yMax?: number;
    yStep?: number;
    xUnit: string;
    yUnit?: string;
    xLabel: string;
    yLabel: string;
    refX?: number;
    refLabel?: string;
    expanded: boolean;
    ariaLabel: string;
}) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const [hover, setHover] = useState<Hover | null>(null);
    const height = expanded ? 620 : 380;
    const fontSize = expanded ? FONT + 2 : FONT;
    const m = { top: 24, right: 16, bottom: 44, left: 52 };
    const plotW = Math.max(0, width - m.left - m.right);
    const plotH = height - m.top - m.bottom;
    const sx = (v: number) => m.left + (Math.min(v, xMax) / xMax) * plotW;
    const sy = (v: number) => m.top + plotH - (Math.min(v, yMax) / yMax) * plotH;

    const labels = useMemo(() => {
        if (!width) return [];
        return placeLabels(
            points.map((p) => ({ id: p.id, x: sx(p.x), y: sy(p.y), width: estimateTextWidth(p.label, fontSize), height: fontSize + 4 })),
            { x: m.left, y: 0, width: plotW + m.right, height: m.top + plotH },
        );
        // eslint-disable-next-line react-hooks/exhaustive-deps -- scales derive from width/height/points
    }, [points, width, height, fontSize, xMax, yMax]);

    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block overflow-visible">
                    {ticks(yMax, yStep).map((t) => (
                        <g key={`y${t}`}>
                            <line x1={m.left} x2={m.left + plotW} y1={sy(t)} y2={sy(t)} stroke="var(--line)" strokeWidth={1} />
                            <text x={m.left - 8} y={sy(t)} dy="0.32em" textAnchor="end" fontSize={FONT} fill="var(--ink-muted)">{t}{yUnit}</text>
                        </g>
                    ))}
                    {ticks(xMax, xStep).map((t) => (
                        <text key={`x${t}`} x={sx(t)} y={m.top + plotH + 18} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}{xUnit}</text>
                    ))}
                    <line x1={m.left} x2={m.left + plotW} y1={sy(0)} y2={sy(0)} stroke="var(--line-strong)" />
                    <text x={m.left + plotW / 2} y={height - 6} textAnchor="middle" fontSize={FONT + 1} fill="var(--ink-muted)">{xLabel}</text>
                    <text transform={`translate(14 ${m.top + plotH / 2}) rotate(-90)`} textAnchor="middle" fontSize={FONT + 1} fill="var(--ink-muted)">{yLabel}</text>
                    {refX !== undefined && (
                        <g>
                            <line x1={sx(refX)} x2={sx(refX)} y1={m.top} y2={m.top + plotH} stroke="var(--danger)" strokeDasharray="4 4" />
                            {refLabel && <text x={sx(refX)} y={m.top - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{refLabel}</text>}
                        </g>
                    )}
                    {points.map((p) => p.yLow !== undefined && p.yHigh !== undefined && (
                        <g key={`w${p.id}`} stroke="var(--ink-muted)" strokeWidth={1.25} opacity={0.7}>
                            <line x1={sx(p.x)} x2={sx(p.x)} y1={sy(p.yLow)} y2={sy(p.yHigh)} />
                            <line x1={sx(p.x) - 4} x2={sx(p.x) + 4} y1={sy(p.yLow)} y2={sy(p.yLow)} />
                            <line x1={sx(p.x) - 4} x2={sx(p.x) + 4} y1={sy(p.yHigh)} y2={sy(p.yHigh)} />
                        </g>
                    ))}
                    {labels.map((label, i) => label.leader && (
                        <line key={`l${label.id}`} x1={sx(points[i].x)} y1={sy(points[i].y)} x2={label.anchorX} y2={label.anchorY} stroke="var(--ink-muted)" strokeWidth={1} />
                    ))}
                    {points.map((p) => (
                        <g key={p.id}>
                            <StatusMark x={sx(p.x)} y={sy(p.y)} reliable={p.reliable} r={expanded ? 7 : 6} />
                            <circle
                                cx={sx(p.x)} cy={sy(p.y)} r={14} fill="transparent" tabIndex={0} aria-label={p.tooltip.join(', ')}
                                onMouseEnter={() => setHover({ x: sx(p.x), y: sy(p.y), lines: p.tooltip })}
                                onFocus={() => setHover({ x: sx(p.x), y: sy(p.y), lines: p.tooltip })}
                                onMouseLeave={() => setHover(null)} onBlur={() => setHover(null)}
                            />
                        </g>
                    ))}
                    {labels.map((label, i) => (
                        <text key={`t${label.id}`} x={label.x + 2} y={label.y + label.height / 2} dy="0.32em" fontSize={fontSize} fill="var(--ink-body)" pointerEvents="none">
                            {points[i].label}
                        </text>
                    ))}
                </svg>
            )}
            <TooltipBox hover={hover} />
        </div>
    );
}

// low/high: intervallo al 95% (stessa scala di value), disegnato come baffo sulla barra.
export interface BarDatum { id: string; label: string; value: number; low?: number; high?: number; reliable: boolean; tooltip: string[] }

// Barre orizzontali: nome breve a sinistra, valore a destra della barra.
export function WinBars({ bars, expanded, ariaLabel }: { bars: BarDatum[]; expanded: boolean; ariaLabel: string }) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const [hover, setHover] = useState<Hover | null>(null);
    const fontSize = expanded ? FONT + 2 : FONT;
    const rowH = expanded ? 40 : 30;
    const labelW = Math.min(Math.max(...bars.map((b) => estimateTextWidth(b.label, fontSize)), 80) + 8, Math.max(120, width * 0.45));
    const m = { top: 8, right: 52, bottom: 26, left: labelW };
    const plotW = Math.max(0, width - m.left - m.right);
    const height = m.top + bars.length * rowH + m.bottom;
    const sx = (v: number) => m.left + (v / 100) * plotW;
    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block">
                    {[0, 25, 50, 75, 100].map((t) => (
                        <g key={t}>
                            <line x1={sx(t)} x2={sx(t)} y1={m.top} y2={m.top + bars.length * rowH} stroke={t === 50 ? 'var(--line-strong)' : 'var(--line)'} />
                            <text x={sx(t)} y={height - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}%</text>
                        </g>
                    ))}
                    {bars.map((b, i) => {
                        const y = m.top + i * rowH;
                        const barH = rowH - 10;
                        const w = Math.max(2, sx(b.value) - m.left);
                        return (
                            <g key={b.id}
                                onMouseEnter={() => setHover({ x: m.left + w / 2, y: y + 4, lines: b.tooltip })}
                                onMouseLeave={() => setHover(null)}>
                                <rect x={0} y={y} width={width} height={rowH} fill="transparent" />
                                <text x={m.left - 8} y={y + rowH / 2} dy="0.32em" textAnchor="end" fontSize={fontSize} fill="var(--ink-body)">{b.label}</text>
                                <path d={`M${m.left} ${y + 5} H${m.left + w - 4} Q${m.left + w} ${y + 5} ${m.left + w} ${y + 9} V${y + 5 + barH - 4} Q${m.left + w} ${y + 5 + barH} ${m.left + w - 4} ${y + 5 + barH} H${m.left} Z`}
                                    fill={b.reliable ? 'var(--success)' : 'var(--danger)'} />
                                {b.low !== undefined && b.high !== undefined && (
                                    <g stroke="var(--ink-strong, var(--ink-body))" strokeWidth={1.25}>
                                        <line x1={sx(b.low)} x2={sx(b.high)} y1={y + rowH / 2} y2={y + rowH / 2} />
                                        <line x1={sx(b.low)} x2={sx(b.low)} y1={y + rowH / 2 - 4} y2={y + rowH / 2 + 4} />
                                        <line x1={sx(b.high)} x2={sx(b.high)} y1={y + rowH / 2 - 4} y2={y + rowH / 2 + 4} />
                                    </g>
                                )}
                                <text x={Math.max(m.left + w, b.high !== undefined ? sx(b.high) : 0) + 6} y={y + rowH / 2} dy="0.32em" fontSize={fontSize} fill="var(--ink-body)" className="tabular-nums">{b.value.toFixed(1)}%</text>
                            </g>
                        );
                    })}
                </svg>
            )}
            <TooltipBox hover={hover} />
        </div>
    );
}

export interface DotRow { id: string; label: string; values: (number | null)[]; tooltip: string[] }

// Un modello per riga, tre punti (uno per dimensione) sulla stessa scala 0-100%.
export function DimensionDots({ rows, series, expanded, ariaLabel }: { rows: DotRow[]; series: string[]; expanded: boolean; ariaLabel: string }) {
    const [ref, width] = useWidth<HTMLDivElement>();
    const [hover, setHover] = useState<Hover | null>(null);
    const fontSize = expanded ? FONT + 2 : FONT;
    const rowH = expanded ? 40 : 30;
    const labelW = Math.min(Math.max(...rows.map((r) => estimateTextWidth(r.label, fontSize)), 80) + 8, Math.max(120, width * 0.45));
    const m = { top: 8, right: 20, bottom: 26, left: labelW };
    const plotW = Math.max(0, width - m.left - m.right);
    const height = m.top + rows.length * rowH + m.bottom;
    // Scala stretta intorno ai dati, per vedere le differenze: da 20% a 80% se bastano.
    const all = rows.flatMap((r) => r.values.filter((v): v is number => typeof v === 'number'));
    const lo = Math.max(0, Math.min(20, Math.floor(Math.min(...all, 50) / 10) * 10));
    const hi = Math.min(100, Math.max(80, Math.ceil(Math.max(...all, 50) / 10) * 10));
    const sx = (v: number) => m.left + ((v - lo) / (hi - lo)) * plotW;
    return (
        <div ref={ref} className="relative" role="img" aria-label={ariaLabel}>
            {width > 0 && (
                <svg width={width} height={height} className="block">
                    {ticks(hi - lo, 10).map((d) => lo + d).map((t) => (
                        <g key={t}>
                            <line x1={sx(t)} x2={sx(t)} y1={m.top} y2={m.top + rows.length * rowH} stroke={t === 50 ? 'var(--line-strong)' : 'var(--line)'} />
                            <text x={sx(t)} y={height - 8} textAnchor="middle" fontSize={FONT} fill="var(--ink-muted)">{t}%</text>
                        </g>
                    ))}
                    {rows.map((r, i) => {
                        const cy = m.top + i * rowH + rowH / 2;
                        const present = r.values.filter((v): v is number => typeof v === 'number');
                        return (
                            <g key={r.id}
                                onMouseEnter={() => setHover({ x: sx(present.length ? present.reduce((a, b) => a + b) / present.length : 50), y: cy - 8, lines: r.tooltip })}
                                onMouseLeave={() => setHover(null)}>
                                <rect x={0} y={cy - rowH / 2} width={width} height={rowH} fill="transparent" />
                                <text x={m.left - 8} y={cy} dy="0.32em" textAnchor="end" fontSize={fontSize} fill="var(--ink-body)">{r.label}</text>
                                {present.length > 1 && (
                                    <line x1={sx(Math.min(...present))} x2={sx(Math.max(...present))} y1={cy} y2={cy} stroke="var(--line-strong)" strokeWidth={2} />
                                )}
                                {r.values.map((v, s) => typeof v === 'number' && (
                                    <circle key={series[s]} cx={sx(v)} cy={cy} r={expanded ? 7 : 6} fill={SERIES[s]} stroke="var(--surface)" strokeWidth={2} />
                                ))}
                            </g>
                        );
                    })}
                </svg>
            )}
            <TooltipBox hover={hover} />
        </div>
    );
}

export interface HeatRow { id: string; label: string; cells: (number | null)[]; praise: number | null }

// Semaforo per colonna: verde = migliore della colonna, giallo = a metà, rosso = peggiore.
// La scala va dal minimo al massimo dei valori mostrati, così le differenze piccole si vedono.
function trafficLight(value: number, min: number, max: number, lowerIsBetter = false) {
    let t = max > min ? (value - min) / (max - min) : 0.5;
    if (lowerIsBetter) t = 1 - t;
    const hue = Math.round(t * 130); // 0 rosso, ~55 giallo, 130 verde
    return `color-mix(in oklab, hsl(${hue} 75% 50%) 42%, var(--surface))`;
}

function range(values: (number | null)[]) {
    const nums = values.filter((v): v is number => typeof v === 'number');
    return nums.length ? { min: Math.min(...nums), max: Math.max(...nums) } : { min: 0, max: 0 };
}
export function GridHeatmap({ rows, columns, praiseLabel, modelLabel, expanded }: {
    rows: HeatRow[];
    columns: string[];
    praiseLabel: string;
    modelLabel: string;
    expanded: boolean;
}) {
    const ranges = columns.map((_, i) => range(rows.map((r) => r.cells[i])));
    const praiseRange = range(rows.map((r) => r.praise));
    return (
        <div className="overflow-x-auto" tabIndex={0}>
            <table className={cn('w-full border-separate border-spacing-[2px] text-ink-body', expanded ? 'text-base' : 'text-sm')}>
                <thead>
                    <tr>
                        <th scope="col" className="px-2 py-1 text-left text-xs font-semibold text-ink-muted">{modelLabel}</th>
                        {columns.map((c) => <th key={c} scope="col" className="px-2 py-1 text-center text-xs font-semibold text-ink-muted">{c}</th>)}
                        <th scope="col" className="px-2 py-1 text-center text-xs font-semibold text-ink-muted">{praiseLabel}</th>
                    </tr>
                </thead>
                <tbody>
                    {rows.map((r) => (
                        <tr key={r.id}>
                            <th scope="row" className="whitespace-nowrap px-2 py-1 text-left font-medium text-ink">{r.label}</th>
                            {r.cells.map((v, i) => (
                                <td key={columns[i]} className="rounded-control px-2 py-1.5 text-center tabular-nums text-ink"
                                    style={{ background: typeof v === 'number' ? trafficLight(v, ranges[i].min, ranges[i].max) : 'var(--surface-sunken)' }}>
                                    {typeof v === 'number' ? v.toFixed(2) : '–'}
                                </td>
                            ))}
                            <td className="rounded-control px-2 py-1.5 text-center tabular-nums text-ink"
                                style={{ background: typeof r.praise === 'number' ? trafficLight(r.praise, praiseRange.min, praiseRange.max, true) : 'var(--surface-sunken)' }}>
                                {typeof r.praise === 'number' ? r.praise.toFixed(2) : '–'}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

// uncertain: intervallo troppo largo per leggere la casella (vince sulla soglia dei confronti).
export interface WinCell { value: number | null; pairs: number; uncertain?: boolean }
export interface WinHeatRow { id: string; label: string; cells: Record<string, WinCell | undefined> }

// Mappa modelli × strumenti: quota di confronti vinti, divergente intorno al 50%
// (blu sopra, arancio sotto, grigio alla parità). Le caselle incerte (intervallo
// largo o pochi confronti) sono tratteggiate; il nome dello strumento apre i suoi grafici.
export function WinHeatmap({ rows, columns, few, modelLabel, pairsLabel, onPick, expanded }: {
    rows: WinHeatRow[];
    columns: string[];
    few: number;
    modelLabel: string;
    pairsLabel: (n: number) => string;
    onPick: (column: string) => void;
    expanded: boolean;
}) {
    const fill = (v: number) => {
        const share = Math.round(Math.min(1, Math.abs(v - 50) / 30) * 60);
        return `color-mix(in oklab, ${v >= 50 ? 'var(--lb-s1)' : 'var(--lb-s2)'} ${share}%, var(--surface-sunken))`;
    };
    const hatch = 'repeating-linear-gradient(45deg, transparent 0 4px, color-mix(in oklab, var(--ink-muted) 22%, transparent) 4px 5px)';
    return (
        <div className="overflow-x-auto" tabIndex={0}>
            <table className={cn('w-full border-separate border-spacing-[2px] text-ink-body', expanded ? 'text-base' : 'text-sm')}>
                <thead>
                    <tr>
                        <th scope="col" className="px-2 py-1 text-left text-xs font-semibold text-ink-muted">{modelLabel}</th>
                        {columns.map((c) => (
                            <th key={c} scope="col" className="px-1 py-1 text-center text-xs font-semibold">
                                <button type="button" onClick={() => onPick(c)} className="rounded-control px-1 text-link underline-offset-2 hover:underline">{c}</button>
                            </th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {rows.map((r) => (
                        <tr key={r.id}>
                            <th scope="row" className="whitespace-nowrap px-2 py-1 text-left font-medium text-ink">{r.label}</th>
                            {columns.map((c) => {
                                const cell = r.cells[c];
                                if (!cell || cell.value === null) return <td key={c} className="rounded-control bg-surface-sunken px-2 py-1.5 text-center text-ink-muted">–</td>;
                                const few_ = cell.uncertain ?? cell.pairs < few;
                                return (
                                    <td key={c} title={`${r.label} · ${c}: ${cell.value.toFixed(1)}% · ${pairsLabel(cell.pairs)}`}
                                        className={cn('rounded-control px-2 py-1.5 text-center tabular-nums', few_ ? 'text-ink-muted' : 'text-ink')}
                                        style={{ background: few_ ? `${hatch}, ${fill(cell.value)}` : fill(cell.value) }}>
                                        {Math.round(cell.value)}%
                                        {expanded && <span className="block text-xs text-ink-muted">{pairsLabel(cell.pairs)}</span>}
                                    </td>
                                );
                            })}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
