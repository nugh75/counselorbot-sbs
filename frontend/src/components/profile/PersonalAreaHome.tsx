'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { PersonalAIConnections } from '@/components/profile/PersonalAIConnections';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { personalAreaDescription, personalAreaName, personalAreaText } from '@/lib/i18n-personal-area';
import { forumText } from '@/lib/i18n-forum';
import { personalAreaGroups, personalAreaIllustrations, personalResumeItems, type ResumeAssignment } from '@/lib/personal-area';
import type { PersonalGoal } from '@/lib/goals';
import { enabledResumeItems, personalSlugEnabled } from '@/lib/personal-tool-access';
import { useUserAccess } from '@/lib/use-user-access';
import { isClassContentHidden, type UserAccess as FullUserAccess } from '@/lib/user-access';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import ToolIllustration from '@/components/ui/ToolIllustration';
import { ClassPathHeroList } from '@/components/profile/ClassPathHeroList';
import { parseStudentClassPaths, selectCurrentClassPath, type StudentClassPath } from '@/lib/class-paths';
import { classPathText } from '@/lib/i18n-class-paths';
import { LOCAL_RESUME_HREF, PQBL_RESUME_HREF, resumeHref, useResumeEntries } from '@/lib/use-resume-entries';
import { resumeLabel } from '@/lib/resume-label';
import { ResumeEntry } from '@/components/layout/ResumeEntry';
import { ResumeLoadError } from '@/components/layout/ResumeLoadError';
import { InstrumentCatalog } from '@/components/home/InstrumentCatalog';
import { ClassToolsSection } from '@/components/profile/ClassToolsSection';
import { lastCompiledByTool, takePausedChat, type PausedChat } from '@/lib/catalog-status';

