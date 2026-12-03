'use client';

import { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Field';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import type { ClassShareLinkState } from '@/lib/use-class-share-link';

type TextKey = keyof typeof classSettingsTexts;

// #1085: the same class access link and copy button are reused in Overview
// (People) and in Participants.
export function ClassShareLinkBlock({
    shareLink, inputId = 'class-weblink',
}: {
    shareLink: ClassShareLinkState;
    inputId?: string;
}) {
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const [copied, setCopied] = useState(false);

    const copy = async () => {
        if (!shareLink.webLink || typeof navigator === 'undefined' || !navigator.clipboard) return;
        try {
            await navigator.clipboard.writeText(shareLink.webLink);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
        } catch {
            // Ignore clipboard failure
        }
    };

    return (
        <div className="space-y-2">
            <label htmlFor={inputId} className="block text-sm font-semibold text-ink-body">
                {l('webLink')}
            </label>
            {shareLink.loading && (
                <p role="status" className="text-xs text-ink-muted">{l('shareLinkLoading')}</p>
            )}
            {shareLink.error && (
                <div role="alert" className="flex flex-wrap items-center gap-2 text-xs text-warning">
                    <p>{l('shareLinkError')}</p>
                    <Button type="button" variant="secondary" onClick={shareLink.reload}>
                        {l('shareLinkRetry')}
                    </Button>
                </div>
            )}
            {shareLink.webLink ? (
                <div className="flex flex-col gap-2 sm:flex-row">
                    <Input
                        id={inputId}
                        readOnly
                        value={shareLink.webLink}
                        className="flex-1 bg-surface-sunken font-mono text-xs"
                    />
                    <Button
                        type="button"
                        variant="secondary"
                        onClick={() => void copy()}
                        aria-label={l('copyWebLink')}
                        className="shrink-0"
                    >
                        {copied ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                        {copied ? l('copied') : l('copy')}
                    </Button>
                </div>
            ) : shareLink.missingTunnel ? (
                <p className="text-xs text-warning">{l('tunnelInactive')}</p>
            ) : null}
        </div>
    );
}
