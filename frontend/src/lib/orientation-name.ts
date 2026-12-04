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
