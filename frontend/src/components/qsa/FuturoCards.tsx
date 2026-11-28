'use client';

import { useState } from 'react';
import { cn } from '@/lib/utils';
import { useI18n } from '@/lib/i18n-context';
import { futuroText } from '@/lib/i18n-futuro';
import { cardsMessage, toggleCard, type FuturoCard } from '@/lib/futuro-blocks';
import { Button } from '@/components/ui/Button';

// Card selezionabili del passo «Mi riconosco?». Il `kind` (real/near/...)
// resta nel dato e non viene mai mostrato: la persona vede solo il testo e la
// nota con cui il modello motiva la proposta.
export function FuturoCards({ cards, disabled, onSend }: {
    cards: FuturoCard[];
    disabled: boolean;
    onSend: (text: string) => void;
}) {
    const { lang } = useI18n();
    const [selected, setSelected] = useState<number[]>([]);
    const message = cardsMessage(lang, cards, selected);

    return <section aria-labelledby="futuro-cards-title" className="max-h-[55vh] space-y-3 overflow-y-auto border-t border-line bg-surface p-4">
        <h2 id="futuro-cards-title" className="text-sm font-semibold text-ink">{futuroText(lang, 'cards.title')}</h2>
        <p className="text-sm text-ink-muted">{futuroText(lang, 'cards.intro')}</p>
        <ul className="grid gap-2 sm:grid-cols-2">
            {cards.map((card, index) => {
                const pressed = selected.includes(index);
                return <li key={`${index}:${card.text}`}>
                    <button
                        type="button"
                        aria-pressed={pressed}
                        disabled={disabled}
                        onClick={() => setSelected(previous => toggleCard(previous, index))}
                        className={cn(
                            'min-h-control w-full rounded-control border p-3 text-left text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-60',
                            pressed
                                ? 'border-brand-line bg-brand-soft text-ink'
                                : 'border-line bg-surface text-ink-body hover:border-brand-line hover:bg-surface-raised',
                        )}
                    >
                        <span className="block font-semibold">{card.text}</span>
                        {card.note && <span className="mt-1 block text-xs text-ink-muted"><span className="font-semibold">{futuroText(lang, 'cards.notePrefix')}</span> {card.note}</span>}
                    </button>
                </li>;
            })}
        </ul>
        <Button
            type="button"
            disabled={disabled || !message}
            onClick={() => { onSend(message); setSelected([]); }}
        >
            {futuroText(lang, 'cards.send')}
        </Button>
    </section>;
}
