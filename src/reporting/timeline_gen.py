"""Generate Markdown incident timelines."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class TimelineGenerator:
    """Generate formatted incident timelines in Markdown."""

    def __init__(self, reports_dir: str = "reports"):
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        incident_id: str,
        incident_data: Dict,
        timeline_events: List[Dict],
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a Markdown timeline and return the content."""
        lines = [
            f"# Incident Timeline — {incident_id}",
            "",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Playbook:** {incident_data.get('playbook_id', 'N/A')}",
            f"**Severity:** {incident_data.get('severity', 'N/A').upper()}",
            f"**Status:** {incident_data.get('status', 'N/A')}",
            f"**Operator:** {incident_data.get('operator', 'N/A')}",
            "",
            "---",
            "",
        ]

        if not timeline_events:
            lines.append("_No timeline events recorded._")
        else:
            # Group by phase
            phases: Dict[str, List[Dict]] = {}
            for event in timeline_events:
                phase = event.get("phase", "unknown")
                phases.setdefault(phase, []).append(event)

            for phase_name, events in phases.items():
                lines.append(f"## Phase: {phase_name.replace('_', ' ').title()}")
                lines.append("")
                lines.append("| Timestamp | Step | Action | Description | Result |")
                lines.append("|-----------|------|--------|-------------|--------|")

                for ev in events:
                    ts = ev.get("timestamp", "")
                    if ts:
                        try:
                            dt = datetime.fromisoformat(ts)
                            ts = dt.strftime("%Y-%m-%d %H:%M:%S")
                        except (ValueError, TypeError):
                            pass
                    step = ev.get("step_id", "")
                    action = ev.get("action", "")
                    desc = ev.get("description", "").replace("|", "\\|")
                    result = ev.get("result", "").replace("|", "\\|")
                    lines.append(f"| {ts} | {step} | {action} | {desc} | {result} |")

                lines.append("")

        content = "\n".join(lines)

        # Write to file
        if output_path:
            out = Path(output_path)
        else:
            out = self.reports_dir / f"{incident_id}_timeline.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")

        return content
