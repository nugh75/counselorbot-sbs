'use client';

import { useMemo } from 'react';
import { EntryLink, EntrySection } from '@/components/ui/EntryList';
import { Callout } from '@/components/ui/Callout';
import ToolIllustration from '@/components/ui/ToolIllustration';
import { useI18n } from '@/lib/i18n-context';
import { classToolsText } from '@/lib/i18n-class-tools';
import { CLASS_PERSONAL_TOOL_KEYS, classToolHref } from '@/lib/class-tools';
import { getDynamicToolCategories, resolveActiveStudentTools } from '@/lib/tool-catalog';
import { useInstrumentCatalog } from '@/lib/use-instrument-catalog';
import { personalAreaDescription, personalAreaName } from '@/lib/i18n-personal-area';
import { personalAreaIllustrations, type PersonalAreaSlug } from '@/lib/personal-area';
import type { AreaIllustrationId } from '@/lib/tool-illustrations';

const PERSONAL_SLUGS: Partial<Record<string, PersonalAreaSlug>> = {
    tavolo: 'tavolo',
    goals: 'obiettivi',
    actions: 'azioni',
    timeline: 'timeline',
    portfolio: 'portfolio',
    pqbl: 'pqbl',
    flashcards: 'flashcard',
    cards: 'carte',
    comparison: 'confronto',
};

const PERSONAL_ILLUSTRATIONS: Partial<Record<string, AreaIllustrationId>> = {
    bussola: 'area-compass',
    assistant: 'area-chat',
};

interface Props {
    // Keys enabled for the class: instruments, personal and support tools.
    toolKeys: readonly string[];
    idPrefix: string;
    // Students open instruments in the active class view; a teacher preview
    // starts their own session.
    student?: boolean;
    // The preview explains that this is what students see; students get none.
    subtitle?: string;
    emptyText?: string;
}

export function ClassToolsSection({ toolKeys, idPrefix, student = true, subtitle, emptyText }: Props) {
    const { lang, t, tf } = useI18n();
    const { rows } = useInstrumentCatalog();
    const allowed = useMemo(() => new Set(toolKeys), [toolKeys]);
    const instruments = useMemo(
        () => resolveActiveStudentTools(rows, lang).filter(tool => allowed.has(tool.id)),
        [rows, lang, allowed],
    );
    const categories = useMemo(
        () => getDynamicToolCategories(resolveActiveStudentTools(rows, lang), rows),
        [rows, lang],
    );
    const toolCategory = (id: string) => categories.find(group => group.questionnaireIds.includes(id))?.id;
    const personal = CLASS_PERSONAL_TOOL_KEYS.filter(key => allowed.has(key));

    const personalLabel = (key: string) => {
        if (key === 'bussola') return { name: t('orientation.title'), description: t('orientation.subtitle') };
        if (key === 'assistant') return { name: t('assistant.title'), description: t('assistant.subtitle') };
        const slug = PERSONAL_SLUGS[key];
        return slug
            ? { name: personalAreaName(lang, slug), description: personalAreaDescription(lang, slug) }
            : null;
    };

    const hasTools = instruments.length > 0 || personal.length > 0;
    if (!hasTools) {
        return emptyText ? <Callout variant="info">{emptyText}</Callout> : null;
    }

    return (
        <EntrySection id={`${idPrefix}-heading`} title={classToolsText(lang, 'title')} subtitle={subtitle}
            testId={idPrefix}>
            {instruments.map(tool => (
                <EntryLink key={tool.id} idPrefix={idPrefix} id={tool.id} href={classToolHref(tool.id, student)}
                    illustration={<ToolIllustration id={tool.id} category={toolCategory(tool.id)} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                    name={tf(`q.${tool.id}.name`, tool.name)}
                    description={tf(`q.${tool.id}.description`, tool.description)} />
            ))}
            {personal.map(key => {
                const label = personalLabel(key);
                if (!label) return null;
                const slug = PERSONAL_SLUGS[key];
                return (
                    <EntryLink key={key} idPrefix={idPrefix} id={key} href={classToolHref(key, student)}
                        illustration={<ToolIllustration id={(slug && personalAreaIllustrations[slug]) || PERSONAL_ILLUSTRATIONS[key] || 'area-goal'} className="h-16 w-16 shrink-0 object-contain md:h-18 md:w-18" />}
                        name={label.name} description={label.description} />
                );
            })}
        </EntrySection>
    );
}
