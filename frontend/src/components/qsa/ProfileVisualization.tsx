'use client';

import { useState } from 'react';
import { factorTranslationKey } from '@/lib/questionnaires';

import { cn } from '@/lib/utils';
import { Card } from '@/components/ui/Card';
import { RiasecProfile } from '@/components/qsa/RiasecProfile';
import { QuestionnaireConfig } from '@/lib/questionnaires';
import {
    ZTPIFactorCode,
    ZTPI_BTP_IDEAL,
    ZTPI_BTP_NEAR,
    analyzeZTPIScore
} from '@/lib/ztpi-model';
import { ArrowLeftRight, Circle, Triangle } from 'lucide-react';
import { useI18n } from '@/lib/i18n-context';

interface ProfileVisualizationProps {
    scores: Record<string, number>;
    questionnaire: QuestionnaireConfig;
}

// Sezioni del profilo (label tradotta via i18n: profile.section.<X>)
const SECTION_PREFIXES = new Set(['C', 'A', 'T', 'S', 'K', 'AD', 'F']);

type Translator = (key: string, vars?: Record<string, string | number>) => string;

// Tinte degli esiti di misura. `mark` e' la tacca satura sulla barra, dove il
// colore e' un segno e non un testo; `text` e `chip` sono la coppia leggibile
// del badge del punteggio. Prima il badge usava la stessa tinta per testo e
// fondo (fondo al 12,5%): 1.77-3.20:1, sotto la soglia AA, proprio sul numero
// che lo studente viene a leggere. La coppia -800 su -50 sta a 6.6-7.6:1, ed e'
// la stessa ricetta gia' usata dalle chip di sintesi in questo file.
// `glyph` e' il secondo canale: prima la fascia buona e quella da far crescere
// si distinguevano solo per tinta, e con una discromatopsia rosso-verde — circa
// l'8% degli uomini — la schermata dei risultati perdeva la sua distinzione
// principale. Il triangolo, il punto e il triangolo rovesciato (icone lucide) dicono
// lo stesso esito senza colore, e compaiono uguali nella barra e nella legenda.
// `band` e `bandText` sono variabili CSS, non hex: cosi' il tema scuro le
// ridefinisce dal remap centrale invece di restare fuori (vedi globals.css).
const OUTCOME_TONE = {
    strength: {
        mark: '#22c55e', text: '#166534', chip: '#f0fdf4', icon: Triangle, iconClass: 'fill-current',
        band: 'var(--zone-strength-band)', bandText: 'var(--zone-strength-text)',
    },
    adequate: {
        mark: '#eab308', text: '#854d0e', chip: '#fefce8', icon: Circle, iconClass: 'fill-current',
        band: 'var(--zone-adequate-band)', bandText: 'var(--zone-adequate-text)',
    },
    growth: {
        mark: '#ef4444', text: '#991b1b', chip: '#fef2f2', icon: Triangle, iconClass: 'rotate-180',
        band: 'var(--zone-growth-band)', bandText: 'var(--zone-growth-text)',
    },
} as const;

type Outcome = keyof typeof OUTCOME_TONE;

function OutcomeGlyph({ tone }: { tone: (typeof OUTCOME_TONE)[Outcome] }) {
    const Icon = tone.icon;
    return <Icon className={cn('h-2.5 w-2.5 shrink-0', tone.iconClass)} aria-hidden="true" />;
}
type Interpretation = { label: string; color: string; zone: 'low' | 'mid' | 'high'; tone: (typeof OUTCOME_TONE)[Outcome] };

const read = (label: string, outcome: Outcome, zone: 'low' | 'mid' | 'high'): Interpretation =>
    ({ label, color: OUTCOME_TONE[outcome].mark, zone, tone: OUTCOME_TONE[outcome] });

