# Backend API image. Build from the repository root:
#   docker build -f backend/Dockerfile -t job-overnight-api .
# Playwright's image already has Chromium and its system libraries, which auto-apply needs.
# Keep the tag in step with the playwright version in requirements.txt.
FROM mcr.microsoft.com/playwright/python:v1.65.2-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# The container is the isolation, so packages go straight into the image's Python.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --break-system-packages -r /tmp/requirements.txt

WORKDIR /app
# pwuser owns the code because auto-apply appends to app/autofill_log.jsonl.
COPY --chown=pwuser:pwuser backend/ .

# The image's unprivileged user.
USER pwuser

EXPOSE 8000
# Bring the database schema up to date, then serve. Hosts such as Render set PORT.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 2 --proxy-headers --forwarded-allow-ips='*'"]
