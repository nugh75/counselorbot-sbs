'use client';

import { useEffect, useState } from 'react';
import { TargetedGoals } from '@/components/goals/TargetedGoals';
import { useRouter } from 'next/navigation';
import {
    ClipboardList,
    FileText,
    MessageSquare,
    Power,
    Route,
    Trash2,
    Users,
    Wrench,
} from 'lucide-react';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { classSettingsText, type classSettingsTexts } from '@/lib/i18n-class-settings';
import { classToolsText } from '@/lib/i18n-class-tools';
import { enabledClassToolKeys } from '@/lib/class-tools';
import { ClassToolsSection } from '@/components/profile/ClassToolsSection';
import { fetchTeacherInstitutions, type Institution } from '@/lib/referrals-api';
import { ADMIN_CLASSES_HREF } from '@/lib/admin-navigation';
import { useDraftGuard } from '@/lib/use-draft-guard';
import { useClassShareLink } from '@/lib/use-class-share-link';
import { ClassPeopleSection } from './ClassPeopleSection';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import { classOverviewRole, type StudentGroup } from './class-group-types';
import type { ClassSettings } from '@/lib/class-settings';
import { Callout } from '@/components/ui/Callout';
import { Dialog, DialogBody, DialogFooter } from '@/components/ui/Dialog';
import { Field, Input, Select, Textarea } from '@/components/ui/Field';
import { StatusBadge } from '@/components/ui/StatusBadge';

const OTHER_INSTITUTION = '__other__';

type TextKey = keyof typeof classSettingsTexts;

function institutionChoice(group: StudentGroup): string {
    if (group.institution_id) return String(group.institution_id);
    return group.school ? OTHER_INSTITUTION : '';
}

export interface ClassOverviewTabProps {
    group: StudentGroup;
    settings: ClassSettings;
    onReload: () => void | Promise<void>;
    onSelectTab: (tab: 'students' | 'toolsTab' | 'paths' | 'forum') => void;
    admin: boolean;
    adminRoute: boolean;
}

