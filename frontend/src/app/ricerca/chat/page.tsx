'use client';

import { Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { AlertTriangle, ArrowDownRight } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { ChatMarkdown } from '@/components/ui/ChatMarkdown';
import { Field, Select } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { useLiveRefresh } from '@/lib/use-live-refresh';
import {
    chatRounds,
    filterChats,
    pairSteps,
    type ChatDetail,
    type ChatIndexItem,
    type ChatIndexResponse,
    type ChatTurn,
    type DefectSeverity,
} from '@/lib/research-chats';
import { ABSOLUTE_DOMAIN } from '@/lib/research-leaderboard';
import { cn } from '@/lib/utils';
import { scaleColor, valueColor } from '@/lib/value-scale';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const SEVERITY_POS: Record<DefectSeverity, number> = { grave: 0, media: 0.35, lieve: 0.65 };

export default function ResearchChatsPage() {
    return (
        <Suspense fallback={null}>
            <ResearchChats />
        </Suspense>
    );
}

function ResearchChats() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const router = useRouter();
    const pathname = usePathname();
    const searchParams = useSearchParams();

    const [load, setLoad] = useState<Load>('loading');
    const [indexData, setIndexData] = useState<ChatIndexResponse | null>(null);
    const [detailLoad, setDetailLoad] = useState<Load>('ready');
    const [detail, setDetail] = useState<ChatDetail | null>(null);
    const [compareDetail, setCompareDetail] = useState<ChatDetail | null>(null);
    const [brokenCursor, setBrokenCursor] = useState(0);

    const giro = searchParams.get('giro') ?? 'all';
    const folder = searchParams.get('folder') ?? 'all';
    const instrument = searchParams.get('instrument') ?? 'all';
    const persona = searchParams.get('persona') ?? 'all';
    const severity = searchParams.get('severity') ?? 'all';
    const defect = searchParams.get('defect') ?? 'all';
    const compare = searchParams.get('compare') ?? '';
    const requestedFile = searchParams.get('file') ?? '';
    const turnParam = searchParams.get('turn');
    const highlightTurn = turnParam !== null && /^\d+$/.test(turnParam) ? Number(turnParam) : null;

    const updateParams = useCallback((patch: Record<string, string | null>) => {
        const params = new URLSearchParams(searchParams.toString());
        for (const [k, v] of Object.entries(patch)) {
            if (!v || v === 'all') params.delete(k);
            else params.set(k, v);
        }
        const q = params.toString();
        router.replace(q ? `${pathname}?${q}` : pathname, { scroll: false });
    }, [pathname, router, searchParams]);

    const fetchIndex = useCallback(async (silent = false): Promise<boolean> => {
        if (!silent) setLoad('loading');
        try {
            const res = await apiFetch('/api/research/chats');
            if (res.status === 404) {
                setLoad('unavailable');
                return false;
            }
            if (!res.ok) {
                if (!silent) setLoad('error');
                return false;
            }
            setIndexData(await res.json());
            setLoad('ready');
            return true;
        } catch {
            if (!silent) setLoad('error');
            return false;
        }
    }, []);
    const lastUpdated = useLiveRefresh(fetchIndex);

    const allChats = useMemo(() => indexData?.chats ?? [], [indexData]);
    const giri = useMemo(() => chatRounds(allChats), [allChats]);
    const folders = useMemo(() => [...new Set(allChats.map((c) => c.cartella))].sort(), [allChats]);
    const instruments = useMemo(() => [...new Set(allChats.map((c) => c.strumento))].sort(), [allChats]);
    const personas = useMemo(() => [...new Set(allChats.map((c) => c.studente).filter(Boolean))].sort(), [allChats]);
    const defects = useMemo(() => [...new Set(allChats.flatMap((c) => c.difetti))].sort(), [allChats]);

    const filtered = useMemo(
        () => filterChats(allChats, { giro, folder, instrument, persona, severity, defect }),
        [allChats, giro, folder, instrument, persona, severity, defect],
    );

    const activeChat: ChatIndexItem | null = useMemo(() => {
        if (filtered.length === 0) return null;
        if (requestedFile) {
            const exact = filtered.find((c) => c.file === requestedFile && (folder === 'all' || c.cartella === folder));
            if (exact) return exact;
        }
        return filtered[0];
    }, [filtered, folder, requestedFile]);

    const leftFolder = folder !== 'all' ? folder : activeChat?.cartella ?? '';
    const commonPairs = useMemo(() => {
        if (!compare || !leftFolder) return [];
        const leftFiles = new Map(allChats.filter((c) => c.cartella === leftFolder).map((c) => [c.file, c]));
        return allChats.filter((c) => c.cartella === compare && leftFiles.has(c.file));
    }, [allChats, compare, leftFolder]);

    const activePairFile = useMemo(() => {
        if (!compare) return '';
        if (requestedFile && commonPairs.some((c) => c.file === requestedFile)) return requestedFile;
        return commonPairs[0]?.file ?? '';
    }, [commonPairs, compare, requestedFile]);

    useEffect(() => {
        let alive = true;
        if (compare) {
            if (!leftFolder || !activePairFile) {
                // eslint-disable-next-line react-hooks/set-state-in-effect -- reset detail when pair missing
                setDetail(null);
                setCompareDetail(null);
                return;
            }
            setDetailLoad('loading');
            Promise.all([
                apiFetch(`/api/research/chats/detail?folder=${encodeURIComponent(leftFolder)}&file=${encodeURIComponent(activePairFile)}`),
                apiFetch(`/api/research/chats/detail?folder=${encodeURIComponent(compare)}&file=${encodeURIComponent(activePairFile)}`),
            ]).then(async ([r1, r2]) => {
                if (!alive) return;
                if (!r1.ok || !r2.ok) {
                    setDetailLoad('error');
                    return;
                }
                setDetail(await r1.json());
                setCompareDetail(await r2.json());
                setDetailLoad('ready');
            }).catch(() => { if (alive) setDetailLoad('error'); });
            return () => { alive = false; };
        }
        setCompareDetail(null);
        if (!activeChat) {
            setDetail(null);
            return;
        }
        setDetailLoad('loading');
        apiFetch(`/api/research/chats/detail?folder=${encodeURIComponent(activeChat.cartella)}&file=${encodeURIComponent(activeChat.file)}`)
            .then(async (res) => {
                if (!alive) return;
                if (!res.ok) return setDetailLoad('error');
                setDetail(await res.json());
                setDetailLoad('ready');
            }).catch(() => { if (alive) setDetailLoad('error'); });
        return () => { alive = false; };
    }, [activeChat, activePairFile, compare, leftFolder]);

    useEffect(() => {
        if (detailLoad === 'ready' && highlightTurn !== null) {
            document.getElementById(`turn-${highlightTurn}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }, [detailLoad, detail, highlightTurn]);

    const brokenTurns = useMemo(
        () => (detail?.turns ?? []).filter((t) => t.role === 'assistant' && (t.blockers?.length ?? 0) > 0),
        [detail],
    );

    const jumpToNextBroken = () => {
        if (brokenTurns.length === 0) return;
        const idx = brokenCursor % brokenTurns.length;
        const target = brokenTurns[idx];
        setBrokenCursor((idx + 1) % brokenTurns.length);
        document.getElementById(`turn-${target.i}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    };

    const pairedGroups = useMemo(
        () => (compare && detail && compareDetail ? pairSteps(detail, compareDetail) : []),
        [compare, compareDetail, detail],
    );

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('chats.title')} subtitle={text('chats.subtitle')} />
                {lastUpdated && (
                    <p className="text-xs text-ink-muted">
                        {text('live.updated', { time: lastUpdated.toLocaleTimeString(lang, { hour: '2-digit', minute: '2-digit' }) })}
                    </p>
                )}
                {load === 'loading' && <SkeletonEntryList rows={3} />}
                {load === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {load === 'error' && (
                    <Callout variant="danger">
                        <p>{text('evaluations.loadError')}</p>
                        <Button variant="secondary" size="sm" className="mt-2" onClick={() => void fetchIndex()}>{text('evaluations.retry')}</Button>
                    </Callout>
                )}
                {load === 'ready' && indexData && !indexData.available && <Callout>{text('chats.missing')}</Callout>}
                {load === 'ready' && indexData?.available && (
                    <>
                        <section className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
                            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                                <Field label={text('chats.filter.giro')}>
                                    <Select value={giro} onChange={(e) => updateParams({ giro: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.giroAll')}</option>
                                        {giri.map((g) => <option key={g} value={g}>{text('chats.filter.giroRound', { id: g })}</option>)}
                                        <option value="twins">{text('chats.filter.giroTwins')}</option>
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.variant')}>
                                    <Select value={folder} onChange={(e) => updateParams({ folder: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.allVariants')}</option>
                                        {folders.map((f) => <option key={f} value={f}>{f}</option>)}
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.instrument')}>
                                    <Select value={instrument} onChange={(e) => updateParams({ instrument: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.allInstruments')}</option>
                                        {instruments.map((ins) => <option key={ins} value={ins}>{ins}</option>)}
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.persona')}>
                                    <Select value={persona} onChange={(e) => updateParams({ persona: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.allPersonas')}</option>
                                        {personas.map((p) => <option key={p} value={p}>{p}</option>)}
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.severity')}>
                                    <Select value={severity} onChange={(e) => updateParams({ severity: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.allSeverities')}</option>
                                        <option value="any">{text('chats.filter.anyBroken')}</option>
                                        <option value="grave">{text('leaderboard.severity.grave')}</option>
                                        <option value="media">{text('leaderboard.severity.media')}</option>
                                        <option value="lieve">{text('leaderboard.severity.lieve')}</option>
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.defect')}>
                                    <Select value={defect} onChange={(e) => updateParams({ defect: e.target.value, file: null, turn: null })}>
                                        <option value="all">{text('chats.filter.allDefects')}</option>
                                        {defects.map((d) => <option key={d} value={d}>{d}</option>)}
                                    </Select>
                                </Field>
                                <Field label={text('chats.filter.compare')} className="sm:col-span-2">
                                    <Select value={compare} onChange={(e) => updateParams({ compare: e.target.value || null, turn: null })}>
                                        <option value="">{text('chats.filter.noCompare')}</option>
                                        {folders.filter((f) => f !== leftFolder).map((f) => <option key={f} value={f}>{f}</option>)}
                                    </Select>
                                </Field>
                            </div>
                            <div className="flex flex-wrap items-center gap-3 text-xs text-ink-muted">
                                <span>{text('chats.count', { n: filtered.length })}</span>
                                {(giro !== 'all' || folder !== 'all' || instrument !== 'all' || persona !== 'all' || severity !== 'all' || defect !== 'all' || compare) && (
                                    <Button variant="ghost" size="sm" onClick={() => router.replace(pathname, { scroll: false })}>
                                        {text('chats.filter.reset')}
                                    </Button>
                                )}
                            </div>
                        </section>

                        {compare ? (
                            <section className="space-y-4">
                                <div className="flex flex-wrap items-center gap-3 rounded-card border border-line bg-surface p-4 shadow-card">
                                    <h2 className="text-base font-semibold text-ink">{text('chats.sideBySide')}: {leftFolder} ↔ {compare}</h2>
                                    {commonPairs.length > 0 && (
                                        <div className="ml-auto w-full sm:w-72">
                                            <Field label={text('chats.sharedChat')}>
                                                <Select value={activePairFile} onChange={(e) => updateParams({ file: e.target.value })}>
                                                    {commonPairs.map((c) => (
                                                        <option key={c.file} value={c.file}>{c.strumento} · {c.studente} ({c.file})</option>
                                                    ))}
                                                </Select>
                                            </Field>
                                        </div>
                                    )}
                                </div>
                                {commonPairs.length === 0 ? (
                                    <Callout>{text('chats.noCommon')}</Callout>
                                ) : detailLoad === 'loading' ? (
                                    <SkeletonEntryList rows={3} />
                                ) : (
                                    <div className="space-y-4">
                                        {pairedGroups.map((group) => (
                                            <section key={group.step} className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
                                                <h3 className="text-sm font-semibold text-ink">{group.step}</h3>
                                                <div className="grid gap-4 lg:grid-cols-2">
                                                    <div className="space-y-3">
                                                        <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{leftFolder}</p>
                                                        {group.left.length === 0
                                                            ? <p className="text-xs text-ink-muted">{text('chats.missingTurn')}</p>
                                                            : group.left.map((t) => <TurnBubble key={t.i} turn={t} lang={lang} text={text} />)}
                                                    </div>
                                                    <div className="space-y-3">
                                                        <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">{compare}</p>
                                                        {group.right.length === 0
                                                            ? <p className="text-xs text-ink-muted">{text('chats.missingTurn')}</p>
                                                            : group.right.map((t) => <TurnBubble key={t.i} turn={t} lang={lang} text={text} />)}
                                                    </div>
                                                </div>
                                            </section>
                                        ))}
                                    </div>
                                )}
                            </section>
                        ) : filtered.length === 0 ? (
                            <Callout>{text('chats.empty')}</Callout>
                        ) : (
                            <div className="grid gap-4 lg:grid-cols-12">
                                <ul className="space-y-2 lg:col-span-4 lg:max-h-[calc(100vh-14rem)] lg:overflow-y-auto">
                                    {filtered.map((item) => {
                                        const selected = activeChat?.cartella === item.cartella && activeChat?.file === item.file;
                                        return (
                                            <li key={`${item.cartella}/${item.file}`}>
                                                <button
                                                    type="button"
                                                    onClick={() => updateParams({ folder: item.cartella, file: item.file, turn: null })}
                                                    className={cn(
                                                        'flex w-full flex-col gap-1.5 rounded-card border bg-surface p-3 text-left shadow-card transition-colors',
                                                        selected ? 'border-brand ring-2 ring-brand/30' : 'border-line hover:border-line-strong',
                                                    )}
                                                >
                                                    <div className="flex flex-wrap items-center gap-2">
                                                        <span className="text-xs font-semibold text-ink-muted">{item.strumento} · {item.studente}</span>
                                                        {item.giro && <span className="rounded-control bg-surface-sunken px-1.5 py-0.5 text-[11px] font-semibold text-ink-body">{item.giro}</span>}
                                                        {typeof item.assoluto === 'number' && (
                                                            <span className="ml-auto rounded-control px-2 py-0.5 text-xs font-semibold tabular-nums text-ink"
                                                                style={{ background: valueColor(item.assoluto, ABSOLUTE_DOMAIN) }}>
                                                                {item.assoluto.toFixed(1)}
                                                            </span>
                                                        )}
                                                    </div>
                                                    <p className="text-sm font-semibold text-ink [overflow-wrap:anywhere]">{item.cartella}</p>
                                                    {item.turni_rotti.length > 0 && (
                                                        <div className="flex flex-wrap gap-1">
                                                            {item.difetti.map((d) => (
                                                                <span key={d} className="rounded-control px-1.5 py-0.5 text-[11px] font-medium text-ink"
                                                                    style={{ background: scaleColor(item.gravita_peggiore ? SEVERITY_POS[item.gravita_peggiore] : 0.35) }}>
                                                                    {d}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    )}
                                                </button>
                                            </li>
                                        );
                                    })}
                                </ul>

                                <div className="min-w-0 space-y-4 lg:col-span-8">
                                    {detailLoad === 'loading' && <SkeletonEntryList rows={3} />}
                                    {detailLoad === 'error' && <Callout variant="danger">{text('evaluations.loadError')}</Callout>}
                                    {detailLoad === 'ready' && !detail && <Callout>{text('chats.selectPrompt')}</Callout>}
                                    {detailLoad === 'ready' && detail && (
                                        <>
                                            <section className="space-y-3 rounded-card border border-line bg-surface p-4 shadow-card">
                                                <div className="flex flex-wrap items-center gap-3">
                                                    <div className="min-w-0 flex-1">
                                                        <h2 className="text-lg font-semibold text-ink [overflow-wrap:anywhere]">
                                                            {detail.instrument} · {detail.persona} · {detail.folder}
                                                        </h2>
                                                        <p className="text-xs text-ink-muted">
                                                            {detail.channel ?? 'local'} · {detail.reasoning} · {detail.file}
                                                        </p>
                                                    </div>
                                                    {brokenTurns.length > 0 && (
                                                        <Button size="sm" variant="secondary" onClick={jumpToNextBroken}>
                                                            <ArrowDownRight className="h-4 w-4" aria-hidden="true" />
                                                            {text('chats.jumpBroken', { n: brokenTurns.length })}
                                                        </Button>
                                                    )}
                                                </div>
                                                {detail.scores && (
                                                    <details className="rounded-control border border-line bg-surface-sunken p-2.5 text-xs">
                                                        <summary className="cursor-pointer font-semibold text-ink">
                                                            {text('chats.profile', { profile: detail.profile })}
                                                        </summary>
                                                        <ul className="mt-2 flex flex-wrap gap-2">
                                                            {Object.entries(detail.scores).map(([code, val]) => {
                                                                const inv = detail.inverted_factors.includes(code);
                                                                return (
                                                                    <li key={code} className="rounded-control border border-line bg-surface px-2 py-1 tabular-nums text-ink-body">
                                                                        <strong>{code}</strong>: {val}
                                                                        {inv && <span className="ml-1 text-ink-muted">({text('chats.inverted')})</span>}
                                                                    </li>
                                                                );
                                                            })}
                                                        </ul>
                                                    </details>
                                                )}
                                            </section>

                                            <div className="space-y-3">
                                                {detail.turns.map((turn) => (
                                                    <TurnBubble
                                                        key={turn.i}
                                                        turn={turn}
                                                        highlighted={highlightTurn === turn.i}
                                                        lang={lang}
                                                        text={text}
                                                    />
                                                ))}
                                            </div>
                                        </>
                                    )}
                                </div>
                            </div>
                        )}
                    </>
                )}
            </section>
        </div>
    );
}

function TurnBubble({ turn, highlighted = false, lang, text }: { turn: ChatTurn; highlighted?: boolean; lang: string; text: Text }) {
    const isBot = turn.role === 'assistant';
    const hasBlockers = (turn.blockers?.length ?? 0) > 0;
    return (
        <article
            id={`turn-${turn.i}`}
            className={cn(
                'space-y-2 rounded-card border p-3 shadow-card',
                isBot ? 'bg-surface' : 'bg-surface-raised',
                highlighted ? 'border-brand ring-2 ring-brand/40' : hasBlockers ? 'border-danger' : 'border-line',
            )}
        >
            <header className="flex flex-wrap items-center gap-2 text-xs">
                <strong className="text-ink">
                    {isBot ? text('chats.turnBot', { n: turn.i + 1 }) : text('chats.turnStudent')}
                </strong>
                {turn.step && <span className="rounded-control bg-surface-sunken px-1.5 py-0.5 text-ink-muted">{turn.step}</span>}
                {typeof turn.seconds === 'number' && <span className="tabular-nums text-ink-muted">{text('chats.turnSeconds', { s: turn.seconds.toFixed(1) })}</span>}
                {typeof turn.first_token_seconds === 'number' && (
                    <span className="tabular-nums text-ink-muted">{text('chats.turnTtft', { s: turn.first_token_seconds.toFixed(2) })}</span>
                )}
                {(turn.signals?.length ?? 0) > 0 && (
                    <span className="rounded-control bg-brand-soft px-1.5 py-0.5 font-semibold text-link">
                        {turn.signals?.join(', ')}
                    </span>
                )}
                {hasBlockers && (turn.blockers ?? []).map((b) => (
                    <span key={b} className="inline-flex items-center gap-1 rounded-control px-2 py-0.5 font-semibold text-ink"
                        style={{ background: scaleColor(turn.worst_severity ? SEVERITY_POS[turn.worst_severity] : 0.35) }}>
                        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                        {b}
                    </span>
                ))}
            </header>
            {turn.error && <p className="text-xs font-semibold text-danger">{turn.error}</p>}
            {turn.content ? (
                isBot
                    ? <ChatMarkdown content={turn.content} locale={lang} errorMessage={text('evaluations.loadError')} />
                    : <p className="whitespace-pre-wrap text-sm text-ink-body">{turn.content}</p>
            ) : (
                <p className="text-xs italic text-ink-muted">–</p>
            )}
            {isBot && (turn.grid && Object.keys(turn.grid).length > 0 || turn.log) && (
                <details className="rounded-control border border-line bg-surface-sunken p-2 text-xs text-ink-muted">
                    <summary className="cursor-pointer font-semibold text-ink-body">{text('chats.turnDetails')}</summary>
                    <div className="mt-1.5 space-y-1">
                        {turn.grid && Object.keys(turn.grid).length > 0 && (
                            <p className="tabular-nums">{text('chats.turnGrid', { items: Object.entries(turn.grid).map(([k, v]) => `${k}=${v}`).join(' · ') })}</p>
                        )}
                        {turn.v3_code && Object.keys(turn.v3_code).length > 0 && (
                            <p className="tabular-nums">{text('chats.turnV3Code', { items: Object.entries(turn.v3_code).map(([k, v]) => `${k}=${v}`).join(' · ') })}</p>
                        )}
                        {turn.log && (
                            <p>{text('chats.turnModel', { provider: turn.log.provider ?? '', model: turn.log.model ?? '', attempts: turn.log.attempts?.length ?? 0 })}</p>
                        )}
                    </div>
                </details>
            )}
        </article>
    );
}
