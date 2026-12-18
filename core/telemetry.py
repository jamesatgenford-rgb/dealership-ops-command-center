import functools
import json
import os
import time
import traceback
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCIDENTS_PATH = os.path.join(BASE_DIR, "it_incidents.json")
TELEMETRY_LOG_PATH = os.path.join(BASE_DIR, "telemetry_metrics.jsonl")


def record_metric(component: str, operation: str, duration_ms: float, status: str = "ok", meta: dict | None = None) -> None:
    """Append structured JSONL performance telemetry for observability."""
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "component": component,
        "operation": operation,
        "duration_ms": round(duration_ms, 2),
        "status": status,
        "meta": meta or {},
    }
    try:
        with open(TELEMETRY_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass


def report_incident(component: str, severity: str, message: str, exc: BaseException | None = None) -> None:
    """Log structured runtime exceptions directly into it_incidents.json for Virtual IT."""
    incident = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "component": component,
        "severity": severity,
        "message": message,
        "traceback": traceback.format_exc() if exc else "",
        "resolved": False,
    }
    try:
        existing = []
        if os.path.exists(INCIDENTS_PATH):
            with open(INCIDENTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    existing = data
        existing.append(incident)
        with open(INCIDENTS_PATH, "w", encoding="utf-8") as f:
            json.dump(existing[-200:], f, indent=2)
    except Exception:
        pass


def track_execution(component: str, operation: str):
    """Decorator to automatically measure latency and capture unhandled errors."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            t0 = time.perf_counter()
            try:
                result = fn(*args, **kwargs)
                elapsed = (time.perf_counter() - t0) * 1000.0
                record_metric(component, operation, elapsed, status="ok")
                return result
            except Exception as exc:
                elapsed = (time.perf_counter() - t0) * 1000.0
                record_metric(component, operation, elapsed, status="error", meta={"error": str(exc)})
                report_incident(component, "HIGH", f"{operation} failed: {exc}", exc=exc)
                raise
        return wrapper
    return decorator
