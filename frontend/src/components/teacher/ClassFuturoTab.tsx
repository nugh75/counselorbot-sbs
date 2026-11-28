'use client';

import { useState } from 'react';
import { useI18n } from '@/lib/i18n-context';
import { futuroText } from '@/lib/i18n-futuro';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { Card } from '@/components/ui/Card';
import { FuturoNoticePanel } from '@/components/futuro/FuturoNoticePanel';
import { useTeacherResource } from './useTeacherResource';

interface ClassStudents {
    group_id: number;
    students: Array<{ username: string }>;
}

function parseClassStudents(payload: unknown): ClassStudents {
    const value = payload as ClassStudents;
    if (!value || !Array.isArray(value.students)
        || !value.students.every(student => typeof student?.username === 'string')) {
        throw new Error('invalid students');
    }
    return value;
}

// «Pensare il futuro» nella classe: elenco studenti e, per ciascuno, la lettura
// «Come pensa il futuro» con le note condivise. Sta accanto alla vecchia
// scheda «Consiglio orientativo», che il compito 3/3 rimuoverà.
export function ClassFuturoTab({ groupId }: { groupId: number }) {
    const { lang, t } = useI18n();
    const resource = useTeacherResource(`/api/admin/groups/${groupId}/students`, parseClassStudents);
    const [opened, setOpened] = useState<Set<string>>(new Set());
    const base = (username: string) => `/api/admin/groups/${groupId}/students/${encodeURIComponent(username)}/futuro-notice`;

    return <div className="space-y-6">
        <Card variant="flat" className="space-y-2">
            <h2 className="text-lg font-semibold text-ink">{futuroText(lang, 'notice.title')}</h2>
            <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.classIntro')}</p>
        </Card>
        {resource.loading && !resource.data && <p role="status">{t('common.loading')}</p>}
        {resource.failed && !resource.data && <Callout variant="danger">
            <p>{futuroText(lang, 'notice.loadError')}</p>
            <Button variant="secondary" onClick={() => void resource.reload()}>{t('setup.retry')}</Button>
        </Callout>}
        {resource.data && resource.data.students.length === 0 && <p className="text-sm text-ink-muted">{futuroText(lang, 'notice.classEmpty')}</p>}
        <section className="space-y-2">
            {(resource.data?.students ?? []).map(student => <details key={student.username} className="rounded-card border border-line bg-surface p-4"
                onToggle={event => {
                    if (event.currentTarget.open) setOpened(previous => new Set(previous).add(student.username));
                }}>
                <summary className="min-h-control cursor-pointer break-words py-2 font-semibold text-link">{student.username}</summary>
                {opened.has(student.username) && <div className="pt-2">
                    <FuturoNoticePanel key={`${student.username}:${lang}`} base={base(student.username)} />
                </div>}
            </details>)}
        </section>
    </div>;
}
