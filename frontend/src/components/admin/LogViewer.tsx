'use client';

import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import {
    BarChart3,
    ChevronDown,
    ChevronLeft,
    ChevronRight,
    Download,
    FileJson,
    Filter,
    MessageSquare,
    RefreshCw,
    Search,
    ShieldCheck,
    SlidersHorizontal,
    ThumbsDown,
    ThumbsUp,
    Trash2,
    X,
} from 'lucide-react';
import { format } from 'date-fns';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useI18n } from '@/lib/i18n-context';
import { Button, Spinner, SPIN } from '@/components/ui/Button';
import { ConfirmInline } from '@/components/ui/ConfirmInline';
import { ChatBubble } from '@/components/ui/ChatBubble';
import { stripControlMarkers } from '@/lib/control-markers';

type LogDetails = Record<string, unknown>;

interface LogEntry {
    id: number;
    session_id: string;
    conversation_id?: string | null;
    action: string;
    timestamp: string;
    user_id?: number | null;
    username?: string | null;
    email?: string | null;
    anonymous_research_code?: string | null;
    provider?: string | null;
    model_name?: string | null;
    questionnaire_type?: string | null;
    phase?: string | null;
    mode?: string | null;
    response_id?: string | null;
    cost_usd?: number | null;
    helpful?: boolean | null;
    details?: LogDetails | string | null;
}

interface LogStats {
    total: number;
    distinct_sessions: number;
    distinct_conversations?: number;
    by_action: Record<string, number>;
    by_provider: Record<string, number>;
    by_questionnaire_type: Record<string, number>;
    turns_by_day: Array<{ date: string; turns: number }>;
    feedback: { rated: number; helpful: number; not_helpful: number };
    positive_feedback_pct: number;
}

interface RetentionStatus {
    retention_days: number;
    retention_enabled: boolean;
    total_logs: number;
    purgeable_logs: number;
    purge_cutoff?: string | null;
    oldest_log_timestamp?: string | null;
    age_buckets?: Record<string, number>;
}

interface PiiReport {
    redaction_enabled: boolean;
    scanned_logs: number;
    suspect_logs: number;
    by_type: Record<string, number>;
}

interface LogOptions {
    actions: string[];
    providers: string[];
    questionnaire_types: string[];
    usernames: string[];
    anonymous_research_codes: string[];
    conversation_ids: string[];
    models: string[];
    phases: string[];
    modes: string[];
}

interface MultiSelectFilterProps {
    label: string;
    options: string[];
    selected: string[];
    onChange: (next: string[]) => void;
    searchPlaceholder: string;
    selectedLabel: (n: number) => string;
    clearLabel: string;
    emptyLabel: string;
}

function MultiSelectFilter({
    label,
    options,
    selected,
    onChange,
    searchPlaceholder,
    selectedLabel,
    clearLabel,
    emptyLabel,
}: MultiSelectFilterProps) {
    const [open, setOpen] = useState(false);
    const [query, setQuery] = useState('');
    const ref = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (!open) return;
        const onClick = (event: MouseEvent) => {
            if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
        };
        document.addEventListener('mousedown', onClick);
        return () => document.removeEventListener('mousedown', onClick);
    }, [open]);

    const filtered = useMemo(() => {
        const needle = query.trim().toLowerCase();
        return needle ? options.filter((value) => value.toLowerCase().includes(needle)) : options;
    }, [options, query]);

    const toggle = (value: string) => {
        onChange(selected.includes(value) ? selected.filter((item) => item !== value) : [...selected, value]);
    };

    const summary = selected.length === 0
        ? label
        : selected.length === 1
            ? selected[0]
            : selectedLabel(selected.length);

    return (
        <div ref={ref} className="relative min-w-0">
            <Button variant="secondary"
                type="button"
                onClick={() => setOpen((value) => !value)}
                className="w-full justify-between focus:border-brand"
            >
                <span className={`truncate ${selected.length === 0 ? 'text-ink-muted' : ''}`}>{summary}</span>
                <ChevronDown className={`h-4 w-4 shrink-0 text-ink-muted transition-transform ${open ? 'rotate-180' : ''}`} />
            </Button>
            {open && (
                <div className="absolute z-20 mt-1 w-full min-w-[200px] rounded-control border border-line bg-surface p-2 shadow-pop">
                    <input
                        value={query}
                        onChange={(event) => setQuery(event.target.value)}
                        placeholder={searchPlaceholder}
                        className="mb-2 h-control w-full rounded-control border border-line px-2 text-sm focus:border-brand"
                        autoFocus
                    />
                    <div className="max-h-56 overflow-auto">
                        {filtered.length === 0 && (
                            <div className="px-2 py-4 text-center text-xs text-ink-muted">{emptyLabel}</div>
                        )}
                        {filtered.map((value) => (
                            <label key={value} className="flex cursor-pointer items-center gap-2 rounded-control px-2 py-2 text-sm text-ink-body hover:bg-surface-sunken">
                                <input
                                    type="checkbox"
                                    checked={selected.includes(value)}
                                    onChange={() => toggle(value)}
                                    className="h-4 w-4 rounded-control border-line-strong text-info focus:ring-focus"
                                />
                                <span className="truncate" title={value}>{value}</span>
                            </label>
                        ))}
                    </div>
                    {selected.length > 0 && (
                        <button
                            type="button"
                            onClick={() => onChange([])}
                            className="min-h-control mt-2 w-full rounded-control border border-line px-2 py-1 text-xs font-semibold text-ink-muted hover:bg-surface-sunken"
                        >
                            {clearLabel}
                        </button>
                    )}
                </div>
            )}
        </div>
    );
}

const DEFAULT_ACTIONS = ['chat_message', 'site_chat', 'chat_error'];
const DEFAULT_PROVIDERS = ['openai', 'anthropic', 'gemini', 'mistral', 'openrouter', 'omniroute', 'ollama', 'llamacpp', 'unknown'];
const DEFAULT_QUESTIONNAIRES = ['QSA', 'QSAr', 'ZTPI', 'QPCS', 'QPCC', 'QAP', 'SAVICKAS', 'EVENTO_STUDIO', 'EVENTO_PROFESSIONALE', 'FUTURO', 'OBIETTIVO_STUDIO', 'OBIETTIVO_DOCENZA', 'IDEA', 'SITE'];

function asObject(details: LogEntry['details']): LogDetails {
    if (!details) return {};
    if (typeof details === 'string') {
        try {
            const parsed = JSON.parse(details);
            return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : { raw: details };
        } catch {
            return { raw: details };
        }
    }
    return details;
}

function textValue(value: unknown): string {
    if (typeof value === 'string') return value;
    if (value === null || value === undefined) return '';
    if (typeof value === 'number' || typeof value === 'boolean') return String(value);
    return JSON.stringify(value);
}

function firstText(details: LogDetails, keys: string[]): string {
    for (const key of keys) {
        const value = textValue(details[key]);
        if (value.trim()) return value;
    }
    return '';
}

function formatDate(value?: string | null): string {
    if (!value) return '-';
    try {
        return format(new Date(value), 'dd/MM/yyyy HH:mm');
    } catch {
        return value;
    }
}

