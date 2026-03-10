"""Generate detailed technical incident reports."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class TechnicalReportGenerator:
    """Generate detailed technical IR reports."""

    def __init__(self, reports_dir: str = "reports"):
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        incident_id: str,
        incident_data: Dict,
        timeline_events: List[Dict],
        evidence_items: List[Dict],
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a detailed technical report in Markdown."""
        severity = incident_data.get("severity", "unknown").upper()
        status = incident_data.get("status", "unknown")
        playbook = incident_data.get("playbook_id", "N/A")
        operator = incident_data.get("operator", "N/A")
        created = incident_data.get("created_at", "")
        closed = incident_data.get("closed_at", "")
        hosts = incident_data.get("affected_hosts", [])
        users = incident_data.get("affected_users", [])
        variables = incident_data.get("variables", {})
        notes = incident_data.get("notes", "")

        lines = [
            f"# Technical Incident Report — {incident_id}",
            "",
            f"**Classification:** {severity} | **Status:** {status.title()} | "
            f"**Framework:** NIST 800-61",
            "",
            f"**Report Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Prepared By:** {operator}",
            "",
            "---",
            "",
            "## 1. Incident Overview",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| Incident ID | `{incident_id}` |",
            f"| Playbook | {playbook} |",
            f"| Severity | {severity} |",
            f"| Status | {status.title()} |",
            f"| Created | {created} |",
            f"| Closed | {closed or 'Ongoing'} |",
            f"| Lead Responder | {operator} |",
            "",
        ]

        # Variables / IOCs
        if variables:
            lines.extend([
                "## 2. Incident Variables & IOCs",
                "",
                "| Variable | Value |",
                "|----------|-------|",
            ])
            for k, v in variables.items():
                lines.append(f"| `{k}` | {v or '_not set_'} |")
            lines.append("")

        # Affected scope
        lines.extend([
            "## 3. Affected Scope",
            "",
            "### Affected Hosts",
            "",
        ])
        if hosts:
            for h in hosts:
                lines.append(f"- `{h}`")
        else:
            lines.append("_No hosts recorded._")

        lines.extend(["", "### Affected Users", ""])
        if users:
            for u in users:
                lines.append(f"- `{u}`")
        else:
            lines.append("_No users recorded._")
        lines.append("")

        # Detailed timeline
        lines.extend([
            "## 4. Detailed Timeline",
            "",
        ])
        if timeline_events:
            # Group by phase
            phases: Dict[str, List[Dict]] = {}
            for ev in timeline_events:
                phase = ev.get("phase", "unknown")
                phases.setdefault(phase, []).append(ev)

            for phase_name, events in phases.items():
                lines.append(f"### {phase_name.replace('_', ' ').title()}")
                lines.append("")
                for ev in events:
                    ts = ev.get("timestamp", "")
                    try:
                        ts = datetime.fromisoformat(ts).strftime("%Y-%m-%d %H:%M:%S")
                    except (ValueError, TypeError):
                        pass
                    auto = " 🤖" if ev.get("automated") else ""
                    lines.append(
                        f"- **{ts}** | `{ev.get('step_id', '')}` "
                        f"({ev.get('action', '')}){auto}"
                    )
                    desc = ev.get("description", "")
                    if desc:
                        lines.append(f"  - {desc}")
                    result = ev.get("result", "")
                    if result:
                        lines.append(f"  - **Result:** {result}")
                    lines.append("")
        else:
            lines.append("_No timeline events recorded._\n")

        # Evidence catalog
        lines.extend([
            "## 5. Evidence Catalog",
            "",
        ])
        if evidence_items:
            lines.extend([
                "| ID | Type | Description | SHA256 | Collected By |",
                "|----|------|-------------|--------|-------------|",
            ])
            for ev in evidence_items:
                sha = ev.get("hash_sha256", "")
                sha_short = f"`{sha[:16]}...`" if len(sha) > 16 else f"`{sha}`"
                lines.append(
                    f"| {ev.get('id', '')} | {ev.get('type', '')} | "
                    f"{ev.get('description', '')} | {sha_short} | "
                    f"{ev.get('collected_by', '')} |"
                )
            lines.append("")
        else:
            lines.append("_No evidence collected._\n")

        # Analysis & findings
        lines.extend([
            "## 6. Analysis & Findings",
            "",
            "_To be completed by the incident lead._",
            "",
            "### Root Cause",
            "",
            "_TBD_",
            "",
            "### Attack Vector",
            "",
            "_TBD_",
            "",
            "### MITRE ATT&CK Mapping",
            "",
            "| Tactic | Technique | ID |",
            "|--------|-----------|-----|",
            "| | | |",
            "",
        ])

        # Containment effectiveness
        contain_events = [e for e in timeline_events if e.get("action") == "contain"]
        if contain_events:
            lines.extend([
                "## 7. Containment Effectiveness",
                "",
            ])
            for ev in contain_events:
                lines.append(f"- **{ev.get('step_id', '')}:** {ev.get('result', 'N/A')}")
            lines.append("")

        # Remediation & recovery
        lines.extend([
            "## 8. Remediation & Recovery",
            "",
            "_To be completed during post-incident review._",
            "",
        ])

        # Lessons learned
        lines.extend([
            "## 9. Lessons Learned",
            "",
            "| Area | Finding | Recommendation |",
            "|------|---------|----------------|",
            "| Detection | | |",
            "| Response | | |",
            "| Communication | | |",
            "| Tooling | | |",
            "",
        ])

        if notes:
            lines.extend([
                "## 10. Analyst Notes",
                "",
                notes,
                "",
            ])

        lines.extend([
            "---",
            "",
            f"*Generated by IR Playbook Engine — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        ])

        content = "\n".join(lines)

        if output_path:
            out = Path(output_path)
        else:
            out = self.reports_dir / f"{incident_id}_technical.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")

        return content
