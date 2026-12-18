import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional


class LeadRepository:
    """Data Access Layer (DAL) encapsulating CRM & Deal Miner SQLite operations."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_tables()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _ensure_tables(self) -> None:
        with self._connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS mined_blacklist (url TEXT PRIMARY KEY)")

    def get_blacklisted_urls(self) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT url FROM mined_blacklist").fetchall()
            return {r["url"] for r in rows}

    def blacklist_and_delete_lead(self, lead_id: int, url: str = "") -> None:
        with self._connect() as conn:
            if url:
                conn.execute("INSERT OR IGNORE INTO mined_blacklist (url) VALUES (?)", (url,))
            conn.execute("DELETE FROM leads WHERE id = ?", (lead_id,))

    def lead_url_exists(self, url: str, owner_user: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM leads WHERE notes LIKE ? AND owner_user = ?",
                (f"%{url}%", owner_user),
            ).fetchone()
            return row is not None

    def insert_mined_lead(
        self,
        owner_user: str,
        name: str,
        vehicle: str,
        source: str,
        score: int,
        priority: str,
        next_action: str,
        notes: str,
        gross: float,
        phone: str = "See Listing",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO leads (
                    name, phone, email, vehicle, source, score, priority,
                    status, next_action, notes, gross, created_at, owner_user
                )
                VALUES (?, ?, '', ?, ?, ?, ?, 'new', ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    phone,
                    vehicle,
                    source,
                    score,
                    priority,
                    next_action,
                    notes,
                    float(gross),
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    owner_user,
                ),
            )

    def fetch_active_leads(self, owner_user: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, vehicle, source, score, priority, notes, gross
                FROM leads
                WHERE owner_user = ? AND status != 'sold'
                ORDER BY score DESC, id DESC
                """,
                (owner_user,),
            ).fetchall()
            return [dict(r) for r in rows]
