'use client';

import { useSyncExternalStore } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { FlaskConical } from 'lucide-react';
import { useI18n } from '@/lib/i18n-context';
import { researchText } from '@/lib/i18n-research';
import { RESEARCH_PLAYGROUND } from '@/lib/research-access';
import { playgroundChoiceRaw, playgroundSummary, readPlaygroundChoice, showPlaygroundBar } from '@/lib/research-playground';

// Il segno cambia solo con una navigazione, che rifà il render: niente da ascoltare.
const subscribeNothing = () => () => undefined;

// «Prova chat» (#1234): a chat aperta, finché il segno della prova è attivo,
// ricorda con che cosa si sta provando. «Cambia» torna alla pagina di prova,
// che riparte dalle scelte salvate nella sessione.
export function ResearchPlaygroundBar() {
    const pathname = usePathname();
    const { lang } = useI18n();
    // sessionStorage solo nel browser: sul server e all'idratazione nessuna barra.
    // L'istantanea è il testo salvato, una stringa: stabile tra un render e l'altro.
    const saved = useSyncExternalStore(
        subscribeNothing,
        () => (showPlaygroundBar(pathname) ? playgroundChoiceRaw() ?? '' : null),
        () => null,
    );

    if (saved === null) return null;
    const text = (key: Parameters<typeof researchText>[1], values?: Record<string, string>) => researchText(lang, key, values);
    const summary = playgroundSummary(readPlaygroundChoice(), {
        counselorFallback: '—',
        modelCounselor: text('playground.modelCounselor'),
        reasoning: { on: text('playground.reasoning.on'), off: text('playground.reasoning.off') },
    });

    return (
        <div className="mx-auto mb-3 flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-1 rounded-control border border-line bg-surface px-3 py-1.5 text-xs text-ink-muted" role="status">
            <FlaskConical className="h-4 w-4 shrink-0 text-ink" aria-hidden="true" />
            <span className="font-semibold text-ink">{text('playground.bar.label')}</span>
            <span>· {text('playground.bar.counselor', { name: summary.counselor })}</span>
            <span>· {text('playground.bar.model', { name: summary.model })}</span>
            <span>
                · {summary.directives.length
                    ? text('playground.bar.directives', { keys: summary.directives.join(', ') })
                    : text('playground.bar.noDirectives')}
            </span>
            <Link href={RESEARCH_PLAYGROUND} className="ml-auto font-semibold text-link underline-offset-2 hover:underline">
                {text('playground.bar.change')}
            </Link>
        </div>
    );
}
