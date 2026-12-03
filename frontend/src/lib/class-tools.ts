import type { ClassSettings } from './class-settings';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { instrumentStartHref } from './home-entry.ts';

// Personal and support tools a class can switch off (#88). Keys match the
// backend catalog; the forum switch and the always-on entries are not
// shortcuts, and the notebook/results/classes/assignments rows stay out.
export const CLASS_PERSONAL_TOOL_KEYS = [
    'tavolo',
    'goals',
    'actions',
    'timeline',
    'portfolio',
    'pqbl',
    'flashcards',
    'cards',
    'comparison',
    'bussola',
    'assistant',
] as const;

export type ClassPersonalToolKey = typeof CLASS_PERSONAL_TOOL_KEYS[number];

const PERSONAL_TOOL_HREFS: Record<ClassPersonalToolKey, string> = {
    tavolo: '/profilo/tavolo',
    goals: '/profilo/obiettivi',
    actions: '/profilo/azioni',
    timeline: '/profilo/timeline',
    portfolio: '/profilo/portfolio',
    pqbl: '/profilo/pqbl',
    flashcards: '/profilo/flashcard',
    cards: '/profilo/carte',
    comparison: '/profilo/confronto',
    bussola: '/bussola',
    assistant: '/assistente',
};

export function isClassPersonalTool(key: string): key is ClassPersonalToolKey {
    return (CLASS_PERSONAL_TOOL_KEYS as readonly string[]).includes(key);
}

// The class page shows every switch that is not always on and not the forum
// toggle, after the administrator layer and the teacher deny-list. `enabled`
// already carries admin locks and platform disables; the deny-list check is
// kept explicit so a stale payload cannot leak a disabled tool.
export function enabledClassToolKeys(settings: Pick<ClassSettings, 'tools' | 'disabled_tool_keys'>): string[] {
    const disabled = new Set(settings.disabled_tool_keys);
    return settings.tools
        .filter(tool => !tool.always_on && tool.category !== 'forum'
            && tool.admin_enabled && tool.enabled !== false && !disabled.has(tool.key))
        .map(tool => tool.key);
}

// Class-path behaviour: instruments start in the active class view; personal
// and support tools keep their page. A teacher preview starts its own tool.
export function classToolHref(key: string, student: boolean): string {
    if (isClassPersonalTool(key)) return PERSONAL_TOOL_HREFS[key];
    return instrumentStartHref(key, student);
}
