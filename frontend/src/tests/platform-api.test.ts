import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, csrf, PlatformError } from '../shared/api/client';
afterEach(()=>vi.unstubAllGlobals());
describe('Session API boundary',()=>{
  it('uses same-origin cookies and CSRF for a revision-checked write',async()=>{
    const fetchMock=vi.fn().mockResolvedValueOnce(new Response(JSON.stringify({csrfToken:'test-csrf'}),{status:200})).mockResolvedValueOnce(new Response(JSON.stringify({id:'response-1',revision:8}),{status:200}));
    vi.stubGlobal('fetch',fetchMock);await csrf();await api('/responses/response-1/',{method:'PATCH',headers:{'If-Match':'7'},body:JSON.stringify({narrative:'Saved evidence-based finding'})});
    const init=fetchMock.mock.calls[1][1] as RequestInit;expect(init.credentials).toBe('same-origin');expect(new Headers(init.headers).get('X-CSRFToken')).toBe('test-csrf');expect(new Headers(init.headers).get('If-Match')).toBe('7');
  });
  it('preserves a conflict response as a distinct actionable error',async()=>{
    vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:'Revision mismatch',current_revision:9}),{status:409})));
    await expect(api('/responses/response-1/')).rejects.toMatchObject({status:409,details:{detail:'Revision mismatch',current_revision:9}});
    await expect(api('/responses/response-1/')).rejects.toThrow('Reload before saving');
    expect(new PlatformError(403,{detail:'Permission denied'}).message).toBe('Permission denied');
  });
});
