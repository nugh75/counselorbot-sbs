'use client';

import { useState } from 'react';
import { Check, Copy, Users } from 'lucide-react';
import { isLocalAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Field';
import type { ClassShareLinkState } from '@/lib/use-class-share-link';
import type { StudentGroup } from './class-group-types';
import { ClassAddStudent, ClassPendingInvitationsInline, useClassInvitations } from './ClassEmailInvitations';
import { ClassPairingSection } from './ClassPairingSection';
import { ClassTeacherColumn } from './ClassTeacherInvitations';

type TextKey = keyof typeof classSettingsTexts;

export function ClassPeopleSection({
    group, shareLink, canManage, isTutor,
}: {
    group: StudentGroup;
    shareLink: ClassShareLinkState;
    canManage: boolean;
    isTutor: boolean;
}) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const local = isLocalAuth();
    const invitations = useClassInvitations(group.id, group.name, shareLink.webLink, group.owner_username);
    const [copiedKey, setCopiedKey] = useState<string | null>(null);

    const copy = async (key: string, text: string) => {
        if (typeof navigator !== 'undefined' && navigator.clipboard) {
            try {
                await navigator.clipboard.writeText(text);
                setCopiedKey(key);
                setTimeout(() => setCopiedKey(null), 1500);
            } catch {
                // Ignore clipboard failure
            }
        }
    };

    return (
        <section aria-labelledby="class-people-heading" className="space-y-4">
            <h2 id="class-people-heading" className="border-b-2 border-line-section pb-2 text-xl font-semibold text-ink">
                {l('peopleTitle')}
            </h2>
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <Card variant="flat" as="section" aria-labelledby="class-people-students">
                    <div className="space-y-4">
                        <h3 id="class-people-students" className="flex flex-wrap items-center gap-2 text-lg font-semibold text-ink">
                            <Users className="h-5 w-5 text-link" aria-hidden />
                            {l('studentInviteTitle')}
                        </h3>

                        {local ? (isTutor
                            ? <p className="text-xs text-ink-muted">{l('tutorReadOnly')}</p>
                            : <ClassPairingSection groupId={group.id} />
                        ) : <>
                            <div>
                                <span className="text-sm font-semibold text-ink-body">{l('classCode')}</span>
                                <div className="mt-1 flex flex-wrap items-center justify-between gap-4">
                                    <span className="font-mono text-2xl font-semibold tracking-widest text-ink">{group.code}</span>
                                    <Button
                                        type="button"
                                        variant="secondary"
                                        onClick={() => void copy('code', group.code)}
                                    >
                                        {copiedKey === 'code' ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                                        {copiedKey === 'code' ? l('copied') : l('copyCode')}
                                    </Button>
                                </div>
                            </div>

                            <div className="space-y-2">
                                <label htmlFor="overview-weblink" className="block text-sm font-semibold text-ink-body">
                                    {l('webLink')}
                                </label>
                                {shareLink.webLink ? (
                                    <div className="flex flex-col gap-2 sm:flex-row">
                                        <Input
                                            id="overview-weblink"
                                            readOnly
                                            value={shareLink.webLink}
                                            className="flex-1 bg-surface-sunken font-mono text-xs"
                                        />
                                        <Button
                                            type="button"
                                            variant="secondary"
                                            onClick={() => void copy('web', shareLink.webLink)}
                                            aria-label={l('copyWebLink')}
                                            className="shrink-0"
                                        >
                                            {copiedKey === 'web' ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                                            {copiedKey === 'web' ? l('copied') : l('copy')}
                                        </Button>
                                    </div>
                                ) : shareLink.missingTunnel ? (
                                    <p className="text-xs text-warning">{l('tunnelInactive')}</p>
                                ) : null}
                            </div>

                            {!isTutor && <>
                                <ClassAddStudent groupId={group.id} state={invitations} />
                                <ClassPendingInvitationsInline webLink={shareLink.webLink} state={invitations} />
                            </>}
                        </>}
                    </div>
                </Card>

                <Card variant="flat" as="section" aria-labelledby="class-people-teachers">
                    <ClassTeacherColumn
                        groupId={group.id}
                        groupName={group.name}
                        ownerUsername={group.owner_username}
                        webLink={shareLink.webLink}
                        canManage={canManage}
                        canInvite={canManage && !local}
                        isTutor={isTutor}
                        headingId="class-people-teachers"
                    />
                </Card>
            </div>
        </section>
    );
}
