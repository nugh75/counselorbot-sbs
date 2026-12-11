'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Callout } from '@/components/ui/Callout';
import { Field, Select } from '@/components/ui/Field';
import { PageHeader } from '@/components/ui/PageHeader';
import { CounselorSelector } from '@/components/questionnaire/CounselorSelector';
import { fetchAccountPreferences, saveAccountPreferences } from '@/lib/account-preferences';
import { apiFetch } from '@/lib/auth';
import { fetchCounselors } from '@/lib/counselor';
import { instrumentStartHref } from '@/lib/home-entry';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import { fetchResearchAccess, hasResearchSection, setPlaygroundActive } from '@/lib/research-access';
import {
    choiceFromExperiment,
    modelLabel,
    readPlaygroundChoice,
    sameModel,
    savePlaygroundChoice,
    type PlaygroundCatalog,
    type PlaygroundChoice,
} from '@/lib/research-playground';
import { ACTIVE_QUESTIONNAIRE_IDS } from '@/lib/tool-catalog';

// «Prova chat» (#1232): sull'istanza di test la chat dell'app non è
// raggiungibile dal menu. Qui si scelgono strumento e counselor, poi si entra
// nel flusso di `/` come uno studente: punteggi, modalità e chat sono quelli
// dell'app, senza copie. RIASEC resta fuori: si compila solo nel runner.
// #1234: la configurazione di prova (modello provato nei blocchi, istruzioni di
// prova) vale per la sessione del browser e non tocca il DB.
const INSTRUMENTS = ACTIVE_QUESTIONNAIRE_IDS.filter((id) => id !== 'RIASEC');

const OUTCOME_KEYS: Record<string, ResearchTextKey> = {
    promossa: 'experiments.esito.promossa',
    archiviata: 'experiments.esito.archiviata',
    in_prova: 'experiments.esito.in_prova',
    da_ripetere: 'experiments.esito.da_ripetere',
};

type Load = 'loading' | 'ready' | 'unavailable';

const EMPTY_CHOICE: PlaygroundChoice = { model: null, directives: [] };

