"""
Audit Logging System
Immutable append-only audit trail for all investigation events.
"""
from __future__ import annotations
import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any


class AuditLogger:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                log_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                alert_id TEXT,
                actor TEXT DEFAULT 'system',
                description TEXT,
                metadata TEXT,
                severity TEXT DEFAULT 'INFO'
            )
        """)
        conn.commit()
        conn.close()

    def log(
        self,
        event_type: str,
        description: str,
        alert_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        severity: str = "INFO",
        actor: str = "system",
    ):
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO audit_log VALUES (?,?,?,?,?,?,?,?)",
            (
                str(uuid.uuid4()),
                datetime.now().isoformat(),
                event_type,
                alert_id,
                actor,
                description,
                json.dumps(metadata or {}),
                severity,
            ),
        )
        conn.commit()
        conn.close()

    def get_logs(self, alert_id: Optional[str] = None, limit: int = 200):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        if alert_id:
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE alert_id=? ORDER BY timestamp DESC LIMIT ?",
                (alert_id, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_event_counts(self):
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute(
            "SELECT event_type, COUNT(*) as cnt FROM audit_log GROUP BY event_type"
        ).fetchall()
        conn.close()
        return {r[0]: r[1] for r in rows}
