"""Incident data model for IR Playbook Engine."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from .evidence import Evidence
from .timeline import TimelineEvent


# Valid statuses following NIST 800-61 lifecycle
VALID_STATUSES = [
    "new", "identified", "contained", "eradicated", "recovered", "closed"
]

VALID_SEVERITIES = ["critical", "high", "medium", "low", "info"]


@dataclass
class Incident:
    """An active or historical incident."""
    id: str  # INC-YYYY-NNNN format
    playbook_id: str
    status: str = "new"
    severity: str = "medium"
    affected_hosts: List[str] = field(default_factory=list)
    affected_users: List[str] = field(default_factory=list)
    timeline_events: List[TimelineEvent] = field(default_factory=list)
    evidence_list: List[Evidence] = field(default_factory=list)
    current_phase: str = ""
    current_step: str = ""
    created_at: str = ""
    updated_at: str = ""
    closed_at: str = ""
    operator: str = ""
    notes: str = ""
    variables: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        now = datetime.now().isoformat()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now

    @staticmethod
    def generate_id(year: Optional[int] = None, sequence: int = 1) -> str:
        """Generate an incident ID in INC-YYYY-NNNN format."""
        if year is None:
            year = datetime.now().year
        return f"INC-{year}-{sequence:04d}"

    def update_status(self, new_status: str) -> None:
        """Update incident status with validation."""
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {new_status}. Must be one of {VALID_STATUSES}")
        self.status = new_status
        self.updated_at = datetime.now().isoformat()
        if new_status == "closed":
            self.closed_at = datetime.now().isoformat()

    def update_severity(self, new_severity: str) -> None:
        """Update incident severity with validation."""
        if new_severity not in VALID_SEVERITIES:
            raise ValueError(f"Invalid severity: {new_severity}. Must be one of {VALID_SEVERITIES}")
        self.severity = new_severity
        self.updated_at = datetime.now().isoformat()

    def add_timeline_event(self, event: TimelineEvent) -> None:
        """Add a timeline event to the incident."""
        self.timeline_events.append(event)
        self.updated_at = datetime.now().isoformat()

    def add_evidence(self, evidence: Evidence) -> None:
        """Add evidence to the incident."""
        self.evidence_list.append(evidence)
        self.updated_at = datetime.now().isoformat()

    def add_affected_host(self, host: str) -> None:
        """Add an affected host if not already listed."""
        if host and host not in self.affected_hosts:
            self.affected_hosts.append(host)
            self.updated_at = datetime.now().isoformat()

    def add_affected_user(self, user: str) -> None:
        """Add an affected user if not already listed."""
        if user and user not in self.affected_users:
            self.affected_users.append(user)
            self.updated_at = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize incident to dictionary."""
        return {
            "id": self.id,
            "playbook_id": self.playbook_id,
            "status": self.status,
            "severity": self.severity,
            "affected_hosts": self.affected_hosts,
            "affected_users": self.affected_users,
            "current_phase": self.current_phase,
            "current_step": self.current_step,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "closed_at": self.closed_at,
            "operator": self.operator,
            "notes": self.notes,
            "variables": self.variables,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Incident":
        """Deserialize incident from dictionary."""
        return cls(
            id=data["id"],
            playbook_id=data["playbook_id"],
            status=data.get("status", "new"),
            severity=data.get("severity", "medium"),
            affected_hosts=data.get("affected_hosts", []),
            affected_users=data.get("affected_users", []),
            current_phase=data.get("current_phase", ""),
            current_step=data.get("current_step", ""),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            closed_at=data.get("closed_at", ""),
            operator=data.get("operator", ""),
            notes=data.get("notes", ""),
            variables=data.get("variables", {}),
        )