function getInterpretation(
    code: string,
    score: number,
    invertedSet: Set<string>,
    questionnaireId: string,
    t: Translator
): Interpretation {
    if (questionnaireId === 'ZTPI' && code.startsWith('T')) {
        const analysis = analyzeZTPIScore(code as ZTPIFactorCode, score);
        if (analysis.zone === 'ideal') return read(t('profile.legend.ztpiPositive'), 'strength', 'high');
        if (analysis.zone === 'near') return read(t('profile.legend.ztpiMid'), 'adequate', 'mid');
        return read(t('profile.growth'), 'growth', 'low');
    }

    if (questionnaireId === 'QPCC' && code === 'M2') return read(t('factor.QPCC.M2.name'), 'adequate', 'mid');
    const isInverted = invertedSet.has(code);

    let zone: 'low' | 'mid' | 'high';
    if (score <= 3) zone = 'low';
    else if (score <= 6) zone = 'mid';
    else zone = 'high';

    if (isInverted) {
        switch (zone) {
            case 'low': return read(t('profile.strength'), 'strength', zone);
            case 'mid': return read(t('profile.normal'), 'adequate', zone);
            case 'high': return read(t('profile.growth'), 'growth', zone);
        }
    } else {
        switch (zone) {
            case 'low': return read(t('profile.growth'), 'growth', zone);
            case 'mid': return read(t('profile.adequate'), 'adequate', zone);
            case 'high': return read(t('profile.strength'), 'strength', zone);
        }
    }
}

interface ScoreBarProps {
    questionnaireId: string;
    code: string;
    score: number;
    factorName: string;
    isInverted: boolean;
    interpretation: Interpretation;
}

interface ScoreSegment {
    start: number;
    end: number;
    outcome: Outcome;
}

function makeZTPISegments(code: ZTPIFactorCode): ScoreSegment[] {
    const near = ZTPI_BTP_NEAR[code];
    const ideal = ZTPI_BTP_IDEAL[code];
    const segments: ScoreSegment[] = [];

    const pushSegment = (start: number, end: number, outcome: Outcome) => {
        if (start > end) return;
        segments.push({ start, end, outcome });
    };

    pushSegment(1, near.min - 1, 'growth');
    pushSegment(near.min, ideal.min - 1, 'adequate');
    pushSegment(ideal.min, ideal.max, 'strength');
    pushSegment(ideal.max + 1, near.max, 'adequate');
    pushSegment(near.max + 1, 9, 'growth');

    return segments;
}

// Una fascia della barra: banda, glifo dell'esito e intervallo di punteggio.
function ZoneBand({ outcome, label, width, divider }: { outcome: Outcome; label: string; width: string; divider: boolean }) {
    const tone = OUTCOME_TONE[outcome];
    return (
        <div
            className={cn('flex items-center justify-center gap-1 text-2xs font-semibold', divider && 'border-l border-slate-200')}
            style={{ width, backgroundColor: tone.band, color: tone.bandText }}
        >
            <OutcomeGlyph tone={tone} />
            {label}
        </div>
    );
}

