"""Serve the compiled SPA through a strict public-directory containment boundary."""
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.http import require_GET

@require_GET
def frontend(request, path=''):
    if path.split('/', 1)[0] in {'api', 'admin', 'media', 'private', 'var'}:
        raise Http404
    public = (Path(settings.BASE_DIR) / 'frontend' / 'dist').resolve()
    candidate = (public / path).resolve()
    if not candidate.is_relative_to(public) or any(part in {'.', '..'} for part in path.split('/')):
        raise Http404
    if path and candidate.is_file():
        response = FileResponse(candidate.open('rb'))
        response['Cache-Control'] = 'public, max-age=86400' if path.startswith('assets/') else 'no-cache'
    else:
        index = public / 'index.html'
        if not index.exists(): raise Http404('Build the frontend or use the Vite development server.')
        response = FileResponse(index.open('rb'), content_type='text/html')
        response['Cache-Control'] = 'no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
