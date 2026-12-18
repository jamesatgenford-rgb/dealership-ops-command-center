# Dealership Sales Operations & Autonomous Deal-Mining Platform

[![CI Verification](https://github.comjamesatgenford-rgb/dealership-ops-command-center/actions/workflows/ci.yml/badge.svg)](https://github.comjamesatgenford-rgb/dealership-ops-command-center/actions/workflows/ci.yml)

[![CI Verification](https://github.com)](https://github.com)

A full-stack internal SaaS platform built to automate dealership inventory syncing, desking payment calculations, CRM lead scoring, multi-region private-party vehicle acquisition, and self-healing system observability.

## System Architecture

```mermaid
flowchart TD
    A[launch_team.py Orchestrator] --> B[Streamlit Multi-User Web App]
    A --> C[Ngrok Reverse-Proxy Tunnel]
    A --> D[60s Live Sitemap Inventory Sync]
    A --> E[5m Rolling SQLite Backup Daemon]
    B --> F[deal_miner.py Acquisition Engine]
    F --> G[Playwright GraphQL Network Interceptor]
    F --> H[core/repository.py Data Access Layer]
    F --> I[core/telemetry.py Observability & Incident Logger]
    H --> J[(SQLite CRM & Blacklist DB)]
    I --> K[it_incidents.json & telemetry_metrics.jsonl]
```

## Engineering Highlights

- **Network-Level GraphQL Interception (`deal_miner.py`)**: Captures structured `/api/graphql/` JSON responses and initial SSR payloads in Playwright rather than relying on brittle CSS selectors, filtering commercial dealerships and non-automotive listings at the schema level.
- **Clean Data Access Layer (`core/repository.py`)**: Encapsulates SQLite operations using context-managed transactions, parameterized queries, URL deduplication, and persistent blacklisting.
- **Observability & Self-Healing Telemetry (`core/telemetry.py`)**: `@track_execution` decorator records operation latency in structured JSONL format and routes runtime stack traces into an automated incident tracker (`it_incidents.json`).
- **Automated Testing & CI (`tests/test_suite.py`, `.github/workflows/ci.yml`)**: Isolated `pytest` suite verifying valuation heuristics, recursive GraphQL JSON traversal, repository transactions, and telemetry decorators.

## Running Locally & Running Tests

```bash
# Run automated test suite
python -m pytest -v

# Launch multi-service stack
python launch_team.py
```
