# Dealership Operations & Sales Command Center

A full-stack automotive retail operations platform built with **Python**, **FastAPI**, **Streamlit**, **SQLite**, and **Playwright**. Designed to automate live dealership inventory ingestion, CRM lead enrichment, AI-assisted sales desking, social media distribution, and self-healing system telemetry.

## System Architecture

- **Frontend Portal (`app.py`, `core/ui_theme.py`, `core/roush_guide.py`)**: Multi-tab Streamlit command center featuring Ford Performance paint-palette theming, angled telemetry navigation keys, real-time inventory filtering, interactive payment desking, and ROUSH / Shelby product playbooks.
- **REST Microservice (`api/server.py`)**: FastAPI backend exposing structured endpoints for inventory queries, lead pipelines, and system health metrics.
- **Persistence Layer (`core/repository.py`)**: Thread-safe SQLite repository pattern managing CRM leads, blacklists, automated 5-minute rolling backups, and cache state (`inv_cache.json`).
- **Automation & Scraping (`live_inv.py`, `deal_miner.py`, `fb_autopost.py`)**:
  - 60-second asynchronous XML sitemap and VDP inventory sync with model-level filtering rules.
  - Persistent-session Playwright pipelines for lead discovery, scoring (Hot/Warm/Cold), and automated multi-channel listing syndication.
- **Observability & Virtual IT (`core/telemetry.py`, `core/ui_telemetry.py`)**: Real-time incident logging, tunnel watchdog monitoring, and automated service recovery.
- **DevOps & Testing (`Dockerfile`, `docker-compose.yml`, `tests/`)**: Containerized deployment configuration paired with an automated `pytest` suite and GitHub Actions CI pipeline.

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

## Engineering Highlights
- **Zero-Downtime Sync**: Decoupled background inventory workers update local JSON/SQLite stores without blocking active user sessions.
- **Resilient Browser Automation**: Stateful Chromium contexts eliminate repeated authentication overhead and gracefully recover from DOM/network timeouts.
- **Automated Verification**: CI pipeline validates repository CRUD operations, API status contracts, and inventory filtering rules on every push.
