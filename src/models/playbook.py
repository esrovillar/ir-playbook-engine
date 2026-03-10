"""Playbook data models for IR Playbook Engine."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PlaybookStep:
    """A single step within an IR playbook phase."""
    id: str
    action: str  # prompt, investigate, contain, eradicate, recover, notify, collect, document
    message: str = ""
    type: str = ""  # Sub-type: network_isolate, disable_account, block_ip, quarantine_file, etc.
    command: str = ""
    target: str = ""
    options: List[str] = field(default_factory=list)
    on_confirmed: str = ""
    on_false_positive: str = ""
    on_yes: str = ""
    on_no: str = ""
    notify: List[str] = field(default_factory=list)
    collect: List[str] = field(default_factory=list)
    severity_bump: int = 0  # +1 to increase, -1 to decrease
    description: str = ""
    automated: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlaybookStep":
        """Create a PlaybookStep from a dictionary."""
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)


@dataclass
class PlaybookPhase:
    """A phase within an IR playbook (e.g., Identification, Containment)."""
    id: str
    name: str
    steps: List[PlaybookStep] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlaybookPhase":
        """Create a PlaybookPhase from a dictionary."""
        steps = [PlaybookStep.from_dict(s) for s in data.get("steps", [])]
        return cls(
            id=data["id"],
            name=data["name"],
            steps=steps,
        )


@dataclass
class Playbook:
    """An IR playbook definition."""
    id: str
    name: str
    version: str = "1.0"
    severity: str = "medium"
    framework: str = "NIST-800-61"
    author: str = ""
    triggers: List[str] = field(default_factory=list)
    variables: Dict[str, str] = field(default_factory=dict)
    phases: List[PlaybookPhase] = field(default_factory=list)
    description: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Playbook":
        """Create a Playbook from a dictionary."""
        phases = [PlaybookPhase.from_dict(p) for p in data.get("phases", [])]
        return cls(
            id=data["id"],
            name=data["name"],
            version=str(data.get("version", "1.0")),
            severity=data.get("severity", "medium"),
            framework=data.get("framework", "NIST-800-61"),
            author=data.get("author", ""),
            triggers=data.get("triggers", []),
            variables=data.get("variables", {}),
            phases=phases,
            description=data.get("description", ""),
        )

    @property
    def total_steps(self) -> int:
        """Total number of steps across all phases."""
        return sum(len(phase.steps) for phase in self.phases)

    def get_step(self, step_id: str) -> Optional[PlaybookStep]:
        """Find a step by ID across all phases."""
        for phase in self.phases:
            for step in phase.steps:
                if step.id == step_id:
                    return step
        return None

    def get_phase_for_step(self, step_id: str) -> Optional["PlaybookPhase"]:
        """Find the phase containing a specific step."""
        for phase in self.phases:
            for step in phase.steps:
                if step.id == step_id:
                    return phase
        return None
