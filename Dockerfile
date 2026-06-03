# ── Base image ────────────────────────────────────────────────────
FROM python:3.12-slim

# Prevent .pyc files and enable unbuffered logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# ── Working directory ─────────────────────────────────────────────
WORKDIR /app

# ── Install dependencies ──────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Copy project source ───────────────────────────────────────────
COPY . .

# ── Collect static files ──────────────────────────────────────────
RUN python manage.py collectstatic --noinput

# ── Expose port ───────────────────────────────────────────────────
EXPOSE 8000

# ── Start Gunicorn ────────────────────────────────────────────────
CMD ["gunicorn", "e_commerce_webapp.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
