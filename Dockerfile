FROM node:24-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
RUN npm run build

FROM python:3.13-slim AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 \
    DJANGO_SETTINGS_MODULE=backend.config.settings MEDIA_ROOT=/app/media
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libmagic1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 galala && useradd --uid 10001 --gid galala --create-home galala
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
FROM dependencies AS runtime
COPY backend ./backend
COPY frameworks ./frameworks
COPY scripts ./scripts
COPY manage.py ./
COPY frontend/public/catalogs.json ./frontend/public/catalogs.json
COPY CourseSpec_Template_jinja.docx CourseReport_Template_jinja.docx GREEN.png ./
COPY ["Rubric.docx", "Office Hours .docx", "نموذج الدراسة الذاتية للكلية.docx", "نموذج مراجعة اعتماد برامجى معدل 2022.docx", "نموذج مراجعة اعتماد مؤسسى المعدل.docx", "/app/"]
COPY ["BDI Program Specification 2026.pdf", "CE Program Specification 2026.pdf", "AIE Program Specification 2026.pdf", "/app/"]
COPY ["LATEST FILES", "/app/LATEST FILES/"]
RUN mkdir -p backend/templates backend/assets frontend/dist media var \
    && python scripts/normalize_templates.py && python scripts/prepare_assets.py \
    && DJANGO_SECRET_KEY=build-only-placeholder-not-for-runtime python manage.py collectstatic --noinput \
    && chown -R galala:galala /app/media /app/var
COPY --from=frontend-build /app/frontend/dist ./frontend/dist
COPY --chmod=755 infrastructure/entrypoint.sh /usr/local/bin/galala-entrypoint
USER galala
EXPOSE 8000
ENTRYPOINT ["galala-entrypoint"]
CMD ["api"]

# Keep office-system dependencies separate from application source changes.
FROM dependencies AS converter-dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer fonts-noto-core fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

FROM converter-dependencies AS converter
COPY --from=runtime /app /app
COPY --chmod=755 infrastructure/entrypoint.sh /usr/local/bin/galala-entrypoint
RUN chown -R galala:galala /app/media /app/var
USER galala
EXPOSE 8000
ENTRYPOINT ["galala-entrypoint"]
CMD ["celery", "-A", "backend.config.celery", "worker", "--loglevel=info", "--queues=documents", "--concurrency=1", "--max-tasks-per-child=20"]

# A plain docker build starts the API. Compose explicitly selects converter.
FROM runtime AS app