function LogMarkdown({ text }: { text: string }) {
    return (
        <div className="prose prose-sm min-w-0 max-w-none break-words text-ink-body prose-p:my-2 prose-pre:my-2 prose-pre:whitespace-pre-wrap prose-headings:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-1 prose-table:my-2">
            <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                    table: ({ children }) => <div className="my-4 overflow-x-auto"><table className="w-full border-collapse text-left text-sm">{children}</table></div>,
                    th: ({ children, style }) => <th style={style} className="border-b border-line bg-surface-sunken p-2 align-top font-semibold text-ink-body">{children}</th>,
                    td: ({ children, style }) => <td style={style} className="border-b border-line p-2 align-top">{children}</td>,
                }}
            >
                {text}
            </ReactMarkdown>
        </div>
    );
}

export function LogViewer() {
    const { t } = useI18n();
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(true);
    const [expandedLog, setExpandedLog] = useState<number | null>(null);
    const [detailView, setDetailView] = useState<'human' | 'json'>('human');
    const [view, setView] = useState<'logs' | 'stats' | 'hygiene'>('logs');
    const [autoRefresh, setAutoRefresh] = useState(false);
    const [page, setPage] = useState(0);
    const [limit, setLimit] = useState(50);
    const [sort, setSort] = useState<'desc' | 'asc'>('desc');
    const [filters, setFilters] = useState({
        q: '',
        action: '',
        provider: '',
        questionnaire_type: '',
        username: '',
        anonymous_research_code: '',
        conversation_id: '',
        from_date: '',
        to_date: '',
        model: '',
        paid_only: '',
        cost_min: '',
        cost_max: '',
        feedback: '',
        phase: '',
        mode: '',
        has_pii: '',
    });
    const [showAdvanced, setShowAdvanced] = useState(false);
    const [stats, setStats] = useState<LogStats | null>(null);
    const [statsLoading, setStatsLoading] = useState(false);
    const [retention, setRetention] = useState<RetentionStatus | null>(null);
    const [piiReport, setPiiReport] = useState<PiiReport | null>(null);
    const [hygieneLoading, setHygieneLoading] = useState(false);
    const [hygieneMessage, setHygieneMessage] = useState('');
    const [selectedSession, setSelectedSession] = useState<string | null>(null);
    const [confirming, setConfirming] = useState<'session' | 'retention' | null>(null);
    const [selectedSessionKind, setSelectedSessionKind] = useState<'session' | 'conversation'>('session');
    const overlayRef = useRef<HTMLDivElement>(null);
    const dialogRef = useRef<HTMLDivElement>(null);
    const closeRef = useRef<HTMLButtonElement>(null);
    const [sessionLogs, setSessionLogs] = useState<LogEntry[]>([]);
    const [sessionLoading, setSessionLoading] = useState(false);
    const [options, setOptions] = useState<LogOptions>({
        actions: [],
        providers: [],
        questionnaire_types: [],
        usernames: [],
        anonymous_research_codes: [],
        conversation_ids: [],
        models: [],
        phases: [],
        modes: [],
    });

    const pageCount = Math.max(1, Math.ceil(total / limit));

    useEffect(() => {
        if (!selectedSession) return;
        const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
        const previousOverflow = document.body.style.overflow;
        const background = Array.from(document.body.children)
            .filter((element): element is HTMLElement => element instanceof HTMLElement && element !== overlayRef.current)
            .map((element) => ({ element, inert: element.inert }));
        background.forEach(({ element }) => { element.inert = true; });
        document.body.style.overflow = 'hidden';
        closeRef.current?.focus({ preventScroll: true });

        const onKeyDown = (event: KeyboardEvent) => {
            if (event.key === 'Escape') {
                event.preventDefault();
                setSelectedSession(null);
            }
            if (event.key !== 'Tab') return;
            const focusable = Array.from(dialogRef.current?.querySelectorAll<HTMLElement>(
                'button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), summary, [tabindex="0"]',
            ) || []).filter((element) => element.checkVisibility());
            const first = focusable[0];
            const last = focusable[focusable.length - 1];
            if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last?.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first?.focus();
            }
        };
        document.addEventListener('keydown', onKeyDown);
        return () => {
            document.removeEventListener('keydown', onKeyDown);
            document.body.style.overflow = previousOverflow;
            background.forEach(({ element, inert }) => { element.inert = inert; });
            if (trigger?.isConnected) trigger.focus({ preventScroll: true });
        };
    }, [selectedSession]);

    const setFilter = (key: keyof typeof filters, value: string) => {
        setPage(0);
        setFilters((current) => ({ ...current, [key]: value }));
    };

    const setMultiFilter = (key: keyof typeof filters, values: string[]) => {
        setFilter(key, values.join(','));
    };

    const usernameSelected = useMemo(
        () => (filters.username ? filters.username.split(',').filter(Boolean) : []),
        [filters.username],
    );
    const anonCodeSelected = useMemo(
        () => (filters.anonymous_research_code ? filters.anonymous_research_code.split(',').filter(Boolean) : []),
        [filters.anonymous_research_code],
    );
    const conversationSelected = useMemo(
        () => (filters.conversation_id ? filters.conversation_id.split(',').filter(Boolean) : []),
        [filters.conversation_id],
    );
    const actionSelected = useMemo(
        () => (filters.action ? filters.action.split(',').filter(Boolean) : []),
        [filters.action],
    );
    const providerSelected = useMemo(
        () => (filters.provider ? filters.provider.split(',').filter(Boolean) : []),
        [filters.provider],
    );
    const questionnaireSelected = useMemo(
        () => (filters.questionnaire_type ? filters.questionnaire_type.split(',').filter(Boolean) : []),
        [filters.questionnaire_type],
    );
    const modelSelected = useMemo(
        () => (filters.model ? filters.model.split(',').filter(Boolean) : []),
        [filters.model],
    );
    const phaseSelected = useMemo(
        () => (filters.phase ? filters.phase.split(',').filter(Boolean) : []),
        [filters.phase],
    );
    const modeSelected = useMemo(
        () => (filters.mode ? filters.mode.split(',').filter(Boolean) : []),
        [filters.mode],
    );

    const buildParams = useCallback((withPaging: boolean) => {
        const params = new URLSearchParams();
        Object.entries(filters).forEach(([key, value]) => {
            if (!value.trim()) return;
            if (key === 'from_date') params.set(key, `${value}T00:00:00`);
            else if (key === 'to_date') params.set(key, `${value}T23:59:59`);
            else params.set(key, value.trim());
        });
        params.set('sort', sort);
        if (withPaging) {
            params.set('skip', String(page * limit));
            params.set('limit', String(limit));
        }
        return params;
    }, [filters, limit, page, sort]);

    const handleAuthError = useCallback((res: Response) => {
        if (res.status === 401 || res.status === 403) {
            window.location.href = '/';
            return true;
        }
        return false;
    }, []);

    const requestLogs = useCallback(async () => {
        const params = buildParams(true);
        const countParams = buildParams(false);
        const [logsRes, countRes] = await Promise.all([
            fetch(`/api/admin/logs?${params.toString()}`),
            fetch(`/api/admin/logs/count?${countParams.toString()}`),
        ]);
        if (handleAuthError(logsRes) || handleAuthError(countRes)) return null;
        if (!logsRes.ok || !countRes.ok) throw new Error('logs fetch failed');
        const [logData, countData] = await Promise.all([logsRes.json(), countRes.json()]);
        return { logData, totalCount: Number(countData.count || 0) };
    }, [buildParams, handleAuthError]);

    const fetchLogs = useCallback(async () => {
        setLoading(true);
        try {
            const data = await requestLogs();
            if (!data) return;
            setLogs(data.logData);
            setTotal(data.totalCount);
        } catch (error) {
            console.error('Failed to fetch logs', error);
        } finally {
            setLoading(false);
        }
    }, [requestLogs]);

    const requestOptions = useCallback(async () => {
        const res = await fetch('/api/admin/logs/options');
        if (handleAuthError(res)) return null;
        if (!res.ok) throw new Error('options fetch failed');
        const data = await res.json();
        return {
            actions: Array.isArray(data?.actions) ? data.actions : [],
            providers: Array.isArray(data?.providers) ? data.providers : [],
            questionnaire_types: Array.isArray(data?.questionnaire_types) ? data.questionnaire_types : [],
            usernames: Array.isArray(data?.usernames) ? data.usernames : [],
            anonymous_research_codes: Array.isArray(data?.anonymous_research_codes) ? data.anonymous_research_codes : [],
            conversation_ids: Array.isArray(data?.conversation_ids) ? data.conversation_ids : [],
            models: Array.isArray(data?.models) ? data.models : [],
            phases: Array.isArray(data?.phases) ? data.phases : [],
            modes: Array.isArray(data?.modes) ? data.modes : [],
        };
    }, [handleAuthError]);

    const requestStats = useCallback(async () => {
        const params = buildParams(false);
        const res = await fetch(`/api/admin/logs/stats?${params.toString()}`);
        if (handleAuthError(res)) return null;
        if (!res.ok) throw new Error('stats fetch failed');
        return await res.json();
    }, [buildParams, handleAuthError]);

    const fetchStats = useCallback(async () => {
        setStatsLoading(true);
        try {
            const data = await requestStats();
            if (data) setStats(data);
        } catch (error) {
            console.error('Failed to fetch log stats', error);
        } finally {
            setStatsLoading(false);
        }
    }, [requestStats]);

    const requestHygiene = useCallback(async () => {
        const [retentionRes, piiRes] = await Promise.all([
            fetch('/api/admin/logs/retention-status'),
            fetch('/api/admin/logs/pii-report'),
        ]);
        if (handleAuthError(retentionRes) || handleAuthError(piiRes)) return null;
        if (!retentionRes.ok || !piiRes.ok) throw new Error('hygiene fetch failed');
        const [retentionData, piiData] = await Promise.all([retentionRes.json(), piiRes.json()]);
        return { retentionData, piiData };
    }, [handleAuthError]);

    const fetchHygiene = useCallback(async () => {
        setHygieneLoading(true);
        try {
            const data = await requestHygiene();
            if (!data) return;
            setRetention(data.retentionData);
            setPiiReport(data.piiData);
        } catch (error) {
            console.error('Failed to fetch data hygiene status', error);
        } finally {
            setHygieneLoading(false);
        }
    }, [requestHygiene]);

    const viewQueryKey = `${view}:${buildParams(true).toString()}`;
    const [shownViewQueryKey, setShownViewQueryKey] = useState(viewQueryKey);
    if (shownViewQueryKey !== viewQueryKey) {
        setShownViewQueryKey(viewQueryKey);
        if (view === 'logs') setLoading(true);
        if (view === 'stats') setStatsLoading(true);
        if (view === 'hygiene') setHygieneLoading(true);
    }

    useEffect(() => {
        let active = true;
        if (view === 'logs') {
            requestLogs()
                .then((data) => {
                    if (!active || !data) return;
                    setLogs(data.logData);
                    setTotal(data.totalCount);
                    setLoading(false);
                })
                .catch((error) => {
                    if (!active) return;
                    console.error('Failed to fetch logs', error);
                    setLoading(false);
                });
        } else if (view === 'stats') {
            requestStats()
                .then((data) => {
                    if (!active) return;
                    if (data) setStats(data);
                    setStatsLoading(false);
                })
                .catch((error) => {
                    if (!active) return;
                    console.error('Failed to fetch log stats', error);
                    setStatsLoading(false);
                });
        } else if (view === 'hygiene') {
            requestHygiene()
                .then((data) => {
                    if (!active || !data) return;
                    setRetention(data.retentionData);
                    setPiiReport(data.piiData);
                    setHygieneLoading(false);
                })
                .catch((error) => {
                    if (!active) return;
                    console.error('Failed to fetch data hygiene status', error);
                    setHygieneLoading(false);
                });
        }
        return () => { active = false; };
    }, [requestHygiene, requestLogs, requestStats, view]);

    useEffect(() => {
        let active = true;
        requestOptions()
            .then((data) => { if (active && data) setOptions(data); })
            .catch((error) => { if (active) console.error('Failed to fetch log filter options', error); });
        return () => { active = false; };
    }, [requestOptions]);

    useEffect(() => {
        if (!autoRefresh) return;
        const id = window.setInterval(() => {
            if (view === 'logs') void fetchLogs();
            if (view === 'stats') void fetchStats();
            if (view === 'hygiene') void fetchHygiene();
        }, 30000);
        return () => window.clearInterval(id);
    }, [autoRefresh, fetchHygiene, fetchLogs, fetchStats, view]);

    const openSession = async (sessionId: string) => {
        setSelectedSession(sessionId);
        setConfirming(null);
        setSelectedSessionKind('session');
        setSessionLogs([]);
        setSessionLoading(true);
        try {
            const res = await fetch(`/api/admin/logs/session/${encodeURIComponent(sessionId)}`);
            if (handleAuthError(res)) return;
            if (!res.ok) throw new Error('session fetch failed');
            setSessionLogs(await res.json());
        } catch (error) {
            console.error('Failed to fetch session logs', error);
        } finally {
            setSessionLoading(false);
        }
    };

    const openConversation = async (conversationId: string) => {
        setSelectedSession(conversationId);
        setConfirming(null);
        setSelectedSessionKind('conversation');
        setSessionLogs([]);
        setSessionLoading(true);
        try {
            const res = await fetch(`/api/admin/logs/conversation/${encodeURIComponent(conversationId)}`);
            if (handleAuthError(res)) return;
            if (!res.ok) throw new Error('conversation fetch failed');
            setSessionLogs(await res.json());
        } catch (error) {
            console.error('Failed to fetch conversation logs', error);
        } finally {
            setSessionLoading(false);
        }
    };

    const deleteSelectedSession = async () => {
        if (!selectedSession) return;
        setConfirming(null);
        const res = await fetch(`/api/admin/logs/session/${encodeURIComponent(selectedSession)}?confirm=true`, { method: 'DELETE' });
        if (handleAuthError(res)) return;
        setSelectedSession(null);
        setSessionLogs([]);
        await fetchLogs();
    };

    const exportLogs = (formatName: 'csv' | 'json') => {
        const params = buildParams(false);
        params.set('format', formatName);
        window.location.href = `/api/admin/logs/export?${params.toString()}`;
    };

    const runRetention = async () => {
        setConfirming(null);
        setHygieneLoading(true);
        try {
            const res = await fetch('/api/admin/logs/retention-run?confirm=true', { method: 'POST' });
            if (handleAuthError(res)) return;
            const data = await res.json();
            setHygieneMessage(t('admin.logs.retentionDone').replace('{n}', String(data.deleted || 0)));
            await fetchHygiene();
        } catch (error) {
            console.error('Failed to run retention', error);
        } finally {
            setHygieneLoading(false);
        }
    };

    const resetFilters = () => {
        setPage(0);
        setFilters({
            q: '',
            action: '',
            provider: '',
            questionnaire_type: '',
            username: '',
            anonymous_research_code: '',
            conversation_id: '',
            from_date: '',
            to_date: '',
            model: '',
            paid_only: '',
            cost_min: '',
            cost_max: '',
            feedback: '',
            phase: '',
            mode: '',
            has_pii: '',
        });
    };

    const renderFeedback = (value: boolean | null | undefined) => {
        if (value === true) return <ThumbsUp className="h-4 w-4 text-success" aria-label={t('admin.logs.feedbackPositive')} />;
        if (value === false) return <ThumbsDown className="h-4 w-4 text-danger" aria-label={t('admin.logs.feedbackNegative')} />;
        return <span className="text-xs text-ink-muted">-</span>;
    };

    const filterSummary = useMemo(() => {
        const active = Object.values(filters).filter((value) => value.trim()).length;
        return active ? t('admin.logs.activeFilters').replace('{n}', String(active)) : t('admin.logs.noFilters');
    }, [filters, t]);

    const actionOptions = useMemo(() => {
        const values = options.actions.length ? options.actions : DEFAULT_ACTIONS;
        return Array.from(new Set(values)).sort();
    }, [options.actions]);

    const providerOptions = useMemo(() => {
        const values = options.providers.length ? options.providers : DEFAULT_PROVIDERS;
        return Array.from(new Set(values)).sort();
    }, [options.providers]);

    const questionnaireOptions = useMemo(() => {
        const values = options.questionnaire_types.length ? options.questionnaire_types : DEFAULT_QUESTIONNAIRES;
        return Array.from(new Set(values)).sort();
    }, [options.questionnaire_types]);

    const modelOptions = useMemo(() => Array.from(new Set(options.models)).sort(), [options.models]);
    const phaseOptions = useMemo(() => Array.from(new Set(options.phases)).sort(), [options.phases]);
    const modeOptions = useMemo(() => Array.from(new Set(options.modes)).sort(), [options.modes]);

    const renderLogPreview = (log: LogEntry) => {
        const details = asObject(log.details);
        const userText = firstText(details, ['user_input', 'effective_user_input', 'question']);
        const botText = firstText(details, ['bot_response', 'answer']);
        const preview = userText || botText || textValue(details.error) || JSON.stringify(details);
        return preview || '-';
    };

    const logConversationId = (log: LogEntry): string => {
        const details = asObject(log.details);
        return log.conversation_id || textValue(details.conversation_id) || log.session_id;
    };

    const detailBlock = (label: string, text: string, key?: string) => (
        <div key={key} className="rounded-control border border-line bg-surface-sunken p-4">
            <div className="mb-1 text-xs font-semibold text-ink-muted">{label}</div>
            <LogMarkdown text={text} />
        </div>
    );

    // Espande in modo leggibile qualsiasi valore annidato (oggetti/array) invece
    // di scaricarne il JSON grezzo: le stringhe mantengono i loro a-capo reali e
    // il markdown viene renderizzato. Evita virgolette, graffe e '\n' di escape.
    const renderDetailValue = (label: string, value: unknown, keyId: string): ReactNode => {
        if (value === null || value === undefined) return null;
        if (typeof value === 'string') {
            return value.trim() ? detailBlock(label, value, keyId) : null;
        }
        if (typeof value === 'number' || typeof value === 'boolean') {
            return detailBlock(label, String(value), keyId);
        }
        if (Array.isArray(value)) {
            if (value.length === 0) return null;
            const allScalar = value.every((item) => item === null || typeof item !== 'object');
            if (allScalar) {
                const text = value.map(textValue).filter((s) => s.trim()).join('\n');
                return text ? detailBlock(label, text, keyId) : null;
            }
            const items = value
                .map((item, i) => renderDetailValue(`#${i + 1}`, item, `${keyId}.${i}`))
                .filter(Boolean);
            return items.length ? (
                <div key={keyId} className="rounded-control border border-line bg-surface-sunken p-4">
                    <div className="mb-2 text-xs font-semibold text-ink-muted">{label}</div>
                    <div className="space-y-2 border-l-2 border-line pl-4">{items}</div>
                </div>
            ) : null;
        }
        const entries = Object.entries(value as Record<string, unknown>)
            .map(([k, v]) => renderDetailValue(k, v, `${keyId}.${k}`))
            .filter(Boolean);
        return entries.length ? (
            <div key={keyId} className="rounded-control border border-line bg-surface-sunken p-4">
                <div className="mb-2 text-xs font-semibold text-ink-muted">{label}</div>
                <div className="space-y-2 border-l-2 border-line pl-4">{entries}</div>
            </div>
        ) : null;
    };

    const renderTechnicalDetail = (log: LogEntry) => {
        const details = asObject(log.details);
        const userInput = firstText(details, ['user_input', 'question']);
        const effective = textValue(details.effective_user_input);
        const systemPrompt = textValue(details.system_prompt);
        const usage = (details.usage && typeof details.usage === 'object') ? details.usage as Record<string, unknown> : {};
        const sources = Array.isArray(details.sources) ? details.sources as string[] : [];
        const conversationId = logConversationId(log);
        const chips: { k: string; v: string }[] = [
            { k: t('admin.logs.username'), v: log.username || '-' },
            { k: t('admin.logs.anonCode'), v: log.anonymous_research_code || textValue(details.anonymous_research_code) || '-' },
            { k: t('admin.logs.action'), v: log.action },
            { k: t('admin.logs.conversationId'), v: conversationId || '-' },
            { k: t('admin.logs.sessionId'), v: log.session_id || '-' },
            { k: t('admin.logs.provider'), v: log.provider || textValue(details.provider) || '-' },
            { k: t('admin.logs.model'), v: log.model_name || textValue(details.model) || '-' },
            { k: t('admin.logs.questionnaire'), v: log.questionnaire_type || '-' },
            { k: t('admin.logs.phase'), v: log.phase || textValue(details.phase) || '-' },
            { k: t('admin.logs.mode'), v: log.mode || textValue(details.mode) || '-' },
            { k: t('admin.logs.cost'), v: typeof log.cost_usd === 'number' ? `$${log.cost_usd.toFixed(6)}` : textValue(details.cost_usd) || textValue(details.estimated_cost_usd) || '-' },
        ];
        const tokIn = textValue(usage.prompt_tokens) || textValue(usage.input_tokens);
        const tokOut = textValue(usage.completion_tokens) || textValue(usage.output_tokens);
        if (tokIn || tokOut) chips.push({ k: 'tok in/out', v: `${tokIn || '0'} / ${tokOut || '0'}` });
        const quality = textValue(details.quality);
        if (quality) chips.push({ k: t('admin.logs.d.quality'), v: quality });

        // Any remaining detail keys not already surfaced above — keeps the human
        // view complete relative to the raw JSON instead of silently dropping fields.
        const consumed = new Set([
            'user_input', 'question', 'effective_user_input', 'system_prompt',
            'bot_response', 'answer', 'error', 'usage', 'sources',
            'provider', 'model', 'phase', 'mode', 'quality',
            'cost_usd', 'estimated_cost_usd', 'model_name', 'anonymous_research_code',
            'conversation_id', 'session_id',
        ]);
        const otherNodes = Object.entries(details)
            .filter(([key]) => !consumed.has(key))
            .map(([key, value]) => renderDetailValue(key, value, key))
            .filter(Boolean);

        return (
            <details className="min-w-0 rounded-control border border-line bg-surface p-4">
                <summary className="cursor-pointer text-sm font-semibold text-ink-muted">{t('admin.logs.d.meta')}</summary>
                <div className="mt-4 space-y-4">
                    <div className="flex flex-wrap gap-2">
                        {chips.map((c) => (
                            <span key={c.k} className="min-w-0 break-words rounded-control bg-surface-raised px-2 py-1 text-xs text-ink-muted">
                                <span className="font-semibold text-ink-muted">{c.k}:</span> {c.v}
                            </span>
                        ))}
                    </div>
                    {effective && effective !== userInput && detailBlock(t('admin.logs.d.effectiveInput'), effective)}
                    {systemPrompt && detailBlock(t('admin.logs.d.systemPrompt'), systemPrompt)}
                    {sources.length > 0 && detailBlock(t('admin.logs.d.sources'), sources.join('\n'))}
                    {otherNodes}
                    <details>
                        <summary className="cursor-pointer text-sm font-semibold text-ink-muted">{t('admin.logs.viewJson')}</summary>
                        <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-control border border-line bg-surface-sunken p-4 text-xs text-ink">{JSON.stringify(details, null, 2)}</pre>
                    </details>
                </div>
            </details>
        );
    };

    const renderHumanDetail = (log: LogEntry) => {
        const details = asObject(log.details);
        const userInput = firstText(details, ['user_input', 'question']);
        const botResponse = firstText(details, ['bot_response', 'answer']);
        const error = textValue(details.error);
        return (
            <div className="min-w-0 space-y-4">
                {userInput && detailBlock(t('admin.logs.d.userInput'), userInput)}
                {botResponse && detailBlock(t('admin.logs.d.botResponse'), botResponse)}
                {error && detailBlock(t('admin.logs.d.error'), error)}
                {!userInput && !botResponse && !error && <p className="text-sm text-ink-muted">{t('admin.logs.d.empty')}</p>}
                {renderTechnicalDetail(log)}
                <Button type="button" variant="secondary" onClick={() => void openSession(log.session_id)}>
                    {t('admin.logs.openSession')}
                </Button>
            </div>
        );
    };

    const renderBreakdown = (title: string, data: Record<string, number> | undefined) => {
        const rows = Object.entries(data || {}).sort((a, b) => b[1] - a[1]).slice(0, 8);
        const max = Math.max(1, ...rows.map(([, count]) => count));
        return (
            <div className="rounded-card border border-line bg-surface p-4">
                <h4 className="text-sm font-semibold text-ink">{title}</h4>
                <div className="mt-4 space-y-2">
                    {rows.map(([key, count]) => (
                        <div key={key} className="grid grid-cols-[minmax(120px,1fr)_3fr_48px] items-center gap-4 text-xs">
                            <span className="truncate text-ink-muted">{key}</span>
                            <span className="h-2 rounded-full bg-surface-raised">
                                <span
                                    className="block h-2 rounded-full bg-info"
                                    style={{ width: `${Math.max(6, (count / max) * 100)}%` }}
                                />
                            </span>
                            <span className="text-right font-mono text-ink-muted">{count}</span>
                        </div>
                    ))}
                    {rows.length === 0 && <p className="text-sm text-ink-muted">{t('admin.logs.empty')}</p>}
                </div>
            </div>
        );
    };

    return (
        <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <h3 className="text-lg font-semibold text-ink">{t('admin.logs.title')}</h3>
                    <p className="text-sm text-ink-muted">{filterSummary}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                    <button
                        type="button"
                        onClick={() => setView('logs')}
                        className={`min-h-control inline-flex items-center gap-2 rounded-control border px-4 py-2 text-sm font-semibold ${view === 'logs' ? 'border-info-line bg-info-soft text-info' : 'border-line bg-surface text-ink-muted hover:bg-surface-sunken'}`}
                    >
                        <MessageSquare className="h-4 w-4" />
                        {t('admin.logs.tabLogs')}
                    </button>
                    <button
                        type="button"
                        onClick={() => setView('stats')}
                        className={`min-h-control inline-flex items-center gap-2 rounded-control border px-4 py-2 text-sm font-semibold ${view === 'stats' ? 'border-info-line bg-info-soft text-info' : 'border-line bg-surface text-ink-muted hover:bg-surface-sunken'}`}
                    >
                        <BarChart3 className="h-4 w-4" />
                        {t('admin.logs.tabStats')}
                    </button>
                    <button
                        type="button"
                        onClick={() => setView('hygiene')}
                        className={`min-h-control inline-flex items-center gap-2 rounded-control border px-4 py-2 text-sm font-semibold ${view === 'hygiene' ? 'border-info-line bg-info-soft text-info' : 'border-line bg-surface text-ink-muted hover:bg-surface-sunken'}`}
                    >
                        <ShieldCheck className="h-4 w-4" />
                        {t('admin.logs.tabHygiene')}
                    </button>
                    <Button variant="secondary"
                        type="button"
                        onClick={() => view === 'logs' ? void fetchLogs() : view === 'stats' ? void fetchStats() : void fetchHygiene()}
                    >
                        <RefreshCw className={`h-4 w-4 ${loading || statsLoading || hygieneLoading ? SPIN : ''}`} />
                        {t('admin.logs.refresh')}
                    </Button>
                </div>
            </div>

            <div className="rounded-card border border-line bg-surface p-4">
                <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
                    <label className="relative block">
                        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" />
                        <input
                            value={filters.q}
                            onChange={(event) => setFilter('q', event.target.value)}
                            placeholder={t('admin.logs.search')}
                            className="h-control w-full rounded-control border border-line bg-surface pl-8 pr-4 text-sm text-ink-body focus:border-brand focus:ring-2 focus:ring-brand-soft"
                        />
                    </label>
                    <MultiSelectFilter
                        label={t('admin.logs.allActions')}
                        options={actionOptions}
                        selected={actionSelected}
                        onChange={(values) => setMultiFilter('action', values)}
                        searchPlaceholder={t('admin.logs.multiSelectSearch')}
                        selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                        clearLabel={t('admin.logs.multiSelectClear')}
                        emptyLabel={t('admin.logs.multiSelectEmpty')}
                    />
                    <MultiSelectFilter
                        label={t('admin.logs.allProviders')}
                        options={providerOptions}
                        selected={providerSelected}
                        onChange={(values) => setMultiFilter('provider', values)}
                        searchPlaceholder={t('admin.logs.multiSelectSearch')}
                        selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                        clearLabel={t('admin.logs.multiSelectClear')}
                        emptyLabel={t('admin.logs.multiSelectEmpty')}
                    />
                    <MultiSelectFilter
                        label={t('admin.logs.allQuestionnaires')}
                        options={questionnaireOptions}
                        selected={questionnaireSelected}
                        onChange={(values) => setMultiFilter('questionnaire_type', values)}
                        searchPlaceholder={t('admin.logs.multiSelectSearch')}
                        selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                        clearLabel={t('admin.logs.multiSelectClear')}
                        emptyLabel={t('admin.logs.multiSelectEmpty')}
                    />
                    <MultiSelectFilter
                        label={t('admin.logs.allUsernames')}
                        options={options.usernames}
                        selected={usernameSelected}
                        onChange={(values) => setMultiFilter('username', values)}
                        searchPlaceholder={t('admin.logs.multiSelectSearch')}
                        selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                        clearLabel={t('admin.logs.multiSelectClear')}
                        emptyLabel={t('admin.logs.multiSelectEmpty')}
                    />
                    <MultiSelectFilter
                        label={t('admin.logs.allAnonCodes')}
                        options={options.anonymous_research_codes}
                        selected={anonCodeSelected}
                        onChange={(values) => setMultiFilter('anonymous_research_code', values)}
                        searchPlaceholder={t('admin.logs.multiSelectSearch')}
                        selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                        clearLabel={t('admin.logs.multiSelectClear')}
                        emptyLabel={t('admin.logs.multiSelectEmpty')}
                    />
                    <div className="grid grid-cols-2 gap-2">
                        <input type="date" value={filters.from_date} onChange={(event) => setFilter('from_date', event.target.value)} className="h-control min-w-0 rounded-control border border-line bg-surface px-2 text-sm text-ink-body focus:border-brand" />
                        <input type="date" value={filters.to_date} onChange={(event) => setFilter('to_date', event.target.value)} className="h-control min-w-0 rounded-control border border-line bg-surface px-2 text-sm text-ink-body focus:border-brand" />
                    </div>
                    <Button variant="secondary"
                        type="button"
                        onClick={resetFilters}
                    >
                        <Filter className="h-4 w-4" />
                        {t('admin.logs.reset')}
                    </Button>
                </div>
                <button
                    type="button"
                    onClick={() => setShowAdvanced((v) => !v)}
                    className="min-h-control mt-4 inline-flex items-center gap-2 text-sm font-semibold text-ink-muted hover:text-ink"
                >
                    <SlidersHorizontal className="h-4 w-4" />
                    {t('admin.logs.moreFilters')}
                </button>
                {showAdvanced && (
                    <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                        <MultiSelectFilter
                            label={t('admin.logs.allConversations')}
                            options={options.conversation_ids}
                            selected={conversationSelected}
                            onChange={(values) => setMultiFilter('conversation_id', values)}
                            searchPlaceholder={t('admin.logs.multiSelectSearch')}
                            selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                            clearLabel={t('admin.logs.multiSelectClear')}
                            emptyLabel={t('admin.logs.multiSelectEmpty')}
                        />
                        <MultiSelectFilter
                            label={t('admin.logs.allModels')}
                            options={modelOptions}
                            selected={modelSelected}
                            onChange={(values) => setMultiFilter('model', values)}
                            searchPlaceholder={t('admin.logs.multiSelectSearch')}
                            selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                            clearLabel={t('admin.logs.multiSelectClear')}
                            emptyLabel={t('admin.logs.multiSelectEmpty')}
                        />
                        <MultiSelectFilter
                            label={t('admin.logs.allPhases')}
                            options={phaseOptions}
                            selected={phaseSelected}
                            onChange={(values) => setMultiFilter('phase', values)}
                            searchPlaceholder={t('admin.logs.multiSelectSearch')}
                            selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                            clearLabel={t('admin.logs.multiSelectClear')}
                            emptyLabel={t('admin.logs.multiSelectEmpty')}
                        />
                        <MultiSelectFilter
                            label={t('admin.logs.allModes')}
                            options={modeOptions}
                            selected={modeSelected}
                            onChange={(values) => setMultiFilter('mode', values)}
                            searchPlaceholder={t('admin.logs.multiSelectSearch')}
                            selectedLabel={(n) => t('admin.logs.multiSelectSelected').replace('{n}', String(n))}
                            clearLabel={t('admin.logs.multiSelectClear')}
                            emptyLabel={t('admin.logs.multiSelectEmpty')}
                        />
                        <select value={filters.feedback} onChange={(event) => setFilter('feedback', event.target.value)} className="h-control rounded-control border border-line bg-surface px-4 text-sm text-ink-body focus:border-brand">
                            <option value="">{t('admin.logs.feedbackAll')}</option>
                            <option value="helpful">{t('admin.logs.feedbackHelpful')}</option>
                            <option value="not_helpful">{t('admin.logs.feedbackNotHelpful')}</option>
                            <option value="unrated">{t('admin.logs.feedbackUnrated')}</option>
                        </select>
                        <input
                            type="number"
                            step="0.0001"
                            min="0"
                            value={filters.cost_min}
                            onChange={(event) => setFilter('cost_min', event.target.value)}
                            placeholder={t('admin.logs.costMin')}
                            className="h-control rounded-control border border-line bg-surface px-4 text-sm text-ink-body focus:border-brand"
                        />
                        <input
                            type="number"
                            step="0.0001"
                            min="0"
                            value={filters.cost_max}
                            onChange={(event) => setFilter('cost_max', event.target.value)}
                            placeholder={t('admin.logs.costMax')}
                            className="h-control rounded-control border border-line bg-surface px-4 text-sm text-ink-body focus:border-brand"
                        />
                        <label className="inline-flex h-10 items-center gap-2 rounded-control border border-line bg-surface px-4 text-sm text-ink-muted">
                            <input
                                type="checkbox"
                                checked={filters.paid_only === 'true'}
                                onChange={(event) => setFilter('paid_only', event.target.checked ? 'true' : '')}
                                className="h-4 w-4"
                            />
                            {t('admin.logs.paidOnly')}
                        </label>
                        <label className="inline-flex h-10 items-center gap-2 rounded-control border border-line bg-surface px-4 text-sm text-ink-muted">
                            <input
                                type="checkbox"
                                checked={filters.has_pii === 'true'}
                                onChange={(event) => setFilter('has_pii', event.target.checked ? 'true' : '')}
                                className="h-4 w-4"
                            />
                            {t('admin.logs.hasPii')}
                        </label>
                    </div>
                )}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-t border-line pt-4">
                    <label className="inline-flex items-center gap-2 text-sm text-ink-muted">
                        <input
                            type="checkbox"
                            checked={autoRefresh}
                            onChange={(event) => setAutoRefresh(event.target.checked)}
                            className="h-4 w-4 rounded-control border-line-strong text-info focus:ring-focus"
                        />
                        {t('admin.logs.autoRefresh')}
                    </label>
                    <div className="flex flex-wrap items-center gap-2">
                        <Button variant="secondary" type="button" onClick={() => exportLogs('csv')}>
                            <Download className="h-4 w-4" />
                            CSV
                        </Button>
                        <Button variant="secondary" type="button" onClick={() => exportLogs('json')}>
                            <FileJson className="h-4 w-4" />
                            JSON
                        </Button>
                    </div>
                </div>
            </div>

            {view === 'logs' && (
                <div className="rounded-card border border-line bg-surface shadow-card">
                    <div className="flex flex-wrap items-center justify-between gap-4 border-b border-line px-4 py-4 text-sm text-ink-muted">
                        <span>{t('admin.logs.totalCount').replace('{n}', String(total))}</span>
                        <div className="flex min-w-0 flex-wrap items-center gap-2">
                            <span className="text-xs text-ink-muted">{t('admin.logs.sortOrder')}:</span>
                            <select
                                value={sort}
                                onChange={(event) => { setSort(event.target.value as 'desc' | 'asc'); setPage(0); }}
                                className="h-control rounded-control border border-line bg-surface px-2 text-sm text-ink-body focus:border-brand"
                            >
                                <option value="desc">{t('admin.logs.sortDesc')}</option>
                                <option value="asc">{t('admin.logs.sortAsc')}</option>
                            </select>
                            <span className="mx-1 h-4 w-px bg-line"></span>
                            <select value={limit} onChange={(event) => { setLimit(Number(event.target.value)); setPage(0); }} className="h-control rounded-control border border-line bg-surface px-2 text-sm">
                                {[25, 50, 100, 200].map((value) => <option key={value} value={value}>{value}</option>)}
                            </select>
                            <button type="button" disabled={page === 0} onClick={() => setPage((value) => Math.max(0, value - 1))} className="inline-flex min-h-control min-w-control items-center justify-center rounded-control border border-line text-ink-muted disabled:opacity-40">
                                <ChevronLeft className="h-4 w-4" />
                            </button>
                            <span className="min-w-20 text-center text-xs text-ink-muted">{page + 1} / {pageCount}</span>
                            <button type="button" disabled={page + 1 >= pageCount} onClick={() => setPage((value) => value + 1)} className="inline-flex h-9 w-9 items-center justify-center rounded-control border border-line text-ink-muted disabled:opacity-40">
                                <ChevronRight className="h-4 w-4" />
                            </button>
                        </div>
                    </div>
                    <ul className="divide-y divide-line" aria-label={t('admin.logs.title')}>
                        {logs.map((log) => {
                            const details = asObject(log.details);
                            const conversationId = logConversationId(log);
                            const anon = log.anonymous_research_code || textValue(details.anonymous_research_code) || '-';
                            const expanded = expandedLog === log.id;
                            return (
                                <li key={log.id} className="min-w-0 p-4">
                                    <article className="min-w-0 space-y-4">
                                        <div className="grid min-w-0 gap-4 lg:grid-cols-[8.5rem_12rem_minmax(0,1fr)_auto] lg:items-start lg:gap-4">
                                            <div className="flex flex-wrap items-center gap-2 text-sm text-ink-muted lg:block">
                                                <time dateTime={log.timestamp}>{formatDate(log.timestamp)}</time>
                                                <span className="inline-flex items-center gap-1 lg:mt-2 lg:flex">{renderFeedback(log.helpful)}</span>
                                                {log.action === 'chat_error' && <span className="text-danger">{t('admin.logs.d.error')}</span>}
                                            </div>
                                            <div className="min-w-0 space-y-1 break-words text-sm">
                                                <p className="font-semibold text-ink">{log.username || anon}</p>
                                                <p className="text-ink-muted">{log.questionnaire_type || '-'}{log.phase || log.mode ? ` · ${log.phase || log.mode}` : ''}</p>
                                            </div>
                                            <p className="line-clamp-3 min-w-0 break-words text-sm leading-relaxed text-ink-body">{renderLogPreview(log)}</p>
                                            <div className="flex flex-wrap gap-2 lg:flex-col">
                                                <Button type="button" onClick={() => void openConversation(conversationId)}>
                                                    <MessageSquare className="h-4 w-4 shrink-0" />
                                                    {t('admin.logs.openConversation')}
                                                </Button>
                                                <Button
                                                    type="button"
                                                    variant="ghost"
                                                    aria-expanded={expanded}
                                                    aria-controls={`log-detail-${log.id}`}
                                                    onClick={() => setExpandedLog(expanded ? null : log.id)}
                                                >
                                                    {t('admin.logs.details')}
                                                    <ChevronDown className={`h-4 w-4 ${expanded ? 'rotate-180' : ''}`} />
                                                </Button>
                                            </div>
                                        </div>
                                        {expanded && (
                                            <div id={`log-detail-${log.id}`} className="min-w-0 rounded-card border border-line bg-surface-sunken p-4 sm:p-4">
                                                <div className="mb-4 inline-flex rounded-control border border-line p-1">
                                                    <Button type="button" variant={detailView === 'human' ? 'primary' : 'ghost'} onClick={() => setDetailView('human')}>{t('admin.logs.viewHuman')}</Button>
                                                    <Button type="button" variant={detailView === 'json' ? 'primary' : 'ghost'} onClick={() => setDetailView('json')}>{t('admin.logs.viewJson')}</Button>
                                                </div>
                                                {detailView === 'human' ? renderHumanDetail(log) : (
                                                    <pre className="max-h-[28rem] overflow-auto whitespace-pre-wrap break-words rounded-control border border-line bg-surface-sunken p-4 text-xs text-ink">{JSON.stringify(details, null, 2)}</pre>
                                                )}
                                            </div>
                                        )}
                                    </article>
                                </li>
                            );
                        })}
                        {logs.length === 0 && !loading && <li className="px-4 py-10 text-center text-ink-muted">{t('admin.logs.empty')}</li>}
                        {loading && <li role="status" className="flex items-center justify-center gap-2 px-4 py-10 text-ink-muted"><Spinner className="h-5 w-5" />{t('common.loading')}</li>}
                    </ul>
                </div>
            )}

            {view === 'stats' && (
                <div className="space-y-4">
                    {statsLoading && <div className="rounded-card border border-line bg-surface p-8 text-center text-ink-muted"><Spinner className="mx-auto h-5 w-5" /></div>}
                    {stats && !statsLoading && (
                        <>
                            <div className="grid gap-4 md:grid-cols-4">
                                <div className="rounded-card border border-line bg-surface p-4">
                                    <div className="text-xs text-ink-muted">{t('admin.logs.statsTurns')}</div>
                                    <div className="mt-2 text-2xl font-semibold text-ink">{stats.total}</div>
                                </div>
                                <div className="rounded-card border border-line bg-surface p-4">
                                    <div className="text-xs text-ink-muted">{t('admin.logs.statsSessions')}</div>
                                    <div className="mt-2 text-2xl font-semibold text-ink">{stats.distinct_sessions}</div>
                                </div>
                                <div className="rounded-card border border-line bg-surface p-4">
                                    <div className="text-xs text-ink-muted">{t('admin.logs.statsRated')}</div>
                                    <div className="mt-2 text-2xl font-semibold text-ink">{stats.feedback.rated}</div>
                                </div>
                                <div className="rounded-card border border-line bg-surface p-4">
                                    <div className="text-xs text-ink-muted">{t('admin.logs.statsPositive')}</div>
                                    <div className="mt-2 text-2xl font-semibold text-ink">{stats.positive_feedback_pct}%</div>
                                </div>
                            </div>
                            <div className="grid gap-4 lg:grid-cols-3">
                                {renderBreakdown(t('admin.logs.byAction'), stats.by_action)}
                                {renderBreakdown(t('admin.logs.byProvider'), stats.by_provider)}
                                {renderBreakdown(t('admin.logs.byQuestionnaire'), stats.by_questionnaire_type)}
                            </div>
                            <div className="rounded-card border border-line bg-surface p-4">
                                <h4 className="text-sm font-semibold text-ink">{t('admin.logs.turnsByDay')}</h4>
                                <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                                    {stats.turns_by_day.slice(-12).map((item) => (
                                        <div key={item.date} className="rounded-control border border-line p-4">
                                            <div className="text-xs text-ink-muted">{item.date.slice(0, 10)}</div>
                                            <div className="mt-1 text-lg font-semibold text-ink">{item.turns}</div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </>
                    )}
                </div>
            )}

            {view === 'hygiene' && (
                <div className="grid gap-4 lg:grid-cols-2">
                    <div className="rounded-card border border-line bg-surface p-4">
                        <div className="flex items-center justify-between gap-4">
                            <h4 className="text-sm font-semibold text-ink">{t('admin.logs.retention')}</h4>
                            {confirming === 'retention' ? (
                                <ConfirmInline
                                    question={t('admin.logs.retentionConfirm')}
                                    onConfirm={() => void runRetention()}
                                    onCancel={() => setConfirming(null)}
                                />
                            ) : (
                                <Button variant="secondary" type="button" onClick={() => setConfirming('retention')} className="border-danger-line text-danger hover:bg-danger-soft bg-danger-soft">
                                    <Trash2 className="h-4 w-4" />
                                    {t('admin.logs.runRetention')}
                                </Button>
                            )}
                        </div>
                        {hygieneLoading && <Spinner className="mt-6 h-5 w-5 text-ink-muted" />}
                        {retention && (
                            <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
                                <div><dt className="text-ink-muted">{t('admin.logs.retentionDays')}</dt><dd className="mt-1 font-semibold text-ink">{retention.retention_enabled ? retention.retention_days : t('admin.logs.disabled')}</dd></div>
                                <div><dt className="text-ink-muted">{t('admin.logs.purgeable')}</dt><dd className="mt-1 font-semibold text-ink">{retention.purgeable_logs}</dd></div>
                                <div><dt className="text-ink-muted">{t('admin.logs.totalLogs')}</dt><dd className="mt-1 font-semibold text-ink">{retention.total_logs}</dd></div>
                                <div><dt className="text-ink-muted">{t('admin.logs.oldest')}</dt><dd className="mt-1 font-semibold text-ink">{formatDate(retention.oldest_log_timestamp)}</dd></div>
                            </dl>
                        )}
                        {retention?.age_buckets && (
                            <div className="mt-4 space-y-2">
                                {Object.entries(retention.age_buckets).map(([key, value]) => (
                                    <div key={key} className="flex items-center justify-between rounded-control bg-surface-sunken px-4 py-2 text-sm">
                                        <span className="text-ink-muted">{key.replaceAll('_', ' ')}</span>
                                        <span className="font-mono text-ink-body">{value}</span>
                                    </div>
                                ))}
                            </div>
                        )}
                        {hygieneMessage && <p className="mt-4 text-sm text-success">{hygieneMessage}</p>}
                    </div>

                    <div className="rounded-card border border-line bg-surface p-4">
                        <h4 className="text-sm font-semibold text-ink">{t('admin.logs.piiReport')}</h4>
                        {piiReport && (
                            <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
                                <div><dt className="text-ink-muted">{t('admin.logs.redaction')}</dt><dd className="mt-1 font-semibold text-ink">{piiReport.redaction_enabled ? t('admin.logs.enabled') : t('admin.logs.disabled')}</dd></div>
                                <div><dt className="text-ink-muted">{t('admin.logs.scanned')}</dt><dd className="mt-1 font-semibold text-ink">{piiReport.scanned_logs}</dd></div>
                                <div><dt className="text-ink-muted">{t('admin.logs.suspect')}</dt><dd className="mt-1 font-semibold text-ink">{piiReport.suspect_logs}</dd></div>
                                <div><dt className="text-ink-muted">Email / Tel / CF</dt><dd className="mt-1 font-semibold text-ink">{piiReport.by_type.email || 0} / {piiReport.by_type.telefono || 0} / {piiReport.by_type.cf || 0}</dd></div>
                            </dl>
                        )}
                    </div>
                </div>
            )}

            {selectedSession && typeof document !== 'undefined' && createPortal(
                <div
                    ref={overlayRef}
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-900/40 p-2 sm:p-4"
                    onClick={(event) => { if (event.target === event.currentTarget) setSelectedSession(null); }}
                >
                    <div
                        ref={dialogRef}
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="log-conversation-title"
                        aria-describedby="log-conversation-id"
                        className="flex max-h-[calc(100dvh-1rem)] w-full max-w-4xl flex-col overflow-hidden rounded-card bg-surface shadow-modal sm:max-h-[90dvh]"
                    >
                        <div className="flex shrink-0 items-start justify-between gap-4 border-b border-line px-4 py-4">
                            <div className="min-w-0">
                                <h2 id="log-conversation-title" className="font-semibold text-ink">{selectedSessionKind === 'conversation' ? t('admin.logs.conversation') : t('admin.logs.session')}</h2>
                                <p id="log-conversation-id" className="break-all font-mono text-xs text-ink-muted">{selectedSession}</p>
                            </div>
                            <div className="flex shrink-0 items-center gap-2">
                                <button ref={closeRef} type="button" aria-label={t('common.close')} onClick={() => setSelectedSession(null)} className="inline-flex min-h-control min-w-control items-center justify-center rounded-control border border-line text-ink-muted hover:bg-surface-sunken">
                                    <X className="h-5 w-5" />
                                </button>
                            </div>
                        </div>
                        <div className="min-h-0 flex-1 space-y-6 overflow-y-auto overscroll-contain bg-surface-sunken p-4 sm:p-4" aria-busy={sessionLoading}>
                            {sessionLoading && <div role="status" className="flex items-center justify-center gap-2 text-ink-muted"><Spinner className="h-5 w-5" />{t('common.loading')}</div>}
                            {!sessionLoading && sessionLogs.map((log) => {
                                const details = asObject(log.details);
                                const userText = firstText(details, ['user_input', 'effective_user_input', 'question']);
                                // La conversazione si legge come in chat: i log scritti prima
                                // del filtro comune possono ancora avere segnali di controllo.
                                const botText = stripControlMarkers(firstText(details, ['bot_response', 'answer']));
                                const error = textValue(details.error);
                                return (
                                    <article key={log.id} className="min-w-0 space-y-4">
                                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
                                            <time dateTime={log.timestamp}>{formatDate(log.timestamp)}{log.questionnaire_type ? ` · ${log.questionnaire_type}` : ''}</time>
                                            <span className="inline-flex items-center gap-1">{renderFeedback(log.helpful)}</span>
                                        </div>
                                        {userText && (
                                            <div className="flex justify-end">
                                                <ChatBubble role="user" className="max-w-full sm:max-w-[85%]">
                                                    <p className="mb-1 text-xs font-semibold">{t('admin.logs.user')}</p>
                                                    <p className="whitespace-pre-wrap">{userText}</p>
                                                </ChatBubble>
                                            </div>
                                        )}
                                        {botText && (
                                            <ChatBubble role="assistant" className="w-full">
                                                <p className="mb-1 text-xs font-semibold text-ink-muted">{t('admin.logs.counselor')}</p>
                                                <LogMarkdown text={botText} />
                                            </ChatBubble>
                                        )}
                                        {error && detailBlock(t('admin.logs.d.error'), error)}
                                        {renderTechnicalDetail(log)}
                                    </article>
                                );
                            })}
                            {!sessionLoading && sessionLogs.length === 0 && <p className="text-center text-sm text-ink-muted">{t('admin.logs.empty')}</p>}
                        </div>
                        {selectedSessionKind === 'session' && (
                            <div className="shrink-0 border-t border-line px-4 py-4">
                                {confirming === 'session' ? (
                                    <ConfirmInline
                                        question={t('admin.logs.deleteConfirm')}
                                        onConfirm={() => void deleteSelectedSession()}
                                        onCancel={() => setConfirming(null)}
                                    />
                                ) : (
                                    <Button type="button" variant="danger" onClick={() => setConfirming('session')}>
                                        <Trash2 className="h-4 w-4" />
                                        {t('admin.logs.deleteSession')}
                                    </Button>
                                )}
                            </div>
                        )}
                    </div>
                </div>,
                document.body,
            )}
        </div>
    );
}
