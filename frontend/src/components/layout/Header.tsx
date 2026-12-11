'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { usePathname } from 'next/navigation';
import { BookOpen, Bot, ClipboardCheck, FileText, GitCompare, GraduationCap, House, LayoutDashboard, MessageSquare, MessagesSquare, Route, Settings, Trophy, User, type LucideIcon } from 'lucide-react';
import { HeaderAccount, SignInLink } from './HeaderAccount';
import { HeaderAreas } from './HeaderAreas';
import { HeaderAISource } from './HeaderAISource';
import { HeaderCounselor } from './HeaderCounselor';
import { HeaderInstrument } from './HeaderInstrument';
import { HeaderMenu } from './HeaderMenu';
import { Tooltip, TooltipProvider } from '@/components/ui/Tooltip';
import { cn } from '@/lib/utils';
import { getAuthUrls, getIdentity, logoutHref, type Identity } from '@/lib/auth';
import { currentHeaderLink, headerNavigation, type HeaderLinkKey } from '@/lib/header-navigation';
import { useUserAccess } from '@/lib/use-user-access';
import { useResearchAccess } from '@/lib/use-research-access';
import { useI18n } from '@/lib/i18n-context';
import { useResumeOverview } from '@/lib/resume-overview';
import { orientationLabelKey } from '@/lib/orientation-name';
import { isTeacher } from '@/lib/roles';

const LINK_ICONS: Record<HeaderLinkKey, LucideIcon> = {
    orientation: Route,
    assistant: Bot,
    guide: BookOpen,
    presentation: House,
    profile: User,
    'teacher-panel': GraduationCap,
    admin: Settings,
    'research-home': LayoutDashboard,
    'research-leaderboard': Trophy,
    'research-experiments': GitCompare,
    'research-chats': MessageSquare,
    'research-evaluations': ClipboardCheck,
    'research-docs': FileText,
    'research-playground': MessagesSquare,
};

const SEPARATOR = 'mx-1 h-5 w-px shrink-0 bg-line';

export function Header() {
    const { t } = useI18n();
    const { access, loading: accessLoading } = useUserAccess();
    const [identity, setIdentity] = useState<Identity | null | undefined>(undefined);
    const pathname = usePathname();
    // Il nome dello strumento cambia una sola volta: «Primi passi» finché non
    // esiste una traccia d'uso, poi «Riprendi il filo». Lo stato arriva dalle
    // stesse schede calcolate dal server.
    const resume = useResumeOverview(Boolean(identity?.authenticated));
    const research = useResearchAccess(Boolean(identity?.authenticated));

    useEffect(() => {
        getIdentity().then(setIdentity);
    }, []);

    // Una sola descrizione delle voci per barra e menu (P3 dell'audit navbar).
    const nav = headerNavigation({ identity, access, accessLoading, research });
    const current = currentHeaderLink(nav.links, pathname);
    const staff = Boolean(identity && (identity.is_admin || identity.is_researcher || isTeacher(identity)));
    const orientationLabel = orientationLabelKey(Boolean(resume.data?.started), staff);
    // Barra e menu leggono la stessa etichetta dinamica dello strumento.
    const links = nav.links.map(link => link.key === 'orientation' ? { ...link, labelKey: orientationLabel } : link);
    const authUrls = getAuthUrls();
    const servicesHref = nav.services === 'manager' ? authUrls.managerUrl : nav.services === 'portal' ? authUrls.portalUrl : undefined;
    const logoutUrl = nav.authenticated ? logoutHref() : undefined;

    // Barra desktop: prima l'ingresso alle aree, poi le icone di supporto.
    const workInline = (
        <nav aria-label={t('header.navigation')} className="hidden shrink-0 items-center gap-1 lg:flex">
            <HeaderAreas areas={links.filter(link => link.group === 'area')} current={current} icons={LINK_ICONS} />
            <HeaderAreas areas={links.filter(link => link.group === 'research')} current={current} icons={LINK_ICONS} labelKey="header.research" panelId="research-panel" />
            {links.filter(link => link.group === 'support').map((link) => {
                const Icon = LINK_ICONS[link.key];
                return (
                    <Tooltip key={link.key} content={t(link.labelKey)}>
                        <Link
                            href={link.href}
                            className="console-topbar-icon console-topbar-icon--lg shrink-0"
                            aria-label={t(link.labelKey)}
                            aria-current={link.key === current ? 'page' : undefined}
                        >
                            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                        </Link>
                    </Tooltip>
                );
            })}
        </nav>
    );

    return (
        <TooltipProvider delayDuration={300}>
            <header className="console-header fixed top-0 left-0 right-0 z-50">
                <div className="page-wide h-full flex items-center gap-4 px-4 sm:gap-4 sm:px-6">
                    <div className="flex shrink-0 items-center gap-4 min-w-0">
                        <Image src="/images/platform/bussola.png" alt="" width={32} height={32} className="h-8 w-8 shrink-0 object-contain" />
                        {/* CounselorBot e' il brand principale: titolo grande -> home. */}
                        {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
                        <a href="/" className="font-display block -m-2 p-2 text-lg sm:text-2xl font-semibold text-ink whitespace-nowrap hover:opacity-80 transition-opacity leading-none" aria-label={t('nav.homeAria')}>
                            CounselorBot
                        </a>
                    </div>

                    {nav.loading ? (
                        // Riserva lo spazio mentre l'identità arriva: niente layout shift.
                        <div className="hidden items-center gap-1 lg:flex" aria-hidden="true">
                            <span className="console-topbar-icon"><span className="block h-4 w-4 animate-pulse rounded-control bg-line" /></span>
                            <span className="console-topbar-icon"><span className="block h-4 w-4 animate-pulse rounded-control bg-line" /></span>
                        </div>
                    ) : workInline}

                    <div className="ml-auto flex min-w-0 items-center gap-1">
                        {/* Contesto della conversazione: strumento e counselor scelti,
                            Riprendi. Selezioni salvate, non la prova di una chat aperta. */}
                        {/* Istanza solo ricerca: niente chat, quindi niente strumento,
                            counselor e fonte AI. */}
                        {!research?.only && (
                            <div role="group" aria-label={t('header.conversation')} className="header-group hidden shrink-0 items-center gap-1 lg:flex">
                                <HeaderInstrument />
                                {nav.authenticated && <HeaderCounselor />}
                                {nav.authenticated && <HeaderAISource />}
                            </div>
                        )}

                        {!nav.loading && (
                            <>
                                <span className={cn(SEPARATOR, 'hidden lg:block')} />
                                <div className="hidden min-w-0 items-center gap-1 lg:flex">
                                    <HeaderAccount
                                        account={nav.account}
                                        servicesHref={servicesHref}
                                        servicesLabel={t('header.services')}
                                        logoutHref={logoutUrl}
                                    />
                                    {!nav.authenticated && <SignInLink pathname={pathname} />}
                                </div>

                                <div className="lg:hidden">
                                    <HeaderMenu
                                        links={links}
                                        current={current}
                                        pathname={pathname}
                                        authenticated={nav.authenticated}
                                        account={nav.account}
                                        servicesHref={servicesHref}
                                        servicesLabel={t('header.services')}
                                        logoutHref={logoutUrl}
                                        icons={LINK_ICONS}
                                    />
                                </div>
                            </>
                        )}
                    </div>
                </div>
            </header>
        </TooltipProvider>
    );
}
