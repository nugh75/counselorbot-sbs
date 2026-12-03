'use client';

import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { useClassShareLink } from '@/lib/use-class-share-link';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { ClassShareLinkBlock } from './ClassShareLinkBlock';

// #1084: confirmation after «Crea», with the class code, its invitation link
// and the action that brings the teacher straight to the student invites.
export function ClassCreatedBanner({ groupId, code, onInvite }: {
    groupId: number;
    code: string;
    onInvite: () => void;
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
                <Button type="button" onClick={onInvite}>{l('inviteStudents')}</Button>
            </div>
        </Callout>
    );
}
