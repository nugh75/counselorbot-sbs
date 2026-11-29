// Email invitations to a class (#836): the teacher sends the class link from
// their own mail client; Counselorbot sends no email.
export interface GroupInvitation {
    id: number;
    email: string;
    kind?: 'student' | 'teacher';
    role?: ShareRole | null;
    invited_by: string;
    created_at: string | null;
    sent_at: string | null;
    accepted_at?: string | null;
    accepted_username?: string | null;
}

export type ShareRole = 'co_teacher' | 'tutor';

export interface CoTeacherShare {
    id: number;
    shared_with_username: string;
    granted_by_username: string | null;
    role: ShareRole | null;
    created_at: string | null;
}

export interface CoTeacher {
    username: string;
    email: string | null;
    display_name: string | null;
    role: ShareRole | null;
    granted_by_username: string | null;
    created_at: string | null;
}

// One form, one or more recipients: commas and line breaks both separate them.
export function parseEmails(value: string): string[] {
    const seen = new Set<string>();
    for (const part of value.split(/[\s,;]+/)) {
        const email = part.trim().toLowerCase();
        if (email) seen.add(email);
    }
    return [...seen];
}

export function invitationMailto(
    to: string | readonly string[],
    subject: string,
    body: string,
): string {
    const recipients = (Array.isArray(to) ? to : [to])
        .map(email => encodeURIComponent(email))
        .join(',');
    return `mailto:${recipients}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

export function fillTemplate(template: string, vars: Record<string, string>): string {
    return template.replace(/\{(\w+)\}/g, (match, key: string) => vars[key] ?? match);
}