function PersonalResume({ access }: { access: FullUserAccess | null }) {
    const { lang, tf, t } = useI18n();
    const resume = useResumeEntries();
    const [goals, setGoals] = useState<PersonalGoal[]>([]);
    const [assignments, setAssignments] = useState<ResumeAssignment[]>([]);
    const [loading, setLoading] = useState(true);
    const [failed, setFailed] = useState(false);
    const [attempt, setAttempt] = useState(0);
    const l = (key: Parameters<typeof personalAreaText>[1]) => personalAreaText(lang, key);

    useEffect(() => {
        const controller = new AbortController();
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]);
        const read = async <T,>(path: string): Promise<T[]> => {
            const response = await apiFetch(`/api/user/${path}`, { signal });
            if (!response.ok) throw new Error(String(response.status));
            const data: unknown = await response.json();
            if (!Array.isArray(data)) throw new Error('Invalid overview response');
            return data as T[];
        };
        void Promise.allSettled([read<PersonalGoal>('goals'), read<ResumeAssignment>('assignments')]).then(([goalResult, assignmentResult]) => {
            if (controller.signal.aborted) return;
            if (goalResult.status === 'fulfilled') setGoals(goalResult.value);
            if (assignmentResult.status === 'fulfilled') setAssignments(assignmentResult.value);
            setFailed(goalResult.status === 'rejected' || assignmentResult.status === 'rejected');
            setLoading(false);
        });
        return () => controller.abort();
    }, [attempt]);

    const items = enabledResumeItems(personalResumeItems(goals, isClassContentHidden(access) ? [] : assignments), access);
    const frozen = resume.frozen.filter(row => !row.practice_notebook_id);
    const local = resume.localResume && !resume.frozen.some(row => row.session_id === resume.localResume?.sessionId)
        ? resume.localResume : null;
    const hasRows = items.length > 0 || frozen.length > 0 || local || resume.pqbl;
    if (!loading && !failed && !hasRows && !resume.error && !resume.loading) return null;
    const pausedOn = (date?: string | null) => date
        ? t('selector.badge.pausedOn', { date: new Date(date).toLocaleDateString(lang) }) : t('selector.badge.paused');
    const itemIllustration = { goal: personalAreaIllustrations.obiettivi, action: personalAreaIllustrations.azioni, assignment: personalAreaIllustrations.assegnazioni };
    return <EntrySection id="personal-resume-title" title={l('resume')}>
        <ResumeLoadError entries={resume} />
        {loading && <p role="status" className="min-h-control py-4 text-sm text-ink-muted md:col-span-2">{l('loading')}</p>}
        {failed && <div role="alert" className="flex flex-wrap items-center gap-x-4 text-sm text-ink-body md:col-span-2">
            <p>{l('error')}{items.length > 0 && <> {l('stale')}</>}</p>
            <Button variant="ghost" disabled={loading} onClick={() => { setLoading(true); setAttempt(n => n + 1); }}>{l('retry')}</Button>
        </div>}
        {frozen.map(row => {
            const label = resumeLabel(row.questionnaire_type, row.label, tf);
            return <ResumeEntry key={`session-${row.session_id}`} target={{ kind: 'session', sessionId: row.session_id }} label={label} deletable={!row.path_id}>
                <EntryLink idPrefix="resume" id={row.session_id} href={resumeHref(row)} reload
                    illustration={<ToolIllustration id={row.questionnaire_type} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                    name={label} description={t('selector.suggested.paused')} status={pausedOn(row.updated_at)} />
            </ResumeEntry>;
        })}
        {local && <ResumeEntry target={{ kind: 'session', sessionId: local.sessionId }} label={`${t('header.resume')} · ${resumeLabel(local.instrument, null, tf)}`}>
            <EntryLink idPrefix="resume" id="local" href={LOCAL_RESUME_HREF} reload
                illustration={<ToolIllustration id={local.instrument} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                name={resumeLabel(local.instrument, null, tf)} description={t('header.resume')} />
        </ResumeEntry>}
        {resume.pqbl && <ResumeEntry target={{ kind: 'pqbl' }} label={`${t('header.resume')} · ${t('pqbl.card.title')}`}>
            <EntryLink idPrefix="resume" id="pqbl" href={PQBL_RESUME_HREF} illustration={<ToolIllustration id={personalAreaIllustrations.pqbl} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                name={t('pqbl.card.title')} description={t('header.resume')} />
        </ResumeEntry>}
        {items.map(item => <EntryLink key={item.id} idPrefix="resume" id={item.id} href={item.href} illustration={<ToolIllustration id={itemIllustration[item.kind]} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
            name={item.title} description={item.feedback ? `${l(item.kind)} · ${l('feedback')}` : l(item.kind)}
            status={item.date ? new Date(`${item.date}T12:00:00`).toLocaleDateString(lang, { day: 'numeric', month: 'short', year: 'numeric' }) : undefined} />)}
    </EntrySection>;
}

export function PersonalAreaHome() {
    const { lang, t } = useI18n();
    const [pausedChat, setPausedChat] = useState<PausedChat | null>(null);
    const [lastCompiledAt, setLastCompiledAt] = useState<Record<string, string>>({});
    const [unreadTotal, setUnreadTotal] = useState(0);
    const [paths, setPaths] = useState<StudentClassPath[]>([]);
    const [pathsError, setPathsError] = useState(false);
    const pathsVersion = useRef(0);
    const { access } = useUserAccess();
    const groups = personalAreaGroups
        .map(group => ({ id: group.id, slugs: group.slugs.filter(slug => personalSlugEnabled(access, slug)) }))
        .filter(group => group.slugs.length > 0);

    useEffect(() => {
        let active = true;
        queueMicrotask(() => {
            if (active) setPausedChat(takePausedChat());
        });
        return () => { active = false; };
    }, []);

    // The student area mounts after identity resolution, so the browser may
    // have tried to scroll before a bookmarked section was in the document.
    useEffect(() => {
        const anchor = window.location.hash.slice(1);
        document.getElementById(anchor)?.scrollIntoView();
    }, []);

    const loadPaths = useCallback(async () => {
        const version = ++pathsVersion.current;
        try {
            const res = await apiFetch('/api/user/paths');
            if (!res.ok) throw new Error('Failed to load student paths');
            const data = await res.json();
            if (version === pathsVersion.current) { setPaths(parseStudentClassPaths(data)); setPathsError(false); }
        } catch {
            // A failed load says so instead of hiding the plan; loaded cards stay.
            if (version === pathsVersion.current) setPathsError(true);
        }
    }, []);

    useEffect(() => {
        void Promise.resolve().then(loadPaths);
        const visible = () => { if (document.visibilityState === 'visible') void loadPaths(); };
        window.addEventListener('focus', visible);
        window.addEventListener('pageshow', visible);
        document.addEventListener('visibilitychange', visible);
        return () => {
            pathsVersion.current += 1;
            window.removeEventListener('focus', visible);
            window.removeEventListener('pageshow', visible);
            document.removeEventListener('visibilitychange', visible);
        };
    }, [loadPaths]);

    const currentPath = useMemo(() => selectCurrentClassPath(paths), [paths]);

    useEffect(() => {
        let active = true;
        void apiFetch('/api/user/questionnaire-results').then(async res => {
            if (!res.ok) return;
            const rows: unknown = await res.json();
            if (active && Array.isArray(rows)) setLastCompiledAt(lastCompiledByTool(rows));
        }).catch(() => {});
        return () => { active = false; };
    }, []);

    useEffect(() => {
        let active = true;
        void apiFetch('/api/user/forum/unread').then(async res => {
            if (!res.ok) return;
            const data: unknown = await res.json();
            if (active && data && typeof data === 'object' && typeof (data as { total?: unknown }).total === 'number') {
                setUnreadTotal((data as { total: number }).total);
            }
        }).catch(() => {});
        return () => { active = false; };
    }, []);

    return (
        <div className="space-y-12" data-personal-area-home>
            {!isClassContentHidden(access) && pathsError && !currentPath && (
                <Callout variant="danger">
                    <p>{classPathText(lang, 'loadError')}</p>
                    <Button variant="secondary" onClick={() => void loadPaths()}>{classPathText(lang, 'reload')}</Button>
                </Callout>
            )}
            {!isClassContentHidden(access) && currentPath && (
                <section aria-labelledby="profile-class-path-title">
                    <h2 id="profile-class-path-title" className="sr-only">
                        {personalAreaName(lang, 'piani-operativi')}
                    </h2>
                    <ClassPathHeroList paths={paths} onReload={loadPaths} nextOnly />
                </section>
            )}

            {access?.restricted && !isClassContentHidden(access) && (
                <ClassToolsSection toolKeys={access.tool_keys} idPrefix="class-tools" />
            )}

            <section aria-labelledby="profile-instruments-title" className="space-y-4">
                <h2 id="profile-instruments-title" className="border-b-2 border-line-section pb-2 text-xl font-semibold text-ink">{t('base.instruments.title')}</h2>
                <InstrumentCatalog
                    id="profile-instrument-catalog"
                    lastCompiledAt={lastCompiledAt}
                    pausedChat={pausedChat}
                    onDismissPausedChat={() => setPausedChat(null)}
                />
            </section>

            <PersonalResume access={access} />

            <div
                id="personal-catalog-section"
                className="space-y-12"
            >
                {groups.map(group => <EntrySection key={group.id} id={`personal-group-${group.id}`} title={personalAreaText(lang, group.id)}>
                    {group.slugs.map(slug => <EntryLink key={slug} idPrefix="personal" id={slug} href={`/profilo/${slug}`} illustration={<ToolIllustration id={personalAreaIllustrations[slug]} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                        name={personalAreaName(lang, slug)} description={personalAreaDescription(lang, slug)}
                        badge={(slug === 'classi' || slug === 'forum') && !isClassContentHidden(access) && unreadTotal > 0 ? (
                            <span
                                className="inline-flex min-h-[20px] min-w-[20px] items-center justify-center rounded-full bg-move px-2 text-xs font-semibold text-ink-on-brand"
                                aria-label={forumText(lang, 'unreadBadge').replace('{count}', String(unreadTotal))}
                            >
                                {unreadTotal}
                                <span className="sr-only"> {forumText(lang, 'unreadBadge').replace('{count}', String(unreadTotal))}</span>
                            </span>
                        ) : undefined} />)}
                </EntrySection>)}
                <PersonalAIConnections area="profilo" />
            </div>
        </div>
    );
}
