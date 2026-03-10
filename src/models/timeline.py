"""Timeline event data model for IR Playbook Engine."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict


@dataclass
class TimelineEvent:
    """A single event in an incident timeline."""
    timestamp: str
    phase: str
    step_id: str
    action: str
    description: str
    operator: str = ""
    automated: bool = False
    result: str = ""
    incident_id: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    @classmethod
    def create(
        cls,
        phase: str,
        step_id: str,
        action: str,
        description: str,
        operator: str = "",
        automated: bool = False,
        result: str = "",
        incident_id: str = "",
    ) -> "TimelineEvent":
        """Create a new timeline event with current timestamp."""
        return cls(
            timestamp=datetime.now().isoformat(),
            phase=phase,
            step_id=step_id,
            action=action,
            description=description,
            operator=operator,
            automated=automated,
            result=result,
            incident_id=incident_id,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "timestamp": self.timestamp,
            "phase": self.phase,
            "step_id": self.step_id,
            "action": self.action,
            "description": self.description,
            "operator": self.operator,
            "automated": self.automated,
            "result": self.result,
            "incident_id": self.incident_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TimelineEvent":
        """Deserialize from dictionary."""
        return cls(
            timestamp=data.get("timestamp", ""),
            phase=data.get("phase", ""),
            step_id=data.get("step_id", ""),
            action=data.get("action", ""),
            description=data.get("description", ""),
            operator=data.get("operator", ""),
            automated=data.get("automated", False),
            result=data.get("result", ""),
            incident_id=data.get("incident_id", ""),
        )
