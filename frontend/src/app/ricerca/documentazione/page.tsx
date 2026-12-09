'use client';

import { Children, isValidElement, Suspense, useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import ReactMarkdown, { type Components } from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { FileText } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Callout } from '@/components/ui/Callout';
import { markdownComponents } from '@/components/ui/ChatMarkdown';
import { PageHeader } from '@/components/ui/PageHeader';
import { SkeletonEntryList, SkeletonText } from '@/components/ui/Skeleton';
import { apiFetch } from '@/lib/auth';
import { useI18n } from '@/lib/i18n-context';
import { researchText, type ResearchTextKey } from '@/lib/i18n-research';
import {
    groupDocuments,
    headingSlug,
    resolveDocLink,
    splitDetails,
    type DocFile,
    type DocSection,
} from '@/lib/research-docs';
import { cn } from '@/lib/utils';

type Load = 'loading' | 'ready' | 'unavailable' | 'error';
type Text = (key: ResearchTextKey, values?: Record<string, string | number>) => string;

const DEFAULT_DOC = 'esperimenti/README.md';

// Documentazione dei test (#1141): indice a sinistra, documento a destra. Il
// documento aperto sta nell'indirizzo (`?doc=`), così si condivide e il tasto
// indietro funziona; i link relativi tra documenti restano nella pagina.
export default function ResearchDocsPage() {
    return (
        <Suspense fallback={null}>
            <ResearchDocs />
        </Suspense>
    );
}

