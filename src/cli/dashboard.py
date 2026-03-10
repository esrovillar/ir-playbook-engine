"""Rich dashboard for incident statistics."""

from pathlib import Path
from typing import Dict, List

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..storage.database import IncidentDatabase

console = Console()


class Dashboard:
    """Rich terminal dashboard for IR incident overview."""

    def __init__(self, db_path: str = "incidents.db"):
        self.db = IncidentDatabase(db_path)

    def render(self) -> None:
        """Render the full dashboard to the terminal."""
        incidents = self.db.list_incidents()

        console.clear()
        console.print(Panel(
            "[bold white]IR Playbook Engine — Incident Dashboard[/bold white]",
            style="bold cyan",
        ))

        # Stats overview
        self._render_stats(incidents)
        console.print()

        # Active incidents
        active = [i for i in incidents if i.get("status") not in ("closed",)]
        if active:
            self._render_active_incidents(active)
            console.print()

        # Recent closed
        closed = [i for i in incidents if i.get("status") == "closed"][:5]
        if closed:
            self._render_closed_incidents(closed)
            console.print()

        # Severity breakdown
        self._render_severity_breakdown(incidents)

    def _render_stats(self, incidents: List[Dict]) -> None:
        """Render high-level statistics."""
        total = len(incidents)
        active = len([i for i in incidents if i["status"] != "closed"])
        closed = total - active

        severity_counts = {}
        for inc in incidents:
            sev = inc.get("severity", "unknown")
            severity_counts[sev] = severity_counts.get(sev, 0) + 1

        critical = severity_counts.get("critical", 0)
        high = severity_counts.get("high", 0)

        table = Table(show_header=False, box=None, padding=(0, 3))
        table.add_column(justify="center")
        table.add_column(justify="center")
        table.add_column(justify="center")
        table.add_column(justify="center")
        table.add_column(justify="center")

        table.add_row(
            f"[bold]{total}[/bold]\nTotal",
            f"[bold green]{active}[/bold green]\nActive",
            f"[bold dim]{closed}[/bold dim]\nClosed",
            f"[bold red]{critical}[/bold red]\nCritical",
            f"[bold yellow]{high}[/bold yellow]\nHigh",
        )

        console.print(Panel(table, title="[bold]📊 Overview[/bold]", border_style="blue"))

    def _render_active_incidents(self, incidents: List[Dict]) -> None:
        """Render active incidents table."""
        table = Table(title="🔴 Active Incidents", show_lines=True)
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Playbook")
        table.add_column("Severity", justify="center")
        table.add_column("Status", justify="center")
        table.add_column("Phase")
        table.add_column("Operator")

        sev_colors = {
            "critical": "bold red",
            "high": "yellow",
            "medium": "blue",
            "low": "green",
            "info": "dim",
        }

        for inc in incidents:
            sev = inc.get("severity", "")
            color = sev_colors.get(sev, "white")
            table.add_row(
                inc["id"],
                inc["playbook_id"],
                f"[{color}]{sev.upper()}[/{color}]",
                inc.get("status", ""),
                inc.get("current_phase", ""),
                inc.get("operator", ""),
            )

        console.print(table)

    def _render_closed_incidents(self, incidents: List[Dict]) -> None:
        """Render recently closed incidents."""
        table = Table(title="✅ Recently Closed", show_lines=True)
        table.add_column("ID", style="dim cyan", no_wrap=True)
        table.add_column("Playbook")
        table.add_column("Severity", justify="center")
        table.add_column("Closed At", style="dim")

        for inc in incidents:
            table.add_row(
                inc["id"],
                inc["playbook_id"],
                inc.get("severity", "").upper(),
                inc.get("closed_at", "N/A")[:19],
            )

        console.print(table)

    def _render_severity_breakdown(self, incidents: List[Dict]) -> None:
        """Render severity distribution."""
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for inc in incidents:
            sev = inc.get("severity", "info")
            if sev in counts:
                counts[sev] += 1

        total = max(sum(counts.values()), 1)
        bars = []
        colors = {"critical": "red", "high": "yellow", "medium": "blue", "low": "green", "info": "dim"}

        for sev, count in counts.items():
            bar_len = int((count / total) * 30)
            bar = "█" * bar_len + "░" * (30 - bar_len)
            color = colors[sev]
            bars.append(f"  [{color}]{sev.upper():>10}[/{color}] [{color}]{bar}[/{color}] {count}")

        console.print(Panel(
            "\n".join(bars),
            title="[bold]📈 Severity Distribution[/bold]",
            border_style="blue",
        ))
