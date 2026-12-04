'use client';

import { Route } from 'lucide-react';
import { EntryLink } from '@/components/ui/EntryList';
import { useI18n } from '@/lib/i18n-context';
import { useUserAccess } from '@/lib/use-user-access';
import { isToolAllowed } from '@/lib/user-access';

export function CompassEntry({ onOpen }: { onOpen?: () => void }) {
    const { t } = useI18n();
    const { access, loading } = useUserAccess();
    if (loading || !isToolAllowed(access, 'bussola')) return null;
    return <EntryLink idPrefix="tool" id="bussola" href="/filo" onOpen={onOpen} testId="compass-entry"
        illustration={<Route className="h-16 w-16 shrink-0 text-link md:h-18 md:w-18" aria-hidden="true" />}
        name={t('app.intro.action.compass.label')} description={t('app.intro.action.compass.desc')} />;
}
