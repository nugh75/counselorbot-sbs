'use client';

import { useEffect, useState } from 'react';
import { PersonalAIConnections } from '@/components/profile/PersonalAIConnections';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import ToolIllustration from '@/components/ui/ToolIllustration';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { forumText } from '@/lib/i18n-forum';
import { TryToolsSection } from './TryToolsSection';
import { TeacherResourcesSection } from './TeacherResourcesSection';
import { teacherAreaName, teacherAreaDescription, teacherAreaText } from '@/lib/i18n-teacher-area';
import { teacherAreaGroups, teacherAreaIllustrations, type TeacherAreaSlug } from '@/lib/teacher-area';

// Panoramica illustrata dell'Area docenti: stessa grammatica di PersonalAreaHome
// (gruppi per scopo, illustrazione + nome + descrizione, due colonne su desktop).
function TeacherAreaEntry({ slug, badge }: { slug: TeacherAreaSlug; badge?: React.ReactNode }) {
    const { lang } = useI18n();
    return <EntryLink idPrefix="teacher" id={slug} href={`/docente/${slug}`} illustration={<ToolIllustration id={teacherAreaIllustrations[slug]} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
        name={teacherAreaName(lang, slug)} description={teacherAreaDescription(lang, slug)} badge={badge} />;
}

export function TeacherAreaHome({ teacher, institutes }: { teacher: boolean; institutes: boolean }) {
    const { lang } = useI18n();
    const l = (key: Parameters<typeof teacherAreaText>[1]) => teacherAreaText(lang, key);
    const [forumUnread, setForumUnread] = useState(0);

    useEffect(() => {
        let active = true;
        void apiFetch('/api/user/forum/unread').then(async res => {
            if (!res.ok) return;
            const data: unknown = await res.json();
            if (active && data && typeof data === 'object' && typeof (data as { total?: unknown }).total === 'number') {
                setForumUnread((data as { total: number }).total);
            }
        }).catch(() => {});
        return () => { active = false; };
    }, []);

    const classroomGroup = teacherAreaGroups.find(g => g.id === 'classroom');
    const researchGroup = teacherAreaGroups.find(g => g.id === 'research');

    const renderGroup = (group: typeof teacherAreaGroups[number]) => {
        const slugs = group.slugs.filter(slug => slug === 'istituti' ? institutes : teacher || slug !== 'orientamento');
        if (slugs.length === 0) return null;
        return (
            <EntrySection key={group.id} id={`teacher-group-${group.id}`} title={l(group.id)} testId={`teacher-${group.id}-section`}>
                {slugs.map(slug => <TeacherAreaEntry key={slug} slug={slug}
                    badge={slug === 'forum' && forumUnread > 0 ? (
                        <span className="inline-flex min-h-[20px] min-w-[20px] items-center justify-center rounded-full bg-move px-2 text-xs font-semibold text-ink-on-brand"
                            aria-label={forumText(lang, 'unreadBadge').replace('{count}', String(forumUnread))}>
                            {forumUnread}
                            <span className="sr-only"> {forumText(lang, 'unreadBadge').replace('{count}', String(forumUnread))}</span>
                        </span>
                    ) : undefined} />)}
            </EntrySection>
        );
    };

    return (
        <div className="space-y-8" data-teacher-area-home>
            {classroomGroup && renderGroup(classroomGroup)}
            <TeacherResourcesSection />
            <TryToolsSection />
            {researchGroup && renderGroup(researchGroup)}

            <EntrySection id="teacher-profile-notebook-heading" title={l('teacherProfileHeading')} subtitle={l('teacherProfileSubtitle')} testId="teacher-profile-notebook-section">
                <TeacherAreaEntry slug="taccuino" />
            </EntrySection>
            <PersonalAIConnections area="docente" />
        </div>
    );
}