export default function ResearchPlaygroundPage() {
    const { lang, tf } = useI18n();
    const text = useCallback((key: ResearchTextKey) => researchText(lang, key), [lang]);
    const router = useRouter();
    const [load, setLoad] = useState<Load>('loading');
    // Tornando da «Cambia» la pagina riparte dalle scelte di questa sessione.
    const [choice, setChoice] = useState<PlaygroundChoice>(() => readPlaygroundChoice() ?? EMPTY_CHOICE);
    const [instrument, setInstrument] = useState<string>(() => {
        const saved = readPlaygroundChoice()?.instrument;
        return saved && INSTRUMENTS.includes(saved) ? saved : INSTRUMENTS[0];
    });
    const [counselorId, setCounselorId] = useState<number | null>(() => readPlaygroundChoice()?.counselorId ?? null);
    const [catalog, setCatalog] = useState<PlaygroundCatalog | null>(null);
    const [catalogMissing, setCatalogMissing] = useState(false);
    const [opening, setOpening] = useState(false);
    const [error, setError] = useState(false);

    useEffect(() => {
        let active = true;
        void fetchResearchAccess().then((access) => {
            if (active) setLoad(hasResearchSection(access, 'playground') ? 'ready' : 'unavailable');
        });
        void fetchAccountPreferences()
            .then((prefs) => { if (active) setCounselorId((current) => current ?? prefs.counselor_id); })
            .catch(() => undefined);
        void apiFetch('/api/research/playground')
            .then(async (res) => {
                if (!res.ok) throw new Error(String(res.status));
                const data = (await res.json()) as PlaygroundCatalog;
                if (active) setCatalog(data);
            })
            .catch(() => { if (active) setCatalogMissing(true); });
        return () => { active = false; };
    }, []);

    const reasoningWords = { on: text('playground.reasoning.on'), off: text('playground.reasoning.off') };
    const outcomeLabel = (outcome: string | null) => (outcome ? (OUTCOME_KEYS[outcome] ? text(OUTCOME_KEYS[outcome]) : outcome) : '');
    const experiment = catalog?.experiments.find((item) => item.id === choice.experiment?.id) ?? null;

    const pickExperiment = (id: string) => {
        const found = catalog?.experiments.find((item) => item.id === id);
        setChoice((current) => (found ? choiceFromExperiment(found, current.experiment?.side ?? 'after', current) : { ...current, experiment: null }));
    };
    const pickSide = (side: 'before' | 'after') => {
        if (experiment) setChoice((current) => choiceFromExperiment(experiment, side, current));
    };
    const pickModel = (value: string) => {
        const model = value === '' ? null : catalog?.models[Number(value)] ?? null;
        setChoice((current) => ({
            ...current,
            model: model ? { provider: model.provider, model: model.model, reasoning: model.reasoning } : null,
        }));
    };
    const toggleDirective = (key: string, on: boolean) => {
        setChoice((current) => ({
            ...current,
            directives: on ? [...current.directives.filter((item) => item !== key), key] : current.directives.filter((item) => item !== key),
        }));
    };
    const modelIndex = catalog?.models.findIndex((model) => sameModel(model, choice.model)) ?? -1;

    // Il counselor scelto diventa la preferenza dell'account, come nella
    // pagina /counselor: è quella che la chat dell'app rilegge.
    const open = async (id: number) => {
        if (opening) return;
        setOpening(true);
        setError(false);
        try {
            await saveAccountPreferences(id);
            const name = await fetchCounselors(lang, lang, instrument)
                .then((list) => list.find((item) => item.id === id)?.name)
                .catch(() => undefined);
            setPlaygroundActive(true);
            savePlaygroundChoice({ ...choice, instrument, counselorId: id, counselorName: name });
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

                    <fieldset className="max-w-3xl space-y-4 rounded-card border border-line bg-surface p-4">
                        <legend className="px-1 text-sm font-semibold text-ink">{text('playground.config.title')}</legend>
                        <p className="text-sm text-ink-muted">{text('playground.config.help')}</p>
                        {catalogMissing && <Callout>{text('playground.catalogMissing')}</Callout>}
                        {catalog && (
                            <>
                                <Field label={text('playground.experiment')} help={text('playground.experimentHelp')}>
                                    <Select value={experiment?.id ?? ''} onChange={(event) => pickExperiment(event.target.value)} disabled={opening}>
                                        <option value="">{text('playground.experimentNone')}</option>
                                        {catalog.experiments.map((item) => (
                                            <option key={item.id} value={item.id}>
                                                {item.title}{item.outcome ? ` — ${outcomeLabel(item.outcome)}` : ''}
                                            </option>
                                        ))}
                                    </Select>
                                </Field>
                                {experiment && experiment.key && (
                                    <div className="flex flex-wrap gap-4 text-sm" role="radiogroup" aria-label={text('playground.experiment')}>
                                        {(['before', 'after'] as const).map((side) => (
                                            <label key={side} className="inline-flex items-center gap-2">
                                                <input
                                                    type="radio"
                                                    name="playground-side"
                                                    checked={choice.experiment?.side === side}
                                                    onChange={() => pickSide(side)}
                                                    disabled={opening}
                                                />
                                                {text(side === 'before' ? 'playground.side.before' : 'playground.side.after')}
                                            </label>
                                        ))}
                                    </div>
                                )}
                                {experiment && !experiment.key && <Callout>{text('playground.noKey')}</Callout>}

                                <Field label={text('playground.model')} help={text('playground.modelHelp')}>
                                    <Select value={modelIndex >= 0 ? String(modelIndex) : ''} onChange={(event) => pickModel(event.target.value)} disabled={opening}>
                                        <option value="">{text('playground.modelCounselor')}</option>
                                        {catalog.models.map((model, index) => (
                                            <option key={`${model.provider}:${model.model}:${model.reasoning}`} value={String(index)}>
                                                {modelLabel(model, reasoningWords)}
                                            </option>
                                        ))}
                                    </Select>
                                </Field>

                                <fieldset className="space-y-2">
                                    <legend className="text-sm font-semibold text-ink">{text('playground.directives')}</legend>
                                    <p className="text-xs text-ink-muted">{text('playground.directivesHelp')}</p>
                                    {catalog.directives.map((directive) => (
                                        <label key={directive.key} className="flex items-start gap-2 text-sm">
                                            <input
                                                type="checkbox"
                                                className="mt-1"
                                                checked={choice.directives.includes(directive.key)}
                                                onChange={(event) => toggleDirective(directive.key, event.target.checked)}
                                                disabled={opening}
                                            />
                                            <span>
                                                <code className="font-mono">{directive.key}</code>
                                                <span className="text-ink-muted">
                                                    {' — '}
                                                    {directive.experiments.length
                                                        ? directive.experiments.map((item) => `${item.title}${item.outcome ? ` (${outcomeLabel(item.outcome)})` : ''}`).join('; ')
                                                        : text('playground.directiveUnused')}
                                                </span>
                                            </span>
                                        </label>
                                    ))}
                                </fieldset>
                            </>
                        )}
                    </fieldset>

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
