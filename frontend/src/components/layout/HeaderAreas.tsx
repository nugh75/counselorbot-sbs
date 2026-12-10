'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { ChevronDown, type LucideIcon } from 'lucide-react';
import { useI18n } from '@/lib/i18n-context';
import { useDisclosure } from '@/lib/use-disclosure';
import type { HeaderLink, HeaderLinkKey } from '@/lib/header-navigation';

// Ingresso alle aree nella barra desktop (P4): con una sola area un link
// «Area studente»; con più aree un selettore «Area» che mostra l'area corrente
// e apre l'elenco filtrato per ruolo. Disclosure come gli altri pannelli.
// Lo stesso selettore serve il gruppo «Ricerca» (`labelKey`, `panelId`).
export function HeaderAreas({ areas, current, icons, labelKey = 'header.area', panelId = 'area-panel' }: {
    areas: HeaderLink[];
    current: HeaderLinkKey | null;
    icons: Record<HeaderLinkKey, LucideIcon>;
    labelKey?: string;
    panelId?: string;
}) {
    const { t } = useI18n();
    const pathname = usePathname();
    const { open, containerRef, triggerRef, triggerProps, onBlur, close } = useDisclosure(panelId);

    if (areas.length === 0) return null;
    if (areas.length === 1) {
        const [area] = areas;
        const Icon = icons[area.key];
        return (
            <Link href={area.href} className="console-topbar-action" aria-current={area.key === current ? 'page' : undefined}>
                <Icon className="h-4 w-4 shrink-0" />
                <span className="whitespace-nowrap">{t(area.labelKey)}</span>
            </Link>
        );
    }

    const currentArea = areas.find((area) => area.key === current);
    const Icon = currentArea ? icons[currentArea.key] : null;
    return (
        <div className="relative" ref={containerRef} onBlur={onBlur}>
            <button
                type="button"
                ref={triggerRef}
                {...triggerProps}
                className="console-topbar-action"
                data-current={currentArea ? 'true' : undefined}
            >
                {Icon && <Icon className="h-4 w-4 shrink-0" />}
                <span className="whitespace-nowrap">{currentArea ? t(currentArea.labelKey) : t(labelKey)}</span>
                <ChevronDown className="h-4 w-4 shrink-0" />
            </button>
            {open && (
                <div id={panelId} className="header-panel absolute left-0 top-full z-[60] mt-2 w-64 rounded-control border border-line bg-surface py-1 shadow-pop">
                    {areas.map((area) => {
                        const AreaIcon = icons[area.key];
                        return (
                            <Link
                                key={area.key}
                                href={area.href}
                                onClick={(event) => {
                                    close();
                                    if (area.key === 'presentation' && pathname === '/' && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
                                        event.preventDefault();
                                        window.dispatchEvent(new CustomEvent('cb-navigate-intro'));
                                    }
                                }}
                                aria-current={area.key === current ? 'page' : undefined}
                                className="flex min-h-control w-full items-center gap-2 px-4 py-2 text-sm text-ink-body hover:bg-surface-raised"
                            >
                                <AreaIcon className="h-4 w-4 shrink-0" />
                                <span className="truncate">{t(area.labelKey)}</span>
                            </Link>
                        );
                    })}
                </div>
            )}
        </div>
    );
}