function ScoreBar({ questionnaireId, code, score, factorName, isInverted, interpretation }: ScoreBarProps) {
    const { t } = useI18n();
    const markerPosition = ((score - 1) / 8) * 100;
    const isZTPI = questionnaireId === 'ZTPI' && code.startsWith('T');
    const isNeutral = questionnaireId === 'QPCC' && code === 'M2';
    const ztpiCode = code as ZTPIFactorCode;
    const ztpiSegments = isZTPI ? makeZTPISegments(ztpiCode) : [];

    return (
        <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-2 py-2 sm:flex sm:items-center sm:gap-3 sm:py-1">
            <div className="col-start-1 row-start-1 min-w-0 sm:w-44 sm:flex-shrink-0">
                <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold text-slate-700">{code}</span>
                    {isInverted && <ArrowLeftRight className="h-3 w-3 text-slate-500" aria-label={t('profile.invertedScale')} role="img" />}
                </div>
                <div className="text-xs text-slate-500 leading-tight break-words" title={factorName}>
                    {factorName}
                </div>
            </div>

            <div className="relative col-span-2 row-start-2 min-w-0 sm:flex-1">
                {isNeutral ? (
                    <div className="space-y-1">
                        <div className="flex h-6 items-center justify-center rounded-control border border-slate-200 bg-slate-100 text-2xs text-slate-600">1–9</div>
                        {/* La scala grigia non e' un errore: M2 si legge nel contesto,
                            senza fascia di forza o di crescita. */}
                        <p className="text-2xs leading-tight text-slate-500">{t('profile.QPCC.neutralNote')}</p>
                    </div>
                ) : isZTPI ? (
                    <div className="flex h-6 rounded-control overflow-hidden border border-slate-200">
                        {ztpiSegments.map((segment, idx) => (
                            <ZoneBand
                                key={`${segment.start}-${segment.end}`}
                                outcome={segment.outcome}
                                label={segment.start === segment.end ? `${segment.start}` : `${segment.start}-${segment.end}`}
                                width={`${((segment.end - segment.start + 1) / 9) * 100}%`}
                                divider={idx > 0}
                            />
                        ))}
                    </div>
                ) : (
                    <div className="flex h-6 rounded-control overflow-hidden border border-slate-200">
                        {/* L'esito si ribalta sui fattori invertiti: 1-3 e' una forza. */}
                        <ZoneBand outcome={isInverted ? 'strength' : 'growth'} label="1-3" width="33.333%" divider={false} />
                        <ZoneBand outcome="adequate" label="4-6" width="33.333%" divider />
                        <ZoneBand outcome={isInverted ? 'growth' : 'strength'} label="7-9" width="33.334%" divider />
                    </div>
                )}

                <div
                    className={cn("absolute top-0 h-6 w-1 rounded-full transition-all", isNeutral && "bg-slate-500")}
                    style={{
                        left: `calc(${markerPosition}% - 2px)`,
                        backgroundColor: isNeutral ? undefined : interpretation.color,
                        boxShadow: isNeutral ? undefined : `0 0 8px ${interpretation.color}`
                    }}
                />
            </div>

            <div className="col-start-2 row-start-1 w-24 flex-shrink-0 text-right">
                <span
                    className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold", isNeutral && "bg-slate-50 text-slate-700")}
                    style={{
                        backgroundColor: isNeutral ? undefined : interpretation.tone.chip,
                        color: isNeutral ? undefined : interpretation.tone.text,
                    }}
                >
                    <OutcomeGlyph tone={interpretation.tone} />
                    {score}
                </span>
                <div className="text-2xs text-slate-500 mt-0.5">
                    {interpretation.label}
                </div>
            </div>
        </div>
    );
}

