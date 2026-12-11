'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Callout } from '@/components/ui/Callout';
import { Field, Select } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { CounselorSelector } from '@/components/questionnaire/CounselorSelector';
import { fetchAccountPreferences, saveAccountPreferences } from '@/lib/account-preferences';
import { instrumentStartHref } from '@/lib/home-entry';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { fetchResearchAccess, hasResearchSection, setPlaygroundActive } from '@/lib/research-access';
import { ACTIVE_QUESTIONNAIRE_IDS } from '@/lib/tool-catalog';

// «Prova chat» (#1232): sull'istanza di test la chat dell'app non è
// raggiungibile dal menu. Qui si scelgono strumento e counselor, poi si entra
// nel flusso di `/` come uno studente: punteggi, modalità e chat sono quelli
// dell'app, senza copie. RIASEC resta fuori: si compila solo nel runner.
const INSTRUMENTS = ACTIVE_QUESTIONNAIRE_IDS.filter((id) => id !== 'RIASEC');

type Load = 'loading' | 'ready' | 'unavailable';

export default function ResearchPlaygroundPage() {
    const { lang, tf } = useI18n();
    const text = useCallback((key: ResearchTextKey) => researchText(lang, key), [lang]);
    const router = useRouter();
    const [load, setLoad] = useState<Load>('loading');
    const [instrument, setInstrument] = useState<string>(INSTRUMENTS[0]);
    const [counselorId, setCounselorId] = useState<number | null>(null);
    const [opening, setOpening] = useState(false);
    const [error, setError] = useState(false);

    useEffect(() => {
        let active = true;
        void fetchResearchAccess().then((access) => {
            if (active) setLoad(hasResearchSection(access, 'playground') ? 'ready' : 'unavailable');
        });
        void fetchAccountPreferences()
            .then((prefs) => { if (active) setCounselorId(prefs.counselor_id); })
            .catch(() => undefined);
        return () => { active = false; };
    }, []);

    // Il counselor scelto diventa la preferenza dell'account, come nella
    // pagina /counselor: è quella che la chat dell'app rilegge.
    const open = async (id: number) => {
        if (opening) return;
        setOpening(true);
        setError(false);
        try {
            await saveAccountPreferences(id);
            setPlaygroundActive(true);
            router.push(instrumentStartHref(instrument, true));
        } catch {
            setError(true);
            setOpening(false);
        }
    };

    return (
        <section className="page-wide space-y-6 px-4 py-8">
            <PageHeader title={text('playground.title')} subtitle={text('playground.subtitle')} />
            <Callout variant="warning">{text('playground.testInstance')}</Callout>
            {load === 'unavailable' && <Callout>{text('playground.unavailable')}</Callout>}
            {load === 'ready' && (
                <>
                    <Field label={text('playground.instrument')} help={text('playground.instrumentHelp')} className="max-w-xl">
                        <Select value={instrument} onChange={(event) => setInstrument(event.target.value)} disabled={opening}>
                            {INSTRUMENTS.map((id) => (
                                <option key={id} value={id}>{tf(`q.${id}.fullName`, id)}</option>
                            ))}
                        </Select>
                    </Field>
                    {error && <Callout variant="danger">{text('playground.error')}</Callout>}
                    <CounselorSelector
                        questionnaireType={instrument}
                        questionnaireName={tf(`q.${instrument}.fullName`, instrument)}
                        initialSelectedId={counselorId}
                        busy={opening}
                        onContinue={(id) => { void open(id); }}
                    />
                </>
            )}
        </section>
    );
}
