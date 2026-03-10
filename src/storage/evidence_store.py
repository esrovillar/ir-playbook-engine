"""File-based evidence storage with SHA256 integrity verification."""

import hashlib
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..models.evidence import Evidence
from .database import IncidentDatabase


class EvidenceStore:
    """Manage physical evidence files with chain-of-custody tracking."""

    def __init__(
        self,
        evidence_dir: str = "evidence",
        db: Optional[IncidentDatabase] = None,
    ):
        self.base_dir = Path(evidence_dir)
        self.db = db

    def _incident_dir(self, incident_id: str) -> Path:
        """Get/create the evidence directory for an incident."""
        d = self.base_dir / incident_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def store_file(
        self,
        incident_id: str,
        source_path: str,
        evidence_type: str = "file",
        description: str = "",
        collected_by: str = "",
        tags: str = "",
    ) -> Evidence:
        """Copy a file into evidence storage and compute SHA256."""
        source = Path(source_path)
        if not source.exists():
            raise FileNotFoundError(f"Source file not found: {source}")

        dest_dir = self._incident_dir(incident_id)
        evidence_id = f"EV-{uuid.uuid4().hex[:8].upper()}"

        # Preserve extension, rename with evidence ID
        dest_name = f"{evidence_id}_{source.name}"
        dest_path = dest_dir / dest_name

        shutil.copy2(str(source), str(dest_path))

        # Compute SHA256
        sha256 = self._compute_sha256(dest_path)

        evidence = Evidence(
            id=evidence_id,
            incident_id=incident_id,
            type=evidence_type,
            description=description,
            file_path=str(dest_path),
            collected_by=collected_by,
            hash_sha256=sha256,
            chain_of_custody=f"Collected by {collected_by} at {datetime.now().isoformat()}",
            tags=tags,
        )

        if self.db:
            self.db.save_evidence(evidence)

        return evidence

    def store_note(
        self,
        incident_id: str,
        content: str,
        description: str = "",
        collected_by: str = "",
        tags: str = "",
    ) -> Evidence:
        """Store a text note as evidence."""
        dest_dir = self._incident_dir(incident_id)
        evidence_id = f"EV-{uuid.uuid4().hex[:8].upper()}"

        note_path = dest_dir / f"{evidence_id}_note.txt"
        note_path.write_text(content, encoding="utf-8")

        sha256 = self._compute_sha256(note_path)

        evidence = Evidence(
            id=evidence_id,
            incident_id=incident_id,
            type="note",
            description=description or "Analyst note",
            file_path=str(note_path),
            collected_by=collected_by,
            hash_sha256=sha256,
            chain_of_custody=f"Created by {collected_by} at {datetime.now().isoformat()}",
            tags=tags,
        )

        if self.db:
            self.db.save_evidence(evidence)

        return evidence

    def verify_integrity(self, evidence: Evidence) -> bool:
        """Verify file integrity against stored SHA256 hash."""
        if not evidence.file_path or not evidence.hash_sha256:
            return False
        path = Path(evidence.file_path)
        if not path.exists():
            return False
        return self._compute_sha256(path) == evidence.hash_sha256

    def list_evidence(self, incident_id: str) -> list:
        """List all evidence files for an incident."""
        d = self._incident_dir(incident_id)
        return sorted(d.iterdir()) if d.exists() else []

    @staticmethod
    def _compute_sha256(path: Path) -> str:
        """Compute SHA256 hash of a file."""
        sha256 = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()
