"""Evidence data model for IR Playbook Engine."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

# Valid evidence types
VALID_EVIDENCE_TYPES = [
    "file", "log", "screenshot", "memory_dump", "pcap", "note",
    "disk_image", "registry", "email", "network_capture", "artifact"
]


@dataclass
class Evidence:
    """A piece of evidence collected during an incident."""
    id: str
    incident_id: str
    type: str  # file, log, screenshot, memory_dump, pcap, note
    description: str = ""
    file_path: str = ""
    collected_at: str = ""
    collected_by: str = ""
    hash_sha256: str = ""
    chain_of_custody: str = ""
    tags: str = ""  # Comma-separated tags

    def __post_init__(self):
        if not self.collected_at:
            self.collected_at = datetime.now().isoformat()
        if self.type and self.type not in VALID_EVIDENCE_TYPES:
            raise ValueError(
                f"Invalid evidence type: {self.type}. "
                f"Must be one of {VALID_EVIDENCE_TYPES}"
            )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize evidence to dictionary."""
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "type": self.type,
            "description": self.description,
            "file_path": self.file_path,
            "collected_at": self.collected_at,
            "collected_by": self.collected_by,
            "hash_sha256": self.hash_sha256,
            "chain_of_custody": self.chain_of_custody,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Evidence":
        """Deserialize evidence from dictionary."""
        return cls(
            id=data["id"],
            incident_id=data["incident_id"],
            type=data["type"],
            description=data.get("description", ""),
            file_path=data.get("file_path", ""),
            collected_at=data.get("collected_at", ""),
            collected_by=data.get("collected_by", ""),
            hash_sha256=data.get("hash_sha256", ""),
            chain_of_custody=data.get("chain_of_custody", ""),
            tags=data.get("tags", ""),
        )
