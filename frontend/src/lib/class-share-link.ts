export interface ClassShareLinkValues {
    origin: string;
    tunnelRequired: boolean;
    webLink: string;
    missingTunnel: boolean;
}

interface ShareLinkPayload {
    code?: string;
    origin?: unknown;
    tunnel_required?: unknown;
}

// Public class link from the backend (GET /admin/groups/{id}/share-link).
// A normal server can omit the origin: there the link uses the browser origin.
// On teacher-pc the tunnel is mandatory, so an empty origin means "no link"
// and the warning is shown only when the backend says tunnel_required=true.
export function resolveClassShareLink(payload: unknown, code: string, browserOrigin: string): ClassShareLinkValues {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
        return { origin: '', tunnelRequired: false, webLink: '', missingTunnel: false };
    }
    const data = payload as ShareLinkPayload;
    const origin = typeof data.origin === 'string' ? data.origin.replace(/\/+$/, '') : '';
    const tunnelRequired = data.tunnel_required === true;
    const effectiveOrigin = origin || (tunnelRequired ? '' : browserOrigin.replace(/\/+$/, ''));
    return {
        origin,
        tunnelRequired,
        webLink: effectiveOrigin ? `${effectiveOrigin}/gruppo?g=${encodeURIComponent(code)}` : '',
        missingTunnel: tunnelRequired && !origin,
    };
}
