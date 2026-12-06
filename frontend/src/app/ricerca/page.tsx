'use client';

import { useCallback } from 'react';
import Link from 'next/link';
import { ClipboardCheck, FileText, GitCompare, Trophy, type LucideIcon } from 'lucide-react';
import { PageHeader } from '@/components/ui/PageHeader';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';

const SECTIONS: { href: string; icon: LucideIcon; title: ResearchTextKey; body: ResearchTextKey }[] = [
    { href: '/ricerca/valutazioni', icon: ClipboardCheck, title: 'evaluations.title', body: 'home.evaluations' },
    { href: '/ricerca/classifica', icon: Trophy, title: 'leaderboard.title', body: 'home.leaderboard' },
    { href: '/ricerca/modifiche', icon: GitCompare, title: 'experiments.title', body: 'home.experiments' },
    { href: '/ricerca/documentazione', icon: FileText, title: 'docs.title', body: 'home.docs' },
];

// Ingresso delle pagine «Ricerca»: sull'istanza solo ricerca (RESEARCH_ONLY)
// ogni altra pagina porta qui. Il backend resta il guardiano di ogni sezione.
export default function ResearchHomePage() {
    const { lang } = useI18n();
    const text = useCallback((key: ResearchTextKey) => researchText(lang, key), [lang]);
    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('home.title')} subtitle={text('home.subtitle')} />
                <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                    {SECTIONS.map(({ href, icon: Icon, title, body }) => (
                        <li key={href}>
                            <Link href={href} className="flex h-full flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-card transition-colors hover:border-brand">
                                <Icon className="h-6 w-6 text-link" aria-hidden="true" />
                                <h2 className="text-lg font-semibold text-ink">{text(title)}</h2>
                                <p className="text-sm text-ink-muted">{text(body)}</p>
                                <span className="mt-auto pt-2 text-sm font-semibold text-link">{text('home.open')} →</span>
                            </Link>
                        </li>
                    ))}
                </ul>
            </section>
        </div>
    );
}
