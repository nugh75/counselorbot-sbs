// Documentazione dei test (#1141): forma di GET /research/docs e regole pure
// della pagina (link relativi tra documenti, blocchi <details>), testate senza
// browser. Il backend resta il solo guardiano dei percorsi.

export type DocSectionKey = 'experiments' | 'reports' | 'grid' | 'decisions' | 'chats';

export interface DocEntry {
    path: string;
    title: string;
    group: string;
}

export interface DocSection {
    key: DocSectionKey;
    documents: DocEntry[];
}

export interface DocFile {
    path: string;
    title: string;
    kind: 'markdown' | 'json';
    content: string;
}

function decode(value: string): string {
    try {
        return decodeURIComponent(value);
    } catch {
        return value;
    }
}

export type DocLink =
    | { kind: 'doc'; path: string; anchor: string }
    | { kind: 'anchor'; anchor: string }
    | { kind: 'external'; href: string }
    | { kind: 'missing' };

// Un link del documento `from`: un altro documento dell'indice (anche una
// cartella con README.md), un'ancora nella pagina, un indirizzo esterno o
// niente (file non mostrato o fuori dalla radice).
export function resolveDocLink(from: string, href: string, known: ReadonlySet<string>): DocLink {
    const target = href.trim();
    if (!target) return { kind: 'missing' };
    if (target.startsWith('#')) return { kind: 'anchor', anchor: decode(target.slice(1)) };
    if (/^(https?:|mailto:)/i.test(target)) return { kind: 'external', href: target };
    if (/^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith('/')) return { kind: 'missing' };
    const [rawPath, rawAnchor = ''] = target.split('#', 2);
    const parts = from.split('/').slice(0, -1);
    for (const part of decode(rawPath.split('?', 1)[0]).split('/')) {
        if (part === '' || part === '.') continue;
        if (part === '..') {
            if (parts.length === 0) return { kind: 'missing' };
            parts.pop();
        } else {
            parts.push(part);
        }
    }
    const path = parts.join('/');
    const anchor = decode(rawAnchor);
    for (const candidate of [path, path ? `${path}/README.md` : 'README.md']) {
        if (known.has(candidate)) return { kind: 'doc', path: candidate, anchor };
    }
    return { kind: 'missing' };
}

// Id dei titoli come GitHub, così le ancore dei documenti funzionano.
export function headingSlug(text: string): string {
    return text
        .trim()
        .toLowerCase()
        .replace(/[^\p{L}\p{N}\s_-]/gu, '')
        .replace(/\s/g, '-');
}

export type DocSegment = { kind: 'markdown'; content: string } | { kind: 'details'; summary: string; content: string };

// I resoconti delle chat usano <details><summary>…</summary>…</details>: il
// Markdown della pagina non mostra HTML grezzo, quindi diventano un blocco
// apribile. Tutto il resto resta testo.
const DETAILS = /<details>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/g;

export function splitDetails(content: string): DocSegment[] {
    const segments: DocSegment[] = [];
    let last = 0;
    for (const match of content.matchAll(DETAILS)) {
        const before = content.slice(last, match.index);
        if (before.trim()) segments.push({ kind: 'markdown', content: before });
        segments.push({ kind: 'details', summary: match[1].trim(), content: match[2] });
        last = (match.index ?? 0) + match[0].length;
    }
    const rest = content.slice(last);
    if (rest.trim()) segments.push({ kind: 'markdown', content: rest });
    return segments;
}

// Gruppi dell'indice nell'ordine dei documenti ('' = in cima, sempre aperto).
export function groupDocuments(documents: DocEntry[]): { group: string; documents: DocEntry[] }[] {
    const groups = new Map<string, DocEntry[]>();
    for (const document of documents) {
        const list = groups.get(document.group) ?? [];
        list.push(document);
        groups.set(document.group, list);
    }
    return [...groups].map(([group, list]) => ({ group, documents: list }));
}
