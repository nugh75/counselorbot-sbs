'use client';

import { useCallback, useEffect, useState } from 'react';
import { MessageSquare } from 'lucide-react';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { forumText } from '@/lib/i18n-forum';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import { StatusBadge } from '@/components/ui/StatusBadge';
import {
    parseForumUnread, parseStudentForumClasses, parseTeacherForumClasses,
    type ClassForumEntry, type ClassForumVariant,
} from '@/lib/class-forum-directory';

// #1089: one list point that opens every class forum the person belongs to.
// The unread badge reuses /user/forum/unread; if it fails the list still works.
export function ClassForumDirectory({ variant }: { variant: ClassForumVariant }) {
    const { lang } = useI18n();
    const [classes, setClasses] = useState<ClassForumEntry[]>([]);
    const [unread, setUnread] = useState<Record<string, number>>({});
    const [loading, setLoading] = useState(true);
    const [failed, setFailed] = useState(false);

    const load = useCallback(async () => {
        setLoading(true);
        setFailed(false);
        try {
            const [classesRes, unreadRes] = await Promise.all([
                apiFetch(variant === 'student' ? '/api/user/groups' : '/api/admin/groups'),
                apiFetch('/api/user/forum/unread').catch(() => null),
            ]);
            if (!classesRes.ok) throw new Error('classes failed');
            const payload: unknown = await classesRes.json();
            setClasses(variant === 'student' ? parseStudentForumClasses(payload) : parseTeacherForumClasses(payload));
            setUnread(unreadRes && unreadRes.ok ? parseForumUnread(await unreadRes.json()) : {});
        } catch {
            setFailed(true);
        } finally {
            setLoading(false);
        }
    }, [variant]);

    useEffect(() => {
        void Promise.resolve().then(load);
    }, [load]);

    if (loading) return <p role="status" className="text-sm text-ink-muted">{forumText(lang, 'loading')}</p>;
    if (failed) {
        return <Callout variant="danger">
            <p>{forumText(lang, 'directoryLoadError')}</p>
            <Button variant="secondary" className="mt-2" onClick={() => void load()}>{forumText(lang, 'retry')}</Button>
        </Callout>;
    }
    if (classes.length === 0) return <p className="text-sm text-ink-muted">{forumText(lang, 'directoryEmpty')}</p>;

    return <EntrySection id="class-forum-directory" title={forumText(lang, 'classes')}>
        {classes.map(entry => {
            const count = unread[String(entry.id)] ?? 0;
            return <EntryLink key={entry.id} idPrefix="class-forum" id={String(entry.id)} href={entry.href}
                illustration={<MessageSquare className="h-8 w-8 shrink-0 text-link" aria-hidden />}
                name={entry.name}
                description={forumText(lang, 'forum')}
                badge={count > 0 ? <StatusBadge tone="warning">{count}
                    <span className="sr-only"> {forumText(lang, 'unreadBadge').replace('{count}', String(count))}</span>
                </StatusBadge> : undefined} />;
        })}
    </EntrySection>;
}
