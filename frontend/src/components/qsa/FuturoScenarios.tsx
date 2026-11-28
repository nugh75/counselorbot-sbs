'use client';

import { useState } from 'react';
import { useI18n } from '@/lib/i18n-context';
import { futuroText } from '@/lib/i18n-futuro';
import { scenarioChoiceMessage, scenarioDraft, scenarioEditMessage, type FuturoScenario } from '@/lib/futuro-blocks';
import { Button } from '@/components/ui/Button';
import { Field, Textarea } from '@/components/ui/Field';

// Tre futuri possibili del passo «Tre futuri possibili». La persona può
// sceglierne uno così com'è oppure aprirlo, cambiarlo e inviare la sua versione.
export function FuturoScenarios({ scenarios, disabled, onSend }: {
    scenarios: FuturoScenario[];
    disabled: boolean;
    onSend: (text: string) => void;
}) {
    const { lang } = useI18n();
    const [editing, setEditing] = useState<number | null>(null);
    const [draft, setDraft] = useState('');

    const startEdit = (index: number) => {
        setEditing(index);
        setDraft(scenarioDraft(scenarios[index]));
    };
    const sendEdit = () => {
        if (!draft.trim()) return;
        onSend(scenarioEditMessage(lang, draft));
        setEditing(null);
        setDraft('');
    };

    return <section aria-labelledby="futuro-scenarios-title" className="max-h-[55vh] space-y-3 overflow-y-auto border-t border-line bg-surface p-4">
        <h2 id="futuro-scenarios-title" className="text-sm font-semibold text-ink">{futuroText(lang, 'scenarios.title')}</h2>
        <p className="text-sm text-ink-muted">{futuroText(lang, 'scenarios.intro')}</p>
        <ul className="grid gap-3 lg:grid-cols-3">
            {scenarios.map((scenario, index) => {
                const headingId = `futuro-scenario-${index}`;
                return <li key={`${index}:${scenario.title}`} aria-labelledby={headingId} className="space-y-3 rounded-card border border-line bg-surface p-4">
                    <h3 id={headingId} className="break-words font-semibold text-ink">{scenario.title}</h3>
                    <p className="whitespace-pre-wrap break-words text-sm text-ink-body">{scenario.story}</p>
                    {scenario.steps.length > 0 && <div className="space-y-1">
                        <p className="text-xs font-semibold text-ink-muted">{futuroText(lang, 'scenarios.steps')}</p>
                        <ul className="list-inside list-disc space-y-1 text-sm text-ink-body">
                            {scenario.steps.map((step, stepIndex) => <li key={`${stepIndex}:${step}`}>{step}</li>)}
                        </ul>
                    </div>}
                    <div className="flex flex-wrap gap-2">
                        <Button type="button" disabled={disabled} onClick={() => onSend(scenarioChoiceMessage(lang, scenario))}>
                            {futuroText(lang, 'scenarios.choose')}
                        </Button>
                        <Button type="button" variant="secondary" disabled={disabled} aria-expanded={editing === index}
                            onClick={() => startEdit(index)}>
                            {futuroText(lang, 'scenarios.edit')}
                        </Button>
                    </div>
                    {editing === index && <div className="space-y-2 border-t border-line pt-3">
                        <Field label={futuroText(lang, 'scenarios.editLabel')}>
                            <Textarea rows={8} value={draft} onChange={event => setDraft(event.target.value)} disabled={disabled} />
                        </Field>
                        <div className="flex flex-wrap gap-2">
                            <Button type="button" disabled={disabled || !draft.trim()} onClick={sendEdit}>
                                {futuroText(lang, 'scenarios.save')}
                            </Button>
                            <Button type="button" variant="secondary" disabled={disabled} onClick={() => setEditing(null)}>
                                {futuroText(lang, 'scenarios.cancel')}
                            </Button>
                        </div>
                    </div>}
                </li>;
            })}
        </ul>
    </section>;
}
