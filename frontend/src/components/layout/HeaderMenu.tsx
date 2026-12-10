'use client';

import { useId, useState, useSyncExternalStore, type ReactNode } from 'react';
import Link from 'next/link';
import { Menu, type LucideIcon } from 'lucide-react';
import { getSelectedInstrumentId, subscribeToInstrument } from '@/lib/instrument';
import { useI18n } from '@/lib/i18n-context';
import { useDisclosure } from '@/lib/use-disclosure';
import type { HeaderLink, HeaderLinkKey } from '@/lib/header-navigation';
import { AccountItems, SignInLink } from './HeaderAccount';
import { HeaderCounselor } from './HeaderCounselor';
import { HeaderInstrument } from './HeaderInstrument';

const ROW = 'flex min-h-control w-full items-center gap-2 px-4 py-2 text-left text-sm text-ink-body hover:bg-surface-raised';

// Menu sotto 1024 px (P5): un pulsante «Menu» con etichetta e un pannello che
// si apre sotto la barra, a tutta larghezza sul telefono. Disclosure come gli
// altri pannelli dell'header (non un drawer modale): Tab lo attraversa, Escape
// lo chiude e riporta il focus al pulsante. Gruppi titolati nell'ordine
// navigazione (aree) → ricerca → supporto → conversazione → account e preferenze. Le
// riprese non stanno più qui: vivono nelle schede di «Primi passi / Riprendi il
// filo» e nell'Area personale. Le voci dell'account sono quelle del menu desktop.
export function HeaderMenu({ links, current, pathname, authenticated, account, servicesHref, servicesLabel, logoutHref, icons }: {
    links: HeaderLink[];
    current: HeaderLinkKey | null;
    pathname: string;
    authenticated: boolean;
    account: { label: string; detail: string | null; title: string } | null;
    servicesHref?: string;
    servicesLabel: string;
    logoutHref?: string;
    icons: Record<HeaderLinkKey, LucideIcon>;
}) {
    const { t } = useI18n();
    // L'id resta `mobile-menu`: lo cercano il dialog counselor e i test.
    const { open, containerRef, triggerRef, triggerProps, onBlur, close, closeToTrigger } = useDisclosure('mobile-menu');
    // Chiude anche quando la pagina cambia senza passare dal menu (indietro).
    const [openedOn, setOpenedOn] = useState(pathname);
    if (openedOn !== pathname) {
        setOpenedOn(pathname);
        if (open) close();
    }
    const instrument = useSyncExternalStore(subscribeToInstrument, getSelectedInstrumentId, () => null);
    const areas = links.filter((link) => link.group === 'area');
    const support = links.filter((link) => link.group === 'support');
    const research = links.filter((link) => link.group === 'research');

    const renderLink = (link: HeaderLink) => {
        const Icon = icons[link.key];
        return (
            <Link
                key={link.key}
                href={link.href}
                className={ROW}
                aria-current={link.key === current ? 'page' : undefined}
                onClick={(event) => {
                    closeToTrigger();
                    if (link.key === 'presentation' && pathname === '/' && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
                        event.preventDefault();
                        window.dispatchEvent(new CustomEvent('cb-navigate-intro'));
                    }
                }}
            >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{t(link.labelKey)}</span>
            </Link>
        );
    };

    return (
        // Senza `relative`: il pannello si posiziona sulla barra fissa, sotto di essa.
        <div ref={containerRef} onBlur={onBlur}>
            <button type="button" ref={triggerRef} {...triggerProps} className="console-topbar-action min-h-control font-semibold">
                <Menu className="h-5 w-5 shrink-0" aria-hidden="true" />
                <span>{t('header.menu')}</span>
            </button>
            {open && (
                <div
                    id="mobile-menu"
                    className="header-panel absolute inset-x-0 top-full z-[60] max-h-[calc(100dvh-4rem)] divide-y divide-line overflow-y-auto overscroll-contain border-b border-line bg-surface shadow-pop sm:left-auto sm:right-4 sm:mt-2 sm:max-h-[calc(100dvh-4.5rem)] sm:w-96 sm:rounded-control sm:border"
                >
                    <nav aria-label={t('header.menuNavigation')} className="divide-y divide-line">
                        {areas.length > 0 && <MenuGroup title={t('header.area')}>{areas.map(renderLink)}</MenuGroup>}
                        {research.length > 0 && <MenuGroup title={t('header.research')}>{research.map(renderLink)}</MenuGroup>}
                        <MenuGroup title={t('header.support')}>{support.map(renderLink)}</MenuGroup>
                    </nav>
                    {(instrument || authenticated) && (
                        <MenuGroup title={t('header.conversation')}>
                            {instrument && <div className="px-4 py-1"><HeaderInstrument /></div>}
                            {authenticated && <HeaderCounselor inline onNavigate={close} />}
                        </MenuGroup>
                    )}
                    <MenuGroup title={account ? t('header.account') : t('header.preferences')}>
                        <AccountItems
                            account={account}
                            servicesHref={servicesHref}
                            servicesLabel={servicesLabel}
                            logoutHref={logoutHref}
                            onNavigate={close}
                            getOpener={() => triggerRef.current}
                            signIn={authenticated ? undefined : <SignInLink pathname={pathname} row />}
                        />
                    </MenuGroup>
                </div>
            )}
        </div>
    );
}

function MenuGroup({ title, children }: { title: string; children: ReactNode }) {
    const id = useId();
    return (
        <div role="group" aria-labelledby={id} className="py-1">
            <div id={id} className="px-4 pb-1 pt-2 text-2xs font-semibold text-ink-muted">{title}</div>
            {children}
        </div>
    );
}
