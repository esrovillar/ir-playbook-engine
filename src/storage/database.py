"""SQLite storage for incidents, timeline events, and evidence."""

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


class IncidentDatabase:
    """SQLite-backed storage for IR incidents."""

    def __init__(self, db_path: str = "incidents.db"):
        self.db_path = db_path
        self._ensure_tables()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _ensure_tables(self) -> None:
        conn = self._connect()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id TEXT PRIMARY KEY,
                    playbook_id TEXT NOT NULL,
                    status TEXT DEFAULT 'new',
                    severity TEXT DEFAULT 'medium',
                    affected_hosts TEXT DEFAULT '[]',
                    affected_users TEXT DEFAULT '[]',
                    current_phase TEXT DEFAULT '',
                    current_step TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    closed_at TEXT DEFAULT '',
                    operator TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    variables TEXT DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS timeline_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    operator TEXT DEFAULT '',
                    automated INTEGER DEFAULT 0,
                    result TEXT DEFAULT '',
                    FOREIGN KEY (incident_id) REFERENCES incidents(id)
                );

                CREATE TABLE IF NOT EXISTS evidence (
                    id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    type TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    file_path TEXT DEFAULT '',
                    collected_at TEXT NOT NULL,
                    collected_by TEXT DEFAULT '',
                    hash_sha256 TEXT DEFAULT '',
                    chain_of_custody TEXT DEFAULT '',
                    tags TEXT DEFAULT '',
                    FOREIGN KEY (incident_id) REFERENCES incidents(id)
                );

                CREATE INDEX IF NOT EXISTS idx_timeline_incident
                    ON timeline_events(incident_id);
                CREATE INDEX IF NOT EXISTS idx_evidence_incident
                    ON evidence(incident_id);
                CREATE INDEX IF NOT EXISTS idx_incidents_status
                    ON incidents(status);
            """)
            conn.commit()
        finally:
            conn.close()

    # --- Incidents ---

    def save_incident(self, incident) -> None:
        """Insert or update an incident."""
        data = incident.to_dict()
        conn = self._connect()
        try:
            conn.execute("""
                INSERT INTO incidents
                    (id, playbook_id, status, severity, affected_hosts,
                     affected_users, current_phase, current_step,
                     created_at, updated_at, closed_at, operator, notes, variables)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    severity=excluded.severity,
                    affected_hosts=excluded.affected_hosts,
                    affected_users=excluded.affected_users,
                    current_phase=excluded.current_phase,
                    current_step=excluded.current_step,
                    updated_at=excluded.updated_at,
                    closed_at=excluded.closed_at,
                    operator=excluded.operator,
                    notes=excluded.notes,
                    variables=excluded.variables
            """, (
                data["id"], data["playbook_id"], data["status"],
                data["severity"],
                json.dumps(data["affected_hosts"]),
                json.dumps(data["affected_users"]),
                data["current_phase"], data["current_step"],
                data["created_at"], data["updated_at"],
                data["closed_at"], data["operator"],
                data["notes"], json.dumps(data["variables"]),
            ))
            conn.commit()
        finally:
            conn.close()

    def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        """Get an incident by ID."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM incidents WHERE id = ?", (incident_id,)
            ).fetchone()
            if not row:
                return None
            return self._row_to_incident_dict(row)
        finally:
            conn.close()

    def list_incidents(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all incidents, optionally filtered by status."""
        conn = self._connect()
        try:
            if status:
                rows = conn.execute(
                    "SELECT * FROM incidents WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM incidents ORDER BY created_at DESC"
                ).fetchall()
            return [self._row_to_incident_dict(r) for r in rows]
        finally:
            conn.close()

    def delete_incident(self, incident_id: str) -> bool:
        """Delete an incident and its associated data."""
        conn = self._connect()
        try:
            conn.execute("DELETE FROM timeline_events WHERE incident_id = ?", (incident_id,))
            conn.execute("DELETE FROM evidence WHERE incident_id = ?", (incident_id,))
            cursor = conn.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # --- Timeline Events ---

    def save_timeline_event(self, event) -> None:
        """Save a timeline event."""
        data = event.to_dict()
        conn = self._connect()
        try:
            conn.execute("""
                INSERT INTO timeline_events
                    (incident_id, timestamp, phase, step_id, action,
                     description, operator, automated, result)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data["incident_id"], data["timestamp"], data["phase"],
                data["step_id"], data["action"], data["description"],
                data["operator"], 1 if data["automated"] else 0,
                data["result"],
            ))
            conn.commit()
        finally:
            conn.close()

    def get_timeline(self, incident_id: str) -> List[Dict[str, Any]]:
        """Get all timeline events for an incident."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM timeline_events WHERE incident_id = ? ORDER BY timestamp",
                (incident_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Evidence ---

    def save_evidence(self, evidence) -> None:
        """Save evidence metadata."""
        data = evidence.to_dict()
        conn = self._connect()
        try:
            conn.execute("""
                INSERT INTO evidence
                    (id, incident_id, type, description, file_path,
                     collected_at, collected_by, hash_sha256,
                     chain_of_custody, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    description=excluded.description,
                    file_path=excluded.file_path,
                    hash_sha256=excluded.hash_sha256,
                    chain_of_custody=excluded.chain_of_custody,
                    tags=excluded.tags
            """, (
                data["id"], data["incident_id"], data["type"],
                data["description"], data["file_path"],
                data["collected_at"], data["collected_by"],
                data["hash_sha256"], data["chain_of_custody"],
                data["tags"],
            ))
            conn.commit()
        finally:
            conn.close()

    def get_evidence(self, incident_id: str) -> List[Dict[str, Any]]:
        """Get all evidence for an incident."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM evidence WHERE incident_id = ? ORDER BY collected_at",
                (incident_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # --- Helpers ---

    @staticmethod
    def _row_to_incident_dict(row) -> Dict[str, Any]:
        """Convert a database row to an incident dictionary."""
        d = dict(row)
        d["affected_hosts"] = json.loads(d.get("affected_hosts", "[]"))
        d["affected_users"] = json.loads(d.get("affected_users", "[]"))
        d["variables"] = json.loads(d.get("variables", "{}"))
        return d
