// Card e scenari privati di «Pensare il futuro» (backend/futuro_blocks.py).
// Il `kind` dice al modello quanto una card è vicina alla persona, ma non
// raggiunge mai l'interfaccia: qui resta un dato interno e non entra nei testi
// che lo studente invia in chat.
// @ts-expect-error -- Node runs TypeScript files directly.
import { futuroText } from './i18n-futuro.ts';

export const FUTURO_CARD_KINDS = ['real', 'near', 'opposite', 'distractor'] as const;
export type FuturoCardKind = (typeof FUTURO_CARD_KINDS)[number];

export interface FuturoCard {
    text: string;
    kind: FuturoCardKind;
    note: string;
}

export interface FuturoScenario {
    title: string;
    story: string;
    steps: string[];
}

const MAX_CARDS = 8;
const MAX_SCENARIOS = 3;

function text(value: unknown, limit: number): string {
    return typeof value === 'string' ? value.trim().slice(0, limit) : '';
}

export function parseFuturoCards(payload: unknown): FuturoCard[] {
    if (!Array.isArray(payload)) return [];
    const cards: FuturoCard[] = [];
    for (const item of payload) {
        if (!item || typeof item !== 'object') continue;
        const row = item as Record<string, unknown>;
        const cardText = text(row.text, 300);
        if (!cardText) continue;
        const kind = FUTURO_CARD_KINDS.includes(row.kind as FuturoCardKind) ? row.kind as FuturoCardKind : 'real';
        cards.push({ text: cardText, kind, note: text(row.note, 400) });
    }
    return cards.slice(0, MAX_CARDS);
}

export function parseFuturoScenarios(payload: unknown): FuturoScenario[] {
    if (!Array.isArray(payload)) return [];
    const scenarios: FuturoScenario[] = [];
    for (const item of payload) {
        if (!item || typeof item !== 'object') continue;
        const row = item as Record<string, unknown>;
        const title = text(row.title, 120);
        const story = text(row.story, 900);
        if (!title && !story) continue;
        const steps = Array.isArray(row.steps)
            ? row.steps.map(step => text(step, 240)).filter(Boolean).slice(0, 5)
            : [];
        scenarios.push({ title, story, steps });
    }
    return scenarios.slice(0, MAX_SCENARIOS);
}

export function toggleCard(selected: readonly number[], index: number): number[] {
    return selected.includes(index) ? selected.filter(value => value !== index) : [...selected, index];
}

export function selectedCards(cards: readonly FuturoCard[], selected: readonly number[]): FuturoCard[] {
    return cards.filter((_, index) => selected.includes(index));
}

export function cardsMessage(lang: string, cards: readonly FuturoCard[], selected: readonly number[]): string {
    const chosen = selectedCards(cards, selected);
    if (!chosen.length) return '';
    return `${futuroText(lang, 'cards.messageIntro')}\n${chosen.map(card => `- ${card.text}`).join('\n')}`;
}

export function scenarioDraft(scenario: FuturoScenario): string {
    return [
        scenario.title,
        scenario.story,
        scenario.steps.length ? scenario.steps.map(step => `- ${step}`).join('\n') : '',
    ].filter(Boolean).join('\n\n');
}

export function scenarioChoiceMessage(lang: string, scenario: FuturoScenario): string {
    const steps = scenario.steps.length
        ? `\n\n${futuroText(lang, 'scenarios.steps')}:\n${scenario.steps.map(step => `- ${step}`).join('\n')}`
        : '';
    return `${futuroText(lang, 'scenarios.chosen', { title: scenario.title })}\n\n${scenario.story}${steps}`.trim();
}

export function scenarioEditMessage(lang: string, draft: string): string {
    return `${futuroText(lang, 'scenarios.edited')}\n\n${draft.trim()}`.trim();
}
