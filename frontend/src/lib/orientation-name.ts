export interface ResumeCardItem {
    id: string;
    kind: string;
    title: string;
    status: string;
    due: string | null;
    href: string;
    detail?: string;
}

// The dynamic name is a one-way switch: once any tool has been used, the
// student sees «Riprendi il filo» for good. Staff and the guide see both names.
export function orientationTitleKey(started: boolean, both = false): string {
    if (both) return 'orientation.title.both';
    return started ? 'orientation.title.resume' : 'orientation.title.first';
}

export function orientationLabelKey(started: boolean, both = false): string {
    if (both) return 'nav.orientation.both';
    return started ? 'nav.orientation.resume' : 'nav.orientation.first';
}

// Browser-only interrupted chat joins the server cards without duplicating one.
export function resumeCardRows(
    items: ResumeCardItem[],
    local: { instrument: string } | null,
    localLabel: string | null,
): ResumeCardItem[] {
    if (!local || items.some((item) => item.id === 'local')) return items;
    return [...items, {
        id: 'local',
        kind: 'chat',
        title: localLabel || local.instrument,
        status: 'in_progress',
        due: null,
        href: '/?resume=1',
    }];
}

export function resumeDueLabel(due: string | null, lang: string): string | null {
    if (!due) return null;
    const value = due.length === 10 ? `${due}T12:00:00` : due;
    return new Date(value).toLocaleDateString(lang, { day: 'numeric', month: 'short', year: 'numeric' });
}

// «Da riprendere» rows use the Personal area illustrations; a paused chat shows
// its own tool (the server puts the questionnaire code in the title).
const RESUME_ILLUSTRATIONS: Record<string, string> = {
    idea: 'IDEA',
    tavolo: 'area-table',
    assignment: 'area-assignments',
    class_path: 'area-plan',
    administration: 'area-responses',
    meeting: 'area-meetings',
    timeline: 'area-timeline',
    goal_review: 'area-goal',
    forum: 'area-chat',
};

export function resumeIllustration(item: { kind: string; title: string }): string {
    return item.kind === 'chat' ? item.title : RESUME_ILLUSTRATIONS[item.kind] ?? 'area-plan';
}

// Only these dates are deadlines (highlighted); for the others the date is the
// last change or the appointment.
export function isResumeDeadline(item: { kind: string; due: string | null }): boolean {
    return Boolean(item.due) && ['assignment', 'class_path', 'administration', 'goal_review'].includes(item.kind);
}

// Same preference as the chat's starting tool (backend `_starting_tool`): QSA,
// else the first enabled questionnaire of the first group.
const STARTING_ORDER = ['QSA', 'QSAr', 'ZTPI', 'QPCS', 'QPCC', 'QAP', 'RIASEC'];
export const MAX_START_TOOLS = 4;

// «Da dove partire»: the starting tool first, then the rest of the enabled
// catalog in order; tools already tried drop out. No model call.
export function startTools(activeIds: string[], tried: Iterable<string>): string[] {
    const done = new Set(tried);
    const first = STARTING_ORDER.find(id => activeIds.includes(id));
    const ordered = first ? [first, ...activeIds.filter(id => id !== first)] : activeIds;
    return ordered.filter(id => !done.has(id)).slice(0, MAX_START_TOOLS);
}
