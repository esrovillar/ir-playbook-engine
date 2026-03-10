"""Dynamic severity scoring for IR incidents."""

from typing import Dict, List, Optional


SEVERITY_LEVELS = {
    "critical": 5,
    "high": 4,
    "medium": 3,
    "low": 2,
    "info": 1,
}

SEVERITY_NAMES = {v: k for k, v in SEVERITY_LEVELS.items()}

# Factors that influence severity calculation
SEVERITY_FACTORS = {
    "data_exposed": {"pii": 2, "financial": 2, "phi": 3, "credentials": 2, "internal": 1, "public": 0},
    "systems_affected": {"critical_infra": 3, "production": 2, "staging": 1, "dev": 0},
    "lateral_movement": {"confirmed": 2, "suspected": 1, "none": 0},
    "data_exfiltration": {"confirmed": 3, "suspected": 1, "none": 0},
    "business_impact": {"revenue": 2, "operations": 2, "reputation": 1, "minimal": 0},
    "regulatory": {"notifiable": 2, "potential": 1, "none": 0},
}


class SeverityManager:
    """Manage and calculate incident severity dynamically."""

    def __init__(self, base_severity: str = "medium"):
        self.base_level = SEVERITY_LEVELS.get(base_severity, 3)
        self.current_level = self.base_level
        self.bumps: List[Dict] = []
        self.factors: Dict[str, str] = {}

    @property
    def severity(self) -> str:
        """Current severity as string."""
        clamped = max(1, min(5, self.current_level))
        return SEVERITY_NAMES[clamped]

    @property
    def numeric(self) -> int:
        """Current severity as integer."""
        return max(1, min(5, self.current_level))

    def apply_bump(self, bump: int, reason: str = "", step_id: str = "") -> str:
        """Apply a severity bump from a playbook step. Returns new severity."""
        if bump == 0:
            return self.severity

        old = self.severity
        self.current_level += bump
        self.current_level = max(1, min(5, self.current_level))
        new = self.severity

        self.bumps.append({
            "from": old,
            "to": new,
            "bump": bump,
            "reason": reason,
            "step_id": step_id,
        })
        return new

    def set_factor(self, factor: str, value: str) -> None:
        """Set a severity factor for recalculation."""
        if factor in SEVERITY_FACTORS:
            if value in SEVERITY_FACTORS[factor]:
                self.factors[factor] = value

    def calculate_severity(self) -> str:
        """Calculate severity from all set factors. Updates current_level."""
        if not self.factors:
            return self.severity

        total = 0
        for factor, value in self.factors.items():
            if factor in SEVERITY_FACTORS and value in SEVERITY_FACTORS[factor]:
                total += SEVERITY_FACTORS[factor][value]

        # Map accumulated score to severity level
        if total >= 10:
            calculated = 5  # critical
        elif total >= 7:
            calculated = 4  # high
        elif total >= 4:
            calculated = 3  # medium
        elif total >= 2:
            calculated = 2  # low
        else:
            calculated = 1  # info

        # Take the higher of calculated vs current (severity only goes up from factors)
        self.current_level = max(self.current_level, calculated)
        return self.severity

    def get_history(self) -> List[Dict]:
        """Return severity change history."""
        return list(self.bumps)

    def reset(self, severity: str = "medium") -> None:
        """Reset severity to a base level."""
        self.base_level = SEVERITY_LEVELS.get(severity, 3)
        self.current_level = self.base_level
        self.bumps.clear()
        self.factors.clear()

    @staticmethod
    def compare(sev_a: str, sev_b: str) -> int:
        """Compare two severity strings. Returns +1 if a > b, -1 if a < b, 0 if equal."""
        a = SEVERITY_LEVELS.get(sev_a, 0)
        b = SEVERITY_LEVELS.get(sev_b, 0)
        return (a > b) - (a < b)
