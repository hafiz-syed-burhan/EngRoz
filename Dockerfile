# ==========================================================================
# EngRoz — production image
# Multi-stage build: install dependencies in a builder layer, then
# copy only what's needed into a slim runtime layer so the final
# image stays small and doesn't ship pip's build cache or wheel files.
# ==========================================================================

FROM python:3.12-slim AS builder

WORKDIR /build

RUN pip install --no-cache-dir --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


FROM python:3.12-slim

LABEL maintainer="Syed Burhan"
LABEL description="EngRoz - daily Roman Urdu to English practice app"

# Run as a non-root user inside the container for basic hardening.
RUN groupadd -r engroz && useradd -r -g engroz engroz

WORKDIR /app

COPY --from=builder /install /usr/local
COPY app ./app
COPY static ./static
COPY templates ./templates

RUN mkdir -p /app/data && chown -R engroz:engroz /app

USER engroz

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATABASE_URL=sqlite:////app/data/engroz.db

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