function ResearchDocs() {
    const { lang } = useI18n();
    const text = useCallback<Text>((key, values) => researchText(lang, key, values), [lang]);
    const router = useRouter();
    const pathname = usePathname();
    const searchParams = useSearchParams();
    const [load, setLoad] = useState<Load>('loading');
    const [sections, setSections] = useState<DocSection[]>([]);

    const fetchIndex = useCallback(async () => {
        setLoad('loading');
        try {
            const res = await apiFetch('/api/research/docs');
            if (res.status === 404) return setLoad('unavailable');
            if (!res.ok) return setLoad('error');
            const body = (await res.json()) as { sections: DocSection[] };
            setSections(body.sections);
            setLoad('ready');
        } catch {
            setLoad('error');
        }
    }, []);

    useEffect(() => {
        // eslint-disable-next-line react-hooks/set-state-in-effect -- first load of the page data
        void fetchIndex();
    }, [fetchIndex]);

    const known = useMemo(() => new Set(sections.flatMap((section) => section.documents.map((doc) => doc.path))), [sections]);
    const firstDoc = sections.find((section) => section.documents.length > 0)?.documents[0]?.path ?? null;
    const requested = searchParams.get('doc');
    const current = requested ?? (known.has(DEFAULT_DOC) ? DEFAULT_DOC : firstDoc);

    const open = useCallback((path: string, anchor = '') => {
        router.push(`${pathname}?doc=${encodeURIComponent(path)}${anchor ? `#${encodeURIComponent(anchor)}` : ''}`);
    }, [router, pathname]);

    return (
        <div className="min-h-screen bg-surface-sunken">
            <section className="page-wide space-y-6 px-4 py-8">
                <PageHeader title={text('docs.title')} subtitle={text('docs.subtitle')} />
                {load === 'loading' && <SkeletonEntryList rows={4} />}
                {load === 'unavailable' && <Callout>{text('evaluations.unavailable')}</Callout>}
                {load === 'error' && (
                    <Callout variant="danger">
                        <p>{text('evaluations.loadError')}</p>
                        <Button variant="secondary" size="sm" className="mt-2" onClick={() => void fetchIndex()}>
                            {text('evaluations.retry')}
                        </Button>
                    </Callout>
                )}
                {load === 'ready' && known.size === 0 && <Callout>{text('docs.empty')}</Callout>}
                {load === 'ready' && known.size > 0 && (
                    <div className="grid gap-4 lg:grid-cols-12">
                        <DocIndex sections={sections} current={current} onOpen={open} text={text} />
                        <div className="min-w-0 lg:col-span-8 xl:col-span-9">
                            {current
                                ? <DocViewer key={current} path={current} known={known} onOpen={open} text={text} />
                                : <Callout>{text('docs.select')}</Callout>}
                        </div>
                    </div>
                )}
            </section>
        </div>
    );
}

function DocIndex({ sections, current, onOpen, text }: {
    sections: DocSection[];
    current: string | null;
    onOpen: (path: string) => void;
    text: Text;
}) {
    const link = (path: string, title: string) => (
        <li key={path}>
            <a
                href={`?doc=${encodeURIComponent(path)}`}
                onClick={(event) => { event.preventDefault(); onOpen(path); }}
                aria-current={path === current ? 'page' : undefined}
                title={path}
                className={cn(
                    'block rounded-control px-2 py-1 text-sm [overflow-wrap:anywhere]',
                    path === current ? 'bg-brand-soft font-semibold text-link' : 'text-ink-body hover:bg-surface-sunken hover:text-link',
                )}
            >
                {title}
            </a>
        </li>
    );
    return (
        <nav
            aria-label={text('docs.index')}
            className="space-y-4 rounded-card border border-line bg-surface p-3 shadow-card lg:sticky lg:top-20 lg:col-span-4 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto xl:col-span-3"
        >
            {sections.filter((section) => section.documents.length > 0).map((section) => (
                <section key={section.key} className="space-y-1">
                    <h2 className="px-2 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                        {text(`docs.section.${section.key}` as ResearchTextKey)}
                    </h2>
                    {groupDocuments(section.documents).map(({ group, documents }) => (
                        group === '' ? (
                            <ul key="top" className="space-y-0.5">{documents.map((doc) => link(doc.path, doc.title))}</ul>
                        ) : (
                            <details key={group} open={documents.some((doc) => doc.path === current)} className="group">
                                <summary className="cursor-pointer rounded-control px-2 py-1 text-sm text-ink hover:bg-surface-sunken [overflow-wrap:anywhere]">
                                    {group} <span className="text-xs text-ink-muted">· {text('docs.count', { n: documents.length })}</span>
                                </summary>
                                <ul className="ml-2 space-y-0.5 border-l border-line pl-2">{documents.map((doc) => link(doc.path, doc.title))}</ul>
                            </details>
                        )
                    ))}
                </section>
            ))}
        </nav>
    );
}

function childrenText(children: ReactNode): string {
    return Children.toArray(children).map((child) => {
        if (typeof child === 'string' || typeof child === 'number') return String(child);
        if (isValidElement<{ children?: ReactNode }>(child)) return childrenText(child.props.children);
        return '';
    }).join('');
}

// Titoli con l'id come GitHub: le ancore dei documenti (`#taratura`) funzionano.
type HeadingProps = { id?: string; children?: ReactNode };
function headingWithId(Tag: 'h1' | 'h2' | 'h3' | 'h4') {
    const Base = markdownComponents[Tag] as (props: HeadingProps) => ReactNode;
    function Heading(props: HeadingProps) {
        return <Base {...props} id={headingSlug(childrenText(props.children))} />;
    }
    return Heading;
}
const HEADINGS: Components = { h1: headingWithId('h1'), h2: headingWithId('h2'), h3: headingWithId('h3'), h4: headingWithId('h4') };

function scrollToAnchor(anchor: string) {
    if (!anchor) return;
    document.getElementById(anchor)?.scrollIntoView({ block: 'start' });
}

function DocViewer({ path, known, onOpen, text }: {
    path: string;
    known: ReadonlySet<string>;
    onOpen: (path: string, anchor?: string) => void;
    text: Text;
}) {
    const [doc, setDoc] = useState<DocFile | null>(null);
    const [load, setLoad] = useState<Load>('loading');

    useEffect(() => {
        let active = true;
        apiFetch(`/api/research/docs/file?path=${encodeURIComponent(path)}`)
            .then(async (res) => {
                if (!active) return;
                if (!res.ok) return setLoad(res.status === 404 ? 'unavailable' : 'error');
                setDoc((await res.json()) as DocFile);
                setLoad('ready');
            })
            .catch(() => { if (active) setLoad('error'); });
        return () => { active = false; };
    }, [path]);

    // Dopo il caricamento: l'ancora dell'indirizzo, altrimenti l'inizio.
    useEffect(() => {
        if (load !== 'ready') return;
        const anchor = decodeURIComponent(window.location.hash.slice(1));
        if (anchor) scrollToAnchor(anchor);
    }, [load, doc]);

    const components = useMemo<Components>(() => {
        return {
            ...markdownComponents,
            ...HEADINGS,
            a: ({ href, children }) => {
                const target = resolveDocLink(path, href ?? '', known);
                const style = 'font-semibold text-link underline underline-offset-2 hover:text-ink';
                if (target.kind === 'external') return <a href={target.href} target="_blank" rel="noopener noreferrer" className={style}>{children}</a>;
                if (target.kind === 'anchor') {
                    return (
                        <a href={`#${encodeURIComponent(target.anchor)}`} className={style} onClick={(event) => {
                            event.preventDefault();
                            window.history.replaceState(null, '', `#${encodeURIComponent(target.anchor)}`);
                            scrollToAnchor(target.anchor);
                        }}>
                            {children}
                        </a>
                    );
                }
                if (target.kind === 'doc') {
                    return (
                        <a href={`?doc=${encodeURIComponent(target.path)}`} className={style} onClick={(event) => {
                            event.preventDefault();
                            if (target.path === path) scrollToAnchor(target.anchor);
                            else onOpen(target.path, target.anchor);
                        }}>
                            {children}
                        </a>
                    );
                }
                return <span className="text-ink-muted" title={text('docs.missingLink')}>{children}</span>;
            },
        };
    }, [path, known, onOpen, text]);

    if (load === 'loading') return <div className="rounded-card border border-line bg-surface p-4"><SkeletonText lines={8} /></div>;
    if (load === 'unavailable') return <Callout>{text('docs.notFound')}</Callout>;
    if (load === 'error' || !doc) return <Callout variant="danger">{text('evaluations.loadError')}</Callout>;

    return (
        <article className="min-w-0 space-y-2 rounded-card border border-line bg-surface p-4 shadow-card md:p-6">
            <p className="flex items-center gap-1 font-mono text-xs text-ink-muted [overflow-wrap:anywhere]">
                <FileText className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                {doc.path}
            </p>
            {doc.kind === 'json' ? (
                <pre className="max-w-full overflow-x-auto rounded-control bg-surface-raised p-3 text-xs"><code>{doc.content}</code></pre>
            ) : (
                <div className="min-w-0 max-w-full text-ink-body [overflow-wrap:anywhere]">
                    {splitDetails(doc.content).map((segment, index) => (
                        segment.kind === 'details' ? (
                            <details key={index} className="my-2 rounded-control border border-line bg-surface-raised px-3 py-2 text-sm">
                                <summary className="cursor-pointer text-xs text-ink-muted">{segment.summary}</summary>
                                <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>{segment.content}</ReactMarkdown>
                            </details>
                        ) : (
                            <ReactMarkdown key={index} remarkPlugins={[remarkGfm]} components={components}>{segment.content}</ReactMarkdown>
                        )
                    ))}
                </div>
            )}
        </article>
    );
}
