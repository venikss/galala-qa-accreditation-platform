import i18n from '../../i18n';
/** Same-origin session API. Tokens stay in cookies, never localStorage. */
function detailText(details: unknown): string {
  if (typeof details === 'string') return details;
  if (Array.isArray(details)) return details.map(detailText).join('\n');
  if (details && typeof details === 'object') {
    if ('detail' in details) return detailText(details.detail);
    return Object.entries(details).map(([key,value]) => `${key}: ${detailText(value)}`).join('\n');
  }
  return details == null ? '' : String(details);
}
export class PlatformError extends Error {
  status: number;
  details: unknown;
  constructor(status: number, details: unknown) {
    const message = detailText(details);
    super(status === 409 ? `A newer revision exists. Reload before saving. ${message}` : message || `Request failed (${status}).`);
    this.status = status;
    this.details = details;
  }
}
let csrfToken = '';
export async function csrf() {
  const response = await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin', cache: 'no-store' });
  if (!response.ok) throw new PlatformError(response.status, 'Could not initialize secure session.');
  const data = await response.json() as {csrfToken: string};
  csrfToken = data.csrfToken;
  return csrfToken;
}
export async function api<T = unknown>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method ?? 'GET').toUpperCase();
  const headers = new Headers(init.headers);
  headers.set('Accept-Language', i18n.resolvedLanguage || 'en');
  if (!['GET','HEAD','OPTIONS'].includes(method)) {
    if (!csrfToken) await csrf();
    headers.set('X-CSRFToken', csrfToken);
  }
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type','application/json');
  const response = await fetch(`/api/v1${path}`, { ...init, headers, credentials: 'same-origin', cache: 'no-store' });
  if (!response.ok) {
    let details: unknown;
    try { const body=await response.text();try{details=JSON.parse(body);}catch{details=body.includes('CSRF')?'Security check failed. Refresh this page and sign in again.':response.statusText;} } catch { details = response.statusText; }
    throw new PlatformError(response.status, details);
  }
  if (!['GET','HEAD','OPTIONS'].includes(method)) window.dispatchEvent(new Event('galala:changed'));
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export function post<T = unknown>(path: string, data: unknown) { return api<T>(path, {method:'POST', body: JSON.stringify(data)}); }
export function patch<T = unknown>(path: string, data: unknown) { return api<T>(path, {method:'PATCH', body: JSON.stringify(data)}); }
export async function download(path: string, fallback: string) {
  const response = await fetch(path.startsWith('/api/') ? path : `/api/v1${path}`, {credentials:'same-origin',cache:'no-store'});
  if (!response.ok) {
    let details: unknown;
    try { const body=await response.text();try{details=JSON.parse(body);}catch{details=body.includes('CSRF')?'Security check failed. Refresh this page and sign in again.':response.statusText;} } catch { details = response.statusText; }
    throw new PlatformError(response.status, details);
  }
  const cd = response.headers.get('Content-Disposition') ?? '';
  const encoded = /filename\*=UTF-8''([^;]+)/i.exec(cd)?.[1];
  const quoted = /filename="([^"]+)"/i.exec(cd)?.[1];
  const name = encoded ? decodeURIComponent(encoded) : quoted ?? fallback;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a'); link.href=url; link.download=name; link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const errorText = (error: unknown) => error instanceof Error ? error.message : String(error);
