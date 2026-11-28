// Configurazione pubblica letta all'AVVIO del server, non al build (F1-03):
// la stessa build standalone serve Docker, portabile e desktop, dove l'URL del
// tunnel cambia a ogni avvio. Il server la espone in /runtime-config.js, che
// il layout carica prima dell'idratazione; i valori assenti usano i default
// di createAuthUrls (installazione ai4educ).
export type AuthProvider = 'local' | 'institute' | 'ai4auth';

export interface RuntimeConfig {
    appUrl?: string;
    authBase?: string;
    portalUrl?: string;
    managerUrl?: string;
    projectId?: string;
    authProvider?: AuthProvider;
    publicOrigin?: string;
}

const ENV_KEYS: Record<Exclude<keyof RuntimeConfig, 'authProvider'>, string> = {
    appUrl: 'COUNSELORBOT_APP_URL',
    authBase: 'COUNSELORBOT_AUTH_URL',
    portalUrl: 'COUNSELORBOT_PORTAL_URL',
    managerUrl: 'COUNSELORBOT_MANAGER_URL',
    projectId: 'COUNSELORBOT_PROJECT_ID',
    publicOrigin: 'COUNSELORBOT_PUBLIC_ORIGIN',
};

const GLOBAL_KEY = '__COUNSELORBOT_CONFIG__';

export function runtimeConfigFromEnv(env: Record<string, string | undefined>): RuntimeConfig {
    const config: RuntimeConfig = {};
    for (const [field, key] of Object.entries(ENV_KEYS) as [Exclude<keyof RuntimeConfig, 'authProvider'>, string][]) {
        const value = env[key]?.trim();
        if (value) config[field] = value;
    }
    // Solo i fornitori locali sono opzioni pubbliche: qualunque altro valore
    // (o l'assenza) lascia il comportamento ai4auth invariato.
    const provider = env.COUNSELORBOT_AUTH_PROVIDER?.trim();
    if (provider === 'local' || provider === 'institute') config.authProvider = provider;
    return config;
}

// `<` escapato: il JSON non può chiudere un tag script né aprire un commento HTML.
export function runtimeConfigScript(config: RuntimeConfig): string {
    return `window.${GLOBAL_KEY}=${JSON.stringify(config).replace(/</g, '\\u003c')};\n`;
}

// Sul server (SSR) non c'è window: si usano i default, come prima dell'idratazione.
export function getRuntimeConfig(): RuntimeConfig {
    if (typeof window === 'undefined') return {};
    return (window as unknown as Record<string, RuntimeConfig | undefined>)[GLOBAL_KEY] ?? {};
}

// Origine che GLI STUDENTI devono aprire dai link e dai QR condivisi dal
// docente. Nel guscio desktop il supervisore passa COUNSELORBOT_PUBLIC_ORIGIN
// (URL del tunnel) a backend e frontend: la stessa build standalone fuori dal
// guscio non la riceve e resta l'origine del browser, come in produzione e
// portable, dove l'app gira su un solo host pubblico.
// Se COUNSELORBOT_PUBLIC_ORIGIN non e' impostato o e' vuoto, restituisce stringa vuota
// per evitare che i link/QR puntino a localhost/127.0.0.1 (issue #598).
export function publicOrigin(): string {
    const configured = getRuntimeConfig().publicOrigin?.replace(/\/+$/, '');
    if (configured) return configured;
    // Non cadere su window.location.origin: in desktop senza tunnel, i link
    // di condivisione non devono essere visibili (issue #598).
    return '';
}
