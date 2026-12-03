'use client';

import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { useClassShareLink } from '@/lib/use-class-share-link';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { ClassShareLinkBlock } from './ClassShareLinkBlock';

// #1084: confirmation after «Crea», with the class code, its invitation link
// and the actions that bring the teacher to the student or teacher invites.
export function ClassCreatedBanner({ groupId, code, onInvite, onInviteTeachers, canInviteTeachers = true }: {
    groupId: number;
    code: string;
    onInvite: () => void;
    onInviteTeachers: () => void;
    canInviteTeachers?: boolean;
}) {
    const { lang } = useI18n();
    const l = (key: keyof typeof classSettingsTexts) => classSettingsText(lang, key);
    const shareLink = useClassShareLink(groupId, code);
    return (
        <Callout variant="success" title={l('classCreatedTitle')}>
            <div className="space-y-3">
                <p>{l('classCreatedHint')}</p>
                <p className="text-sm text-ink-body">
                    <span className="font-semibold">{l('classCode')}:</span>{' '}
                    <span className="font-mono text-lg font-semibold tracking-widest text-ink">{code}</span>
                </p>
                <ClassShareLinkBlock shareLink={shareLink} inputId="created-weblink" />
                <div className="flex flex-wrap gap-2">
                    <Button type="button" onClick={onInvite}>{l('inviteStudents')}</Button>
                    {canInviteTeachers && (
                        <Button type="button" variant="secondary" onClick={onInviteTeachers}>{l('inviteTeachers')}</Button>
                    )}
                </div>
            </div>
        </Callout>
    );
}
