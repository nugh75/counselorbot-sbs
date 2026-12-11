// Global navbar (P3 of docs/operations/audit-navbar.md): one ordered
// description of the header links and of the conditions that show them, read
// by the desktop bar and by the compact menu alike. Pure data: Header maps
// `key` to an icon, `labelKey` to the current language, services and auth to
// the configured ai4auth/ai4educ URLs.
//
// Placement: from `lg` (1024px, P4) the bar shows the links with visible
// labels: the `area` group through the «Area» selector (a plain link when only
// one area is open), then the `support` group. Below `lg` (P5) the «Menu»
// panel lists the same groups under their titles, in the same order.

import type { Identity } from './auth';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { canUseAssistant, canUsePersonalPage, canUseResearchConsole, canUseTeacherAssistant } from './roles.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { isToolAllowed, type UserAccess } from './user-access.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { hasResearchSection, type ResearchAccess } from './research-access.ts';

export type HeaderLinkKey = 'orientation' | 'assistant' | 'guide' | 'presentation' | 'profile' | 'teacher-panel' | 'admin' | 'research-home' | 'research-leaderboard' | 'research-experiments' | 'research-chats' | 'research-evaluations' | 'research-docs' | 'research-playground';

// `support`: tools and help open to everyone allowed. `area`: the workspaces a
// person can enter (Studente / Docente / Amministrazione), the entries of the
// desktop «Area» selector (P4) and a group of the grouped mobile menu (P5).
// `research`: the «Ricerca» pages (#1140, #1141), only where the backend opens
// them (RESEARCH_PAGES and the teacher/researcher/admin role).
export type HeaderLinkGroup = 'support' | 'area' | 'research';

export interface HeaderLink {
    key: HeaderLinkKey;
    href: string;
    labelKey: string;
    group: HeaderLinkGroup;
}

export interface HeaderNavigationInput {
    // Effective identity (`getIdentity`): during a role preview it is the
    // previewed account, so the bar never adds the real admin's entries; /admin
    // keeps checking the real identity. `undefined` while /api/auth/me is
    // pending, `null` after an error, which reads as a guest.
    identity: Identity | null | undefined;
    // `null` before the first answer or after a failed read: no class filter,
    // the server stays the guard of every tool.
    access: UserAccess | null | undefined;
    accessLoading: boolean;
    // GET /research: `null`/absent hides the «Ricerca» group.
    research?: ResearchAccess | null;
}

export interface HeaderNavigation {
    // Identity pending: only the brand and the placeholders, no menu, so no
    // privileged entry can flash before the role is known.
    loading: boolean;
    authenticated: boolean;
    links: HeaderLink[];
    // Name on the account menu trigger and in the «Menu» panel: an identifier,
    // never a second door to /profilo (the «Area studente» entry is the one).
    // `detail` is the email or username shown under the name when it differs.
    account: { label: string; detail: string | null; title: string } | null;
    // ai4educ services: manager for admins, portal for researchers.
    services: 'manager' | 'portal' | null;
}

type Visible = (input: HeaderNavigationInput) => boolean;

const authenticated: Visible = ({ identity }) => Boolean(identity?.authenticated);
// Tool entries wait for the class access, then follow its filter.
const tool = (key: string): Visible => ({ access, accessLoading }) => !accessLoading && isToolAllowed(access, key);

