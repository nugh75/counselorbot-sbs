// Strumenti citati nel testo di una risposta (id tecnico o nome visibile):
// diventano il nome visibile, e una pillola-link se lo strumento è abilitato.
// La mappa è chiave (id o nome) → { label, href? }: senza href resta testo.

export interface ToolMention {
    label: string;
    href?: string;
}

export type ToolMentions = ReadonlyMap<string, ToolMention>;

interface MdNode {
    type: string;
    value?: string;
    children?: MdNode[];
    data?: Record<string, unknown>;
}

// Niente pillole dentro codice o link già presenti (un link nel link non è valido).
const SKIPPED = new Set(['code', 'inlineCode', 'link', 'linkReference']);

function mentionPattern(mentions: ToolMentions): RegExp | null {
    const keys = [...mentions.keys()].filter(Boolean).sort((a, b) => b.length - a.length);
    if (keys.length === 0) return null;
    const alternatives = keys.map(key => key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
    // Confini di parola Unicode: «QSA» non scatta dentro «QSAr» né «Idea» dentro «Ideale».
    // ponytail: confronto esatto (maiuscole comprese); un nome che è anche parola comune
    // («Idea») scatta solo scritto così, ad esempio a inizio frase.
    return new RegExp(`(?<![\\p{L}\\p{N}_])(?:${alternatives})(?![\\p{L}\\p{N}_])`, 'gu');
}

// Per la voce, l'annuncio allo screen reader e il testo inviato ai diagrammi.
export function replaceToolMentions(text: string, mentions: ToolMentions | undefined): string {
    const pattern = mentions && mentionPattern(mentions);
    return pattern ? text.replace(pattern, key => mentions.get(key)?.label ?? key) : text;
}

function splitText(node: MdNode, pattern: RegExp, mentions: ToolMentions): MdNode[] {
    const value = node.value ?? '';
    const parts: MdNode[] = [];
    let cursor = 0;
    for (const match of value.matchAll(pattern)) {
        const mention = mentions.get(match[0]);
        if (!mention) continue;
        const start = match.index ?? 0;
        if (start > cursor) parts.push({ type: 'text', value: value.slice(cursor, start) });
        parts.push(mention.href
            ? { type: 'text', value: mention.label, data: { hName: 'span', hProperties: { dataToolMention: mention.href } } }
            : { type: 'text', value: mention.label });
        cursor = start + match[0].length;
    }
    if (cursor === 0) return [node];
    if (cursor < value.length) parts.push({ type: 'text', value: value.slice(cursor) });
    return parts;
}

function transform(node: MdNode, pattern: RegExp, mentions: ToolMentions): void {
    if (!node.children || SKIPPED.has(node.type)) return;
    node.children = node.children.flatMap(child => {
        if (child.type === 'text') return splitText(child, pattern, mentions);
        transform(child, pattern, mentions);
        return [child];
    });
}

// Plugin remark: le citazioni con href diventano <span data-tool-mention="href">,
// che ChatMarkdown disegna come pillola.
export function remarkToolMentions(mentions: ToolMentions) {
    return () => (tree: MdNode) => {
        const pattern = mentionPattern(mentions);
        if (pattern) transform(tree, pattern, mentions);
    };
}