export function ProfileVisualization({ scores, questionnaire }: ProfileVisualizationProps) {
    const { t, tf } = useI18n();
    const [view, setView] = useState<string>('all');
    if (questionnaire.id === 'RIASEC') {
        const dimensions = ['R', 'I', 'A', 'S', 'E', 'C'].map((code) => ({
            code,
            raw_total: scores[code] ?? 0,
            max_total: 40,
        }));
        return <RiasecProfile dimensions={dimensions} />;
    }
    const invertedSet = new Set(questionnaire.invertedFactors);
    const isZTPI = questionnaire.id === 'ZTPI';
    const positiveLegend = isZTPI ? t('profile.legend.ztpiPositive') : t('profile.strength');
    const midLegend = isZTPI ? t('profile.legend.ztpiMid') : t('profile.legend.midDefault');
    const isActiveQ = ['QSA', 'QSAr', 'ZTPI', 'SAVICKAS', 'EVENTO_STUDIO', 'EVENTO_PROFESSIONALE', 'FUTURO', 'QPCS', 'QPCC', 'QAP'].includes(questionnaire.id);
    const fullName = isActiveQ ? t(`q.${questionnaire.id}.fullName`) : questionnaire.fullName;

    // Group factors by prefix
    const columns = questionnaire.factorPrefix.map(prefix => ({
        prefix,
        entries: Object.entries(scores)
            .filter(([k]) => k.startsWith(prefix))
            .sort(([a], [b]) => a.localeCompare(b)),
    }));

    // Vista per area: stessi dati, una sola colonna alla volta; 'all' li mostra tutti.
    const areaLabel = (prefix: string) => questionnaire.id === 'QPCC' ? t(`dimension.QPCC.${prefix}`) : SECTION_PREFIXES.has(prefix) ? t(`profile.section.${prefix}`) : `${prefix}`;
    const activeView = columns.some(c => c.prefix === view) ? view : 'all';
    const visibleColumns = activeView === 'all' ? columns : columns.filter(c => c.prefix === activeView);
    const gridCols = visibleColumns.length === 1 ? '' : 'md:grid-cols-2';

    // Sintesi: classifica ogni fattore come forza / crescita e prende i primi 3.
    // ZTPI usa la zona (ideal=forza, far=crescita); gli altri usano soglie 7/3,
    // ribaltate per i fattori invertiti. rank = "quanto forte" per ordinare.
    type Ranked = { code: string; name: string; score: number; rank: number };
    const strengths: Ranked[] = [];
    const growth: Ranked[] = [];
    for (const [code, score] of Object.entries(scores)) {
        if (questionnaire.id === "QPCC" && code === "M2") continue;
        const factor = questionnaire.factors.find((f) => f.code === code);
        const name = tf(factorTranslationKey(questionnaire.id, code, 'name'), factor?.name || code);
        const inverted = invertedSet.has(code);
        let isStrength: boolean;
        let isGrowth: boolean;
        let rank: number;
        if (isZTPI && code.startsWith('T')) {
            const zone = getInterpretation(code, score, invertedSet, questionnaire.id, t).zone;
            isStrength = zone === 'high';
            isGrowth = zone === 'low';
            rank = score;
        } else {
            isStrength = inverted ? score <= 3 : score >= 7;
            isGrowth = inverted ? score >= 7 : score <= 3;
            rank = inverted ? 10 - score : score;
        }
        if (isStrength) strengths.push({ code, name, score, rank });
        else if (isGrowth) growth.push({ code, name, score, rank });
    }
    strengths.sort((a, b) => b.rank - a.rank);
    growth.sort((a, b) => a.rank - b.rank);
    const topStrengths = strengths.slice(0, 3);
    const topGrowth = growth.slice(0, 3);
    const hasSummary = topStrengths.length > 0 || topGrowth.length > 0;

    const renderChips = (items: Ranked[], tone: 'strength' | 'growth') => (
        <div className="flex min-w-0 max-w-full flex-wrap gap-1.5">
            {items.map((it) => (
                <span
                    key={it.code}
                    className={cn(
                        'inline-flex min-w-0 max-w-full items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs',
                        tone === 'strength'
                            ? 'border-success-line bg-success-soft text-success-ink'
                            : 'border-warning-line bg-warning-soft text-warning-ink',
                    )}
                    title={it.name}
                >
                    <span className="shrink-0 font-mono font-semibold">{it.code}</span>
                    <span className="min-w-0 max-w-[8.5rem] truncate font-medium">{it.name}</span>
                    <span className="shrink-0 rounded-full bg-white/70 px-1.5 font-semibold">{it.score}</span>
                </span>
            ))}
        </div>
    );

    return (
        <Card variant="flat" className="w-full space-y-3 py-4">
            <h3 className="text-base font-semibold text-center text-slate-800">{fullName}</h3>

            {/* Sintesi: il messaggio in 3 secondi prima del dettaglio barre. */}
            {hasSummary && (
                <div className="rounded-card border border-slate-200 bg-slate-50/60 p-3 space-y-3 animate-fade-in-up">
                    <div className="grid sm:grid-cols-2 gap-x-6 gap-y-3">
                        <div className="min-w-0 space-y-1.5">
                            <div className="flex items-center gap-1.5 text-xs font-semibold text-success-ink">
                                {t('profile.summary.strengths')}
                            </div>
                            {topStrengths.length > 0
                                ? renderChips(topStrengths, 'strength')
                                : <p className="text-xs text-slate-500">{t(questionnaire.id === 'QPCC' ? 'profile.QPCC.noStrengths' : 'profile.summary.balanced')}</p>}
                        </div>
                        <div className="min-w-0 space-y-1.5">
                            <div className="flex items-center gap-1.5 text-xs font-semibold text-warning-ink">
                                {t('profile.summary.growth')}
                            </div>
                            {topGrowth.length > 0
                                ? renderChips(topGrowth, 'growth')
                                : <p className="text-xs text-slate-500">{t('profile.summary.balanced')}</p>}
                        </div>
                    </div>
                    <p className="text-xs text-slate-500 text-center pt-0.5">{t('profile.summary.note')}</p>
                </div>
            )}

            {columns.length > 1 && (
                <div role="group" aria-label={t('profile.view.label')} className="flex flex-wrap justify-center gap-1.5">
                    {[['all', t('profile.view.all')], ...columns.map(c => [c.prefix, areaLabel(c.prefix)])].map(([key, label]) => (
                        <button
                            key={key}
                            type="button"
                            aria-pressed={activeView === key}
                            onClick={() => setView(key)}
                            className={cn(
                                'min-h-9 rounded-full border px-3 py-1 text-xs font-semibold transition-colors',
                                activeView === key
                                    ? 'border-indigo-700 bg-indigo-700 text-white'
                                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50',
                            )}
                        >
                            {label}
                        </button>
                    ))}
                </div>
            )}

            <div className={cn("grid gap-x-8 gap-y-2", gridCols)}>
                {visibleColumns.map(({ prefix, entries }) => {
                    const sectionLabel = areaLabel(prefix);
                    return (
                        <div key={prefix} className="space-y-0.5">
                            <h4 className={cn("text-sm font-semibold mb-1 pb-1 border-b border-line text-ink")}>
                                {sectionLabel}
                            </h4>
                            {entries.map(([code, score]) => {
                                const factor = questionnaire.factors.find(f => f.code === code);
                                const isInverted = invertedSet.has(code);
                                const interpretation = getInterpretation(code, score, invertedSet, questionnaire.id, t);
                                return (
                                    <ScoreBar
                                        key={code}
                                        questionnaireId={questionnaire.id}
                                        code={code}
                                        score={score}
                                        factorName={tf(factorTranslationKey(questionnaire.id, code, 'name'), factor?.name || code)}
                                        isInverted={isInverted}
                                        interpretation={interpretation}
                                    />
                                );
                            })}
                        </div>
                    );
                })}
            </div>

            {/* Legenda, in basso */}
            <div className="flex justify-center gap-4 text-xs flex-wrap pt-2 border-t border-slate-100">
                {/* Il campione della legenda e' la fascia vera, glifo compreso: chi non
                    distingue rosso e verde legge comunque quale banda e' quale. */}
                {([['strength', positiveLegend], ['adequate', midLegend], ['growth', t('profile.growth')]] as const).map(([outcome, label]) => (
                    <div key={outcome} className="flex items-center gap-2">
                        <span
                            className="flex h-5 w-5 items-center justify-center rounded-sm border border-slate-200 text-2xs font-semibold"
                            style={{ backgroundColor: OUTCOME_TONE[outcome].band, color: OUTCOME_TONE[outcome].bandText }}
                            aria-hidden="true"
                        >
                            <OutcomeGlyph tone={OUTCOME_TONE[outcome]} />
                        </span>
                        <span className="text-slate-600">{label}</span>
                    </div>
                ))}
                {questionnaire.id === 'QPCC' && (
                    <div className="flex items-center gap-2">
                        <span className="h-5 w-5 rounded-sm border border-slate-300 bg-slate-100" aria-hidden="true" />
                        <span className="text-slate-600">{t('profile.legend.neutralScale')}</span>
                    </div>
                )}
                {questionnaire.invertedFactors.length > 0 && (
                    <div className="flex items-center gap-1 text-slate-500">
                        <ArrowLeftRight className="h-3 w-3" aria-hidden />
                        <span>= {t('profile.invertedScale')}</span>
                    </div>
                )}
            </div>
        </Card>
    );
}