export function ClassOverviewTab({
    group,
    settings,
    onReload,
    onSelectTab,
    admin,
    adminRoute,
}: ClassOverviewTabProps) {
    const router = useRouter();
    const { lang } = useI18n();
    const l = (key: TextKey) => classSettingsText(lang, key);
    const shareLink = useClassShareLink(group.id, group.code);
    const { isTutor, canManage } = classOverviewRole(group.my_role, admin);

    // Class details (Anagrafica) state
    const [institutions, setInstitutions] = useState<Institution[]>([]);
    const [name, setName] = useState(group.name);
    const [school, setSchool] = useState(group.school ?? '');
    const [schoolLevel, setSchoolLevel] = useState(group.school_level ?? '');
    const [institutionId, setInstitutionId] = useState(institutionChoice(group));
    const [description, setDescription] = useState(group.description ?? '');
    const [methodologies, setMethodologies] = useState(group.methodologies ?? '');
    const [visible, setVisible] = useState(group.context_visible_to_students);
    const [saveBusy, setSaveBusy] = useState(false);
    const [saveStatus, setSaveStatus] = useState<'saved' | 'error' | null>(null);
    const [saveError, setSaveError] = useState('');

    // Status & Deletion state
    const [statusBusy, setStatusBusy] = useState(false);
    const [statusError, setStatusError] = useState('');
    const [showDeleteDialog, setShowDeleteDialog] = useState(false);
    const [deleteError, setDeleteError] = useState('');
    const [activePlans, setActivePlans] = useState<number | null>(null);

    useEffect(() => {
        let active = true;
        fetchTeacherInstitutions()
            .then(list => {
                if (active) setInstitutions(list);
            })
            .catch(() => {
                if (active) setInstitutions([]);
            });
        return () => {
            active = false;
        };
    }, []);

    // Active plans (drafts and published) for the class summary line.
    useEffect(() => {
        let active = true;
        apiFetch(`/api/teacher/groups/${group.id}/paths`)
            .then(async res => (res.ok ? res.json() : null))
            .then((rows: unknown) => {
                if (!active || !Array.isArray(rows)) return;
                setActivePlans(rows.filter(row => (row as { status?: string }).status !== 'archived').length);
            })
            .catch(() => undefined);
        return () => { active = false; };
    }, [group.id]);

    // Track dirty state of class details
    const isDirty =
        name.trim() !== (group.name ?? '').trim() ||
        school.trim() !== (group.school ?? '').trim() ||
        (schoolLevel || null) !== (group.school_level || null) ||
        (institutionId && institutionId !== OTHER_INSTITUTION ? Number(institutionId) : null) !== (group.institution_id || null) ||
        description.trim() !== (group.description ?? '').trim() ||
        methodologies.trim() !== (group.methodologies ?? '').trim() ||
        visible !== group.context_visible_to_students;

    useDraftGuard(isDirty, l('discard'), { blocked: saveBusy });

    // Sync form when group changes externally and user has not typed unsaved edits
    const [syncedGroup, setSyncedGroup] = useState(group);
    if (syncedGroup !== group) {
        setSyncedGroup(group);
        if (!isDirty) {
            setName(group.name);
            setSchool(group.school ?? '');
            setSchoolLevel(group.school_level ?? '');
            setInstitutionId(institutionChoice(group));
            setDescription(group.description ?? '');
            setMethodologies(group.methodologies ?? '');
            setVisible(group.context_visible_to_students);
        }
    }

    // Discard unsaved anagrafica changes
    const handleDiscard = () => {
        setName(group.name);
        setSchool(group.school ?? '');
        setSchoolLevel(group.school_level ?? '');
        setInstitutionId(institutionChoice(group));
        setDescription(group.description ?? '');
        setMethodologies(group.methodologies ?? '');
        setVisible(group.context_visible_to_students);
        setSaveStatus(null);
        setSaveError('');
    };

    // Save anagrafica
    const handleSave = async () => {
        if (!name.trim()) {
            setSaveError(l('classNameRequired'));
            setSaveStatus('error');
            return;
        }
        setSaveBusy(true);
        setSaveStatus(null);
        setSaveError('');
        const registeredInstitutionId = institutionId && institutionId !== OTHER_INSTITUTION ? Number(institutionId) : null;
        const selectedInstitution = institutions.find(row => row.id === registeredInstitutionId);
        const institutionName = selectedInstitution?.name
            ?? (registeredInstitutionId && group.institution_id === registeredInstitutionId ? group.institution_name : null);
        try {
            const res = await apiFetch(`/api/admin/groups/${group.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: name.trim(),
                    school: registeredInstitutionId ? (institutionName ?? (school.trim() || null)) : (school.trim() || null),
                    school_level: schoolLevel || null,
                    institution_id: registeredInstitutionId,
                    description: description.trim() || null,
                    methodologies: methodologies.trim() || null,
                    context_visible_to_students: visible,
                }),
            });
            if (!res.ok) {
                // Never surface a server detail on the class form: show the localized error only.
                await res.json().catch(() => null);
                throw new Error(l('classSaveError'));
            }
            setSaveStatus('saved');
            await onReload();
        } catch (err: unknown) {
            setSaveStatus('error');
            setSaveError(err instanceof Error ? err.message : l('classSaveError'));
        } finally {
            setSaveBusy(false);
        }
    };

    // Toggle active status
    const handleToggleActive = async () => {
        setStatusBusy(true);
        setStatusError('');
        try {
            const res = await apiFetch(`/api/admin/groups/${group.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_active: !group.is_active }),
            });
            if (!res.ok) {
                const data = await res.json().catch(() => null) as { detail?: string } | null;
                throw new Error(data?.detail || l('error'));
            }
            await onReload();
        } catch (err: unknown) {
            setStatusError(err instanceof Error ? err.message : l('error'));
        } finally {
            setStatusBusy(false);
        }
    };

    // Delete class
    const handleDeleteClass = async () => {
        setStatusBusy(true);
        setDeleteError('');
        try {
            const res = await apiFetch(`/api/admin/groups/${group.id}`, {
                method: 'DELETE',
            });
            if (!res.ok) {
                const data = await res.json().catch(() => null) as { detail?: string } | null;
                if (res.status === 409) {
                    setDeleteError(data?.detail || l('deleteClassHasPlansError'));
                } else {
                    setDeleteError(data?.detail || l('error'));
                }
                return;
            }
            setShowDeleteDialog(false);
            router.push(adminRoute ? ADMIN_CLASSES_HREF : '/docente/classi');
        } catch (err: unknown) {
            setDeleteError(err instanceof Error ? err.message : l('error'));
        } finally {
            setStatusBusy(false);
        }
    };

    // Tools counts for quick links
    const nonAlwaysOnTools = settings.tools.filter(tool => !tool.always_on);
    const enabledToolsCount = nonAlwaysOnTools.filter(
        tool => tool.admin_enabled && !settings.disabled_tool_keys.includes(tool.key)
    ).length;

    const teacherCount = 1 + (group.shares_count ?? 0);
    const summary = [
        `${group.members_count} ${l('studentsStat')}`,
        `${teacherCount} ${l('teachersStat')}`,
        `${l('toolsStat')} ${enabledToolsCount}/${nonAlwaysOnTools.length}`,
        ...(activePlans === null ? [] : [`${activePlans} ${l('activePlansStat')}`]),
    ].join(' · ');

    return (
        <div className="space-y-6">
            {isTutor && (
                <Callout variant="info" title={l('tutorReadOnly')} />
            )}

            <p className="text-sm text-ink-muted">{summary}</p>

            {/* 1. In breve: scorciatoie verso le altre tab dell'Hub */}
            <EntrySection id="class-overview-quicklinks-heading" title={l('inBriefTitle')}>
                <EntryLink idPrefix="class-overview" id="students" href="#" onOpen={() => onSelectTab('students')}
                    illustration={<Users className="h-8 w-8 shrink-0 text-link" aria-hidden />} name={l('enrolledStudents')}
                    description={`${group.members_count} ${l('members')}`} />
                <EntryLink idPrefix="class-overview" id="tools" href="#" onOpen={() => onSelectTab('toolsTab')}
                    illustration={<Wrench className="h-8 w-8 shrink-0 text-link" aria-hidden />} name={l('enabledTools')}
                    description={`${enabledToolsCount} / ${nonAlwaysOnTools.length}`} />
                <EntryLink idPrefix="class-overview" id="paths" href="#" onOpen={() => onSelectTab('paths')}
                    illustration={<Route className="h-8 w-8 shrink-0 text-link" aria-hidden />} name={l('classPaths')} description={l('classPathsDesc')} />
                <EntryLink idPrefix="class-overview" id="forum" href="#" onOpen={() => onSelectTab('forum')}
                    illustration={<MessageSquare className="h-8 w-8 shrink-0 text-link" aria-hidden />} name={l('classForum')} description={l('classForumDesc')} />
                {!adminRoute && <EntryLink idPrefix="class-overview" id="assignments"
                    href={`/docente/assegnazioni?group=${encodeURIComponent(group.name)}`}
                    illustration={<ClipboardList className="h-8 w-8 shrink-0 text-link" aria-hidden />} name={l('classAssignments')} description={l('classAssignmentsDesc')} />}
            </EntrySection>

            {/* 2. Strumenti: anteprima delle scorciatoie che vede la classe */}
            <ClassToolsSection
                toolKeys={enabledClassToolKeys(settings)}
                idPrefix="class-overview-tools"
                student={false}
                subtitle={classToolsText(lang, 'preview')}
                emptyText={classToolsText(lang, 'empty')}
            />

            {/* 3. Persone: inviti studenti e docenti/tutor */}
            <ClassPeopleSection
                group={group}
                shareLink={shareLink}
                canManage={canManage}
                isTutor={isTutor}
            />

            {/* 3. Impostazioni della classe: anagrafica, obiettivi, stato */}
            <Card variant="flat">
                <section aria-labelledby="class-settings-heading" className="space-y-6">
                    <h2 id="class-settings-heading" className="border-b-2 border-line-section pb-2 text-xl font-semibold text-ink">
                        {l('classSettingsSectionTitle')}
                    </h2>

                    <div className="space-y-4">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                            <h3 className="flex items-center gap-2 text-lg font-semibold text-ink">
                                <FileText className="h-5 w-5 text-link" aria-hidden />
                                {l('anagraficaTitle')}
                            </h3>
                            {!isTutor && isDirty && (
                                <StatusBadge tone="warning">{l('dirty')}</StatusBadge>
                            )}
                        </div>

                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                            <Field label={<>{l('className')} *</>}>
                                <Input
                                    type="text"
                                    value={name}
                                    onChange={e => setName(e.target.value)}
                                    disabled={saveBusy || isTutor}
                                    required
                                />
                            </Field>

                            {institutions.length > 0 && (
                                <Field label={l('instituteField')}>
                                    <Select
                                        value={institutionId}
                                        onChange={e => {
                                            const value = e.target.value;
                                            setInstitutionId(value);
                                            if (value === '') {
                                                setSchool('');
                                            } else if (value !== OTHER_INSTITUTION) {
                                                const selected = institutions.find(row => String(row.id) === value);
                                                if (selected) setSchool(selected.name);
                                            }
                                        }}
                                        disabled={saveBusy || isTutor}
                                    >
                                        <option value="">{l('institutionNone')}</option>
                                        {group.institution_id && !institutions.some(row => row.id === group.institution_id) && (
                                            <option value={String(group.institution_id)}>{group.institution_name ?? l('partnerInstitution')}</option>
                                        )}
                                        {institutions.map(inst => (
                                            <option key={inst.id} value={String(inst.id)}>
                                                {inst.name}
                                            </option>
                                        ))}
                                        <option value={OTHER_INSTITUTION}>{l('institutionOther')}</option>
                                    </Select>
                                </Field>
                            )}

                            {(institutions.length === 0 || institutionId === OTHER_INSTITUTION) && (
                                <Field label={l('schoolFreeText')}>
                                    <Input
                                        type="text"
                                        value={school}
                                        onChange={e => setSchool(e.target.value)}
                                        disabled={saveBusy || isTutor}
                                        placeholder={l('schoolPlaceholder')}
                                    />
                                </Field>
                            )}

                            <Field label={l('schoolLevel')}>
                                <Select
                                    value={schoolLevel}
                                    onChange={e => setSchoolLevel(e.target.value)}
                                    disabled={saveBusy || isTutor}
                                >
                                    <option value="">{l('levelNone')}</option>
                                    <option value="primaria">{l('levelPrimaria')}</option>
                                    <option value="secondaria">{l('levelSecondaria')}</option>
                                    <option value="universita">{l('levelUniversita')}</option>
                                    <option value="adulti">{l('levelAdulti')}</option>
                                </Select>
                            </Field>

                            <Field label={l('description')} className="sm:col-span-2">
                                <Textarea
                                    rows={3}
                                    value={description}
                                    onChange={e => setDescription(e.target.value)}
                                    disabled={saveBusy || isTutor}
                                    placeholder={l('descriptionPlaceholder')}
                                />
                            </Field>

                            <Field label={l('methodologies')} className="sm:col-span-2">
                                <Textarea
                                    rows={3}
                                    value={methodologies}
                                    onChange={e => setMethodologies(e.target.value)}
                                    disabled={saveBusy || isTutor}
                                    placeholder={l('methodologiesPlaceholder')}
                                />
                            </Field>

                            <label className="flex min-h-control items-center gap-4 text-xs text-ink-body sm:col-span-2">
                                <input
                                    type="checkbox"
                                    checked={visible}
                                    onChange={e => setVisible(e.target.checked)}
                                    disabled={saveBusy || isTutor}
                                    className="h-4 w-4 rounded-xs border-line-strong text-link focus:ring-focus"
                                />
                                <span>{l('shareContextToStudents')}</span>
                            </label>
                        </div>

                        {!isTutor && (
                            <div className="flex flex-wrap items-center justify-between gap-4 border-t border-line pt-4">
                                <div className="min-w-0 flex-1 text-sm">
                                    {saveStatus === 'saved' && (
                                        <p role="status" className="font-semibold text-success">
                                            {l('classSaved')}
                                        </p>
                                    )}
                                    {saveStatus === 'error' && (
                                        <p role="alert" className="font-semibold text-danger">
                                            {saveError || l('classSaveError')}
                                        </p>
                                    )}
                                    {isDirty && saveStatus === null && (
                                        <p className="text-xs text-ink-muted">{l('dirty')}</p>
                                    )}
                                </div>
                                <div className="flex gap-2">
                                    {isDirty && (
                                        <Button
                                            type="button"
                                            variant="secondary"
                                            disabled={saveBusy}
                                            onClick={handleDiscard}
                                        >
                                            {l('cancel')}
                                        </Button>
                                    )}
                                    <Button
                                        type="button"
                                        disabled={saveBusy || !isDirty || !name.trim()}
                                        onClick={() => void handleSave()}
                                    >
                                        {saveBusy ? l('saving') : l('save')}
                                    </Button>
                                </div>
                            </div>
                        )}
                    </div>

                    <TargetedGoals target={{ groupId: group.id }} />

                    <div className="space-y-3 border-t border-line pt-4">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                            <h3 className="flex items-center gap-2 text-lg font-semibold text-ink">
                                <Power className="h-5 w-5 text-link" aria-hidden />
                                {l('classStatusSectionTitle')}
                            </h3>
                            <StatusBadge tone={group.is_active ? 'success' : 'neutral'} dot>
                                {group.is_active ? l('classStatusActive') : l('classStatusInactive')}
                            </StatusBadge>
                        </div>
                        <p className="text-xs text-ink-muted">
                            {group.is_active ? l('classStatusActiveHelp') : l('classStatusInactiveHelp')}
                        </p>
                        {statusError && (
                            <p className="text-xs font-semibold text-danger">{statusError}</p>
                        )}
                        {!isTutor && !group.is_active && (
                            <Button
                                type="button"
                                variant="secondary"
                                disabled={statusBusy}
                                onClick={() => void handleToggleActive()}
                            >
                                {l('activate')}
                            </Button>
                        )}
                    </div>

                    {!isTutor && (
                        <details className="border-t border-line pt-4">
                            <summary className="flex min-h-control cursor-pointer items-center gap-2 text-sm font-semibold text-danger-ink">
                                <Trash2 className="h-4 w-4 text-danger" aria-hidden />
                                {l('dangerZone')}
                            </summary>
                            <div className="mt-4 space-y-4">
                                <p className="text-xs text-ink-muted">{l('dangerZoneHint')}</p>

                                {group.is_active && (
                                    <div className="flex flex-wrap items-center justify-between gap-4 border-t border-line pt-4">
                                        <div className="space-y-1">
                                            <p className="text-sm font-semibold text-ink">{l('deactivateClass')}</p>
                                            <p className="max-w-xl text-xs text-ink-muted">{l('deactivateClassDesc')}</p>
                                        </div>
                                        <Button
                                            type="button"
                                            variant="secondary"
                                            disabled={statusBusy}
                                            onClick={() => void handleToggleActive()}
                                        >
                                            {l('deactivate')}
                                        </Button>
                                    </div>
                                )}

                                <Callout variant="danger" icon={null}>
                                    <div className="flex flex-wrap items-center justify-between gap-4">
                                        <div className="space-y-1">
                                            <h3 className="flex items-center gap-2 text-sm font-semibold text-danger-ink">
                                                <Trash2 className="h-4 w-4 text-danger" />
                                                {l('deleteClass')}
                                            </h3>
                                            <p className="max-w-xl text-xs text-danger">
                                                {l('deleteClassWarning')}
                                            </p>
                                            {deleteError && (
                                                <p className="mt-1 text-xs font-semibold text-danger">
                                                    {deleteError}
                                                </p>
                                            )}
                                        </div>
                                        <Button
                                            type="button"
                                            variant="danger"
                                            disabled={statusBusy}
                                            onClick={() => {
                                                setDeleteError('');
                                                setShowDeleteDialog(true);
                                            }}
                                        >
                                            {l('deleteClass')}
                                        </Button>
                                    </div>
                                </Callout>
                            </div>
                        </details>
                    )}

                    {/* Dialog modale di conferma cancellazione */}
                    {showDeleteDialog && (
                        <Dialog title={l('deleteClassConfirmTitle')} closeLabel={l('cancel')} onClose={() => setShowDeleteDialog(false)}>
                            <DialogBody className="space-y-4">
                                <p className="text-sm text-ink-muted">
                                    {l('deleteClassConfirmMessage')}
                                </p>
                                <p className="text-sm text-ink-muted">
                                    {l('deleteClassWarning')}
                                </p>
                                {deleteError && <Callout variant="danger">{deleteError}</Callout>}
                            </DialogBody>
                            <DialogFooter className="justify-end">
                                <Button
                                    type="button"
                                    variant="secondary"
                                    disabled={statusBusy}
                                    onClick={() => setShowDeleteDialog(false)}
                                >
                                    {l('cancel')}
                                </Button>
                                <Button
                                    type="button"
                                    variant="danger"
                                    disabled={statusBusy}
                                    onClick={() => void handleDeleteClass()}
                                >
                                    {statusBusy ? l('saving') : l('deleteClassConfirmAction')}
                                </Button>
                            </DialogFooter>
                        </Dialog>
                    )}
                </section>
            </Card>
        </div>
    );
}
