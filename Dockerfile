FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 skillsync \
    && useradd --system --uid 10001 --gid skillsync --no-create-home skillsync

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=skillsync:skillsync . .
RUN mkdir -p data/raw data/processed logs powerbi/export \
    && chown -R skillsync:skillsync /app

USER skillsync
