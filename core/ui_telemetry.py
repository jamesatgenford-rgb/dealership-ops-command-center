import json
import os
import pandas as pd
import streamlit as st
from core.telemetry import INCIDENTS_PATH, TELEMETRY_LOG_PATH

def render_telemetry_dashboard() -> None:
    """Render live system observability metrics and incident controls for Bryce."""
    st.markdown("### Live System Telemetry & Observability")
    st.caption("Real-time execution latency, worker success rate & automated stack-trace tracking")

    metrics = []
    if os.path.exists(TELEMETRY_LOG_PATH):
        try:
            with open(TELEMETRY_LOG_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        metrics.append(json.loads(line))
        except Exception:
            pass

    incidents = []
    if os.path.exists(INCIDENTS_PATH):
        try:
            with open(INCIDENTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    incidents = data
        except Exception:
            pass

    open_incidents = [i for i in incidents if not i.get("resolved")]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tracked Operations", len(metrics))
    if metrics:
        df = pd.DataFrame(metrics)
        ok_rate = (df["status"] == "ok").mean() * 100.0
        avg_ms = df["duration_ms"].mean()
        p95_ms = df["duration_ms"].quantile(0.95)
        c2.metric("Success Rate", f"{ok_rate:.1f}%")
        c3.metric("Avg Latency", f"{avg_ms:,.0f} ms")
        c4.metric("P95 Latency / Open Alerts", f"{p95_ms:,.0f} ms | {len(open_incidents)}")

        st.markdown("#### Recent Worker Execution Log")
        disp = df[["timestamp_utc", "component", "operation", "duration_ms", "status"]].tail(15).iloc[::-1]
        st.dataframe(disp, use_container_width=True, hide_index=True)
    else:
        c2.metric("Success Rate", "100.0%")
        c3.metric("Avg Latency", "0 ms")
        c4.metric("Open Alerts", len(open_incidents))
        st.info("Run a Deal Miner scan to populate live latency telemetry.")

    if open_incidents:
        st.markdown("#### Unresolved Runtime Incidents")
        for idx, inc in enumerate(open_incidents[-10:]):
            with st.expander(f"[{inc.get('severity', 'WARN')}] {inc.get('component')} - {inc.get('message')} ({inc.get('timestamp')})"):
                if inc.get("traceback"):
                    st.code(inc["traceback"], language="python")
        if st.button("Mark All Incidents Resolved", key="btn_resolve_all_inc"):
            for inc in incidents:
                inc["resolved"] = True
            with open(INCIDENTS_PATH, "w", encoding="utf-8") as f:
                json.dump(incidents, f, indent=2)
            st.toast("All incidents marked resolved.")
            st.rerun()
