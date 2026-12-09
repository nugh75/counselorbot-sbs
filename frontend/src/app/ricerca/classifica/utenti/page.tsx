'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Callout } from '@/components/ui/Callout';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';

interface UserScores {
    cases: number;
    criteria: { key: string; label: string; cases: number; score: number | null }[];
}

export default function UserChatScoresPage() {
    const { lang } = useI18n();
    const text = (key: ResearchTextKey, values?: Record<string, number>) => researchText(lang, key, values);
    const [data, setData] = useState<UserScores | null>(null);
    const [state, setState] = useState<'loading' | 'ready' | 'unavailable' | 'failed'>('loading');

    useEffect(() => {
        let active = true;
        apiFetch('/api/research/user-chat-scores')
            .then(async (res) => {
                if (!active) return;
                if (res.ok) {
                    setData(await res.json());
                    setState('ready');
                } else {
                    setState(res.status === 404 ? 'unavailable' : 'failed');
                }
            })
            .catch(() => { if (active) setState('failed'); });
        return () => { active = false; };
    }, []);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('source.userScores')} subtitle={text('source.userScoresNote')} />
                <div className="flex flex-wrap gap-4 text-sm font-semibold text-link">
                    <Link href="/ricerca/classifica" className="hover:underline">← {text('source.simulated')}</Link>
                    <Link href="/ricerca/valutazioni#chat-utenti" className="hover:underline">{text('evaluations.title')} →</Link>
                </div>
                {state === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {state === 'failed' && <Callout variant="danger">{text('evaluations.loadError')}</Callout>}
                {state === 'loading' && <SkeletonEntryList rows={2} />}
                {data?.cases === 0 && <Callout>{text('source.noUserCases')}</Callout>}
                {data && data.cases > 0 && (
                    <div className="space-y-3 overflow-x-auto rounded-card border border-line bg-surface p-4">
                        <p className="text-sm text-ink-body">{text('source.userCases', { n: data.cases })}</p>
                        <table className="w-full text-sm text-ink-body">
                            <thead className="bg-surface-sunken">
                                <tr>
                                    <th scope="col" className="p-2 text-left">{text('evaluations.calibration.criterion')}</th>
                                    <th scope="col" className="p-2 text-right">{text('source.ratedCases')}</th>
                                    <th scope="col" className="p-2 text-right">0–100</th>
                                </tr>
                            </thead>
                            <tbody>
                                {data.criteria.map((criterion) => (
                                    <tr key={criterion.key} className="border-t border-line">
                                        <th scope="row" className="p-2 text-left font-medium">{criterion.label}</th>
                                        <td className="p-2 text-right tabular-nums">{criterion.cases}</td>
                                        <td className="p-2 text-right tabular-nums">
                                            {criterion.score === null ? '–' : criterion.score.toFixed(1)}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </section>
        </div>
    );
}