// Order is the reading order of both the bar and the menu.
export const HEADER_LINKS: readonly (HeaderLink & { visible: Visible })[] = [
    {
        key: 'orientation', href: '/filo', labelKey: 'nav.orientation', group: 'support',
        visible: (input) => authenticated(input) && tool('bussola')(input),
    },
    {
        key: 'assistant', href: '/assistente', labelKey: 'assistant.title', group: 'support',
        visible: (input) => canUseAssistant(input.identity) && tool('assistant')(input),
    },
    // Interface guide: for everyone, guests included.
    { key: 'guide', href: '/guide', labelKey: 'nav.guide', group: 'support', visible: () => true },
    { key: 'presentation', href: '/?view=intro', labelKey: 'nav.presentation', group: 'area', visible: authenticated },
    {
        key: 'profile', href: '/profilo', labelKey: 'profile.nav', group: 'area',
        visible: ({ identity }) => canUsePersonalPage(identity),
    },
    // Teachers, researchers and admins: classes, plans and resources.
    {
        key: 'teacher-panel', href: '/docente', labelKey: 'nav.teacherPanel', group: 'area',
        visible: ({ identity }) => canUseTeacherAssistant(identity),
    },
    {
        key: 'admin', href: '/admin', labelKey: 'nav.admin', group: 'area',
        visible: ({ identity }) => canUseResearchConsole(identity),
    },
    {
        key: 'research-home', href: '/ricerca', labelKey: 'nav.researchHome', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'home'),
    },
    {
        key: 'research-experiments', href: '/ricerca/modifiche', labelKey: 'nav.researchExperiments', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'experiments'),
    },
    {
        key: 'research-leaderboard', href: '/ricerca/classifica', labelKey: 'nav.researchLeaderboard', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'leaderboard'),
    },
    {
        key: 'research-chats', href: '/ricerca/chat', labelKey: 'nav.researchChats', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'chats'),
    },
    {
        key: 'research-evaluations', href: '/ricerca/valutazioni', labelKey: 'nav.researchEvaluations', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'evaluations'),
    },
    {
        key: 'research-docs', href: '/ricerca/documentazione', labelKey: 'nav.researchDocs', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'docs'),
    },
    // «Prova chat» (#1232): la chat dell'app aperta dall'istanza di test.
    {
        key: 'research-playground', href: '/ricerca/prova', labelKey: 'nav.researchPlayground', group: 'research',
        visible: ({ research }) => hasResearchSection(research, 'playground'),
    },
];

export function headerNavigation(input: HeaderNavigationInput): HeaderNavigation {
    const { identity } = input;
    const isAuthenticated = Boolean(identity?.authenticated);
    const label = identity?.name || identity?.email || identity?.username;
    const detail = [identity?.email, identity?.username].find((value) => value && value !== label) ?? null;
    return {
        loading: identity === undefined,
        authenticated: isAuthenticated,
        // Istanza solo ricerca: il menu mostra soltanto le sezioni «Ricerca».
        links: identity === undefined ? [] : HEADER_LINKS.filter((link) => link.visible(input) && (!input.research?.only || link.group === 'research')),
        account: label ? {
            label,
            detail,
            title: [identity?.username, identity?.email, identity?.groups.join(', ')].filter(Boolean).join(' - '),
        } : null,
        services: isAuthenticated && canUseResearchConsole(identity) ? (identity?.is_admin ? 'manager' : 'portal') : null,
    };
}

// Query parameters that open a conversation on `/` and take precedence over
// the introduction.
const CHAT_QUERY_KEYS = ['frozen', 'resume', 'start', 'q', 'session_id', 'instrument', 'practice_notebook_id', 'practice_result_id'];

// `href` is current for its page and its sub-pages, on path segment
// boundaries; `/` only for itself without chat parameters. A query in `href`
// (e.g. `/?view=intro`) must also be present in `search`.
export function matchesHref(href: string, pathname: string, search = ''): boolean {
    const target = new URL(href, 'http://localhost');
    const params = new URLSearchParams(search);
    if (target.pathname === '/') {
        if (pathname !== '/' || CHAT_QUERY_KEYS.some((key) => params.has(key))) return false;
    } else if (pathname !== target.pathname && !pathname.startsWith(`${target.pathname}/`)) {
        return false;
    }
    return [...target.searchParams].every(([key, value]) => params.get(key) === value);
}

// The one link that gets aria-current="page": the most specific match.
export function currentHeaderLink(links: readonly HeaderLink[], pathname: string, search = ''): HeaderLinkKey | null {
    const matches = links.filter((link) => matchesHref(link.href, pathname, search));
    matches.sort((a, b) => b.href.length - a.href.length);
    return matches[0]?.key ?? null;
}
