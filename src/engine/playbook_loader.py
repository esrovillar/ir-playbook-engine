"""Load and validate YAML playbooks."""

import os
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from ..models.playbook import Playbook, PlaybookPhase, PlaybookStep

REQUIRED_FIELDS = ["id", "name", "phases"]
REQUIRED_PHASE_FIELDS = ["id", "name", "steps"]
REQUIRED_STEP_FIELDS = ["id", "action"]
VALID_ACTIONS = [
    "prompt", "investigate", "contain", "eradicate",
    "recover", "notify", "collect", "document",
]


class PlaybookValidationError(Exception):
    """Raised when a playbook fails validation."""
    pass


class PlaybookLoader:
    """Load and validate YAML IR playbooks."""

    def __init__(self, playbook_dir: str = "playbooks"):
        self.playbook_dir = Path(playbook_dir)
        self._cache: Dict[str, Playbook] = {}

    def load(self, path: str) -> Playbook:
        """Load a single playbook from a YAML file."""
        filepath = Path(path)
        if not filepath.exists():
            raise FileNotFoundError(f"Playbook not found: {filepath}")

        with open(filepath, "r") as f:
            data = yaml.safe_load(f)

        self.validate(data, str(filepath))
        playbook = Playbook.from_dict(data)
        self._cache[playbook.id] = playbook
        return playbook

    def load_all(self, directory: Optional[str] = None) -> List[Playbook]:
        """Load all playbooks from a directory."""
        target_dir = Path(directory) if directory else self.playbook_dir
        if not target_dir.exists():
            raise FileNotFoundError(f"Playbook directory not found: {target_dir}")

        playbooks = []
        for yaml_file in sorted(target_dir.glob("*.yaml")):
            try:
                pb = self.load(str(yaml_file))
                playbooks.append(pb)
            except (PlaybookValidationError, yaml.YAMLError) as e:
                print(f"[warn] Skipping {yaml_file.name}: {e}")
        return playbooks

    def get_by_id(self, playbook_id: str) -> Optional[Playbook]:
        """Get a cached playbook by ID."""
        return self._cache.get(playbook_id)

    def get_by_name(self, name: str) -> Optional[Playbook]:
        """Find a playbook by name (case-insensitive partial match)."""
        name_lower = name.lower()
        for pb in self._cache.values():
            if name_lower in pb.id.lower() or name_lower in pb.name.lower():
                return pb
        # Try loading all if cache is empty
        if not self._cache:
            self.load_all()
            for pb in self._cache.values():
                if name_lower in pb.id.lower() or name_lower in pb.name.lower():
                    return pb
        return None

    def validate(self, data: dict, source: str = "<unknown>") -> None:
        """Validate playbook structure and required fields."""
        # Top-level required fields
        for field in REQUIRED_FIELDS:
            if field not in data:
                raise PlaybookValidationError(
                    f"{source}: Missing required field '{field}'"
                )

        # Validate phases
        phases = data.get("phases", [])
        if not phases:
            raise PlaybookValidationError(f"{source}: Playbook has no phases")

        step_ids = set()
        for i, phase in enumerate(phases):
            for field in REQUIRED_PHASE_FIELDS:
                if field not in phase:
                    raise PlaybookValidationError(
                        f"{source}: Phase {i} missing required field '{field}'"
                    )

            # Validate steps
            steps = phase.get("steps", [])
            if not steps:
                raise PlaybookValidationError(
                    f"{source}: Phase '{phase.get('id', i)}' has no steps"
                )

            for j, step in enumerate(steps):
                for field in REQUIRED_STEP_FIELDS:
                    if field not in step:
                        raise PlaybookValidationError(
                            f"{source}: Step {j} in phase '{phase['id']}' "
                            f"missing required field '{field}'"
                        )

                # Check for duplicate step IDs
                sid = step["id"]
                if sid in step_ids:
                    raise PlaybookValidationError(
                        f"{source}: Duplicate step ID '{sid}'"
                    )
                step_ids.add(sid)

                # Validate action type
                if step["action"] not in VALID_ACTIONS:
                    raise PlaybookValidationError(
                        f"{source}: Step '{sid}' has invalid action "
                        f"'{step['action']}'. Valid: {VALID_ACTIONS}"
                    )
