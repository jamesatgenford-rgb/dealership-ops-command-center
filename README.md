# UpGrid ? Dealership Operations & Sales Command Center

A full-stack automotive retail operations platform built with **Python**, **FastAPI**, **Streamlit**, **SQLite**, and **Playwright**. Designed to automate live dealership inventory ingestion, CRM lead enrichment, AI-assisted sales desking, social media distribution, and self-healing system telemetry.

## System Architecture

```mermaid
flowchart LR
    A[Dealership Sitemap & VDPs] -->|60s Async Sync| B[live_inv.py]
    C[Marketplace Lead Discovery] -->|Persistent Playwright| D[deal_miner.py]
    B --> E[(SQLite Repository & JSON Cache)]
    D --> E
    E --> F[FastAPI Microservice api/server.py]
    E --> G[Streamlit 12-Tab Command Center app.py]
    H[Virtual IT Telemetry core/telemetry.py] --> G
    G --> I[Social Syndication fb_autopost.py]
```

## Module Overview

- **Frontend Command Center (`app.py`, `core/ui_theme.py`, `core/roush_guide.py`)**: 12-tab Streamlit operational portal featuring Ford Performance paint-palette theming, angled pit-wall navigation keys, interactive payment desking, and ROUSH / Shelby product playbooks.
- **REST Microservice (`api/server.py`)**: FastAPI backend exposing structured endpoints for inventory queries, lead pipelines, and system health metrics.
- **Persistence Layer (`core/repository.py`)**: Thread-safe SQLite repository pattern managing CRM leads, blacklists, automated 5-minute rolling backups (`db_backups/`), and cache state (`inv_cache.json`).
- **Automation & Scraping (`live_inv.py`, `deal_miner.py`, `fb_autopost.py`)**:
  - 60-second asynchronous XML sitemap and VDP inventory sync with deterministic model-level filtering rules.
  - Stateful Playwright pipelines for lead discovery, scoring (`Hot` / `Warm` / `Cold`), and automated multi-channel listing syndication.
- **Observability & Virtual IT (`core/telemetry.py`, `core/ui_telemetry.py`)**: Real-time incident logging, tunnel watchdog monitoring, and automated service recovery.
- **DevOps & Verification (`Dockerfile`, `docker-compose.yml`, `tests/`)**: Containerized deployment paired with an automated `pytest` suite and GitHub Actions CI pipeline.

## Quick Start

### Local Execution
```bash
pip install -r requirements.txt
playwright install chromium
pytest
python launch_team.py
```

### Docker Deployment
```bash
docker compose up --build -d
```
