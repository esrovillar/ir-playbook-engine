"""CLI entry point for IR Playbook Engine."""

import os
import sys
from pathlib import Path

import click
import yaml
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# Resolve project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PLAYBOOK_DIR = PROJECT_ROOT / "playbooks"
DB_PATH = str(PROJECT_ROOT / "incidents.db")
EVIDENCE_DIR = str(PROJECT_ROOT / "evidence")
REPORTS_DIR = str(PROJECT_ROOT / "reports")

console = Console()


def _get_orchestrator(auto_mode: bool = False, operator: str = ""):
    from ..engine.orchestrator import Orchestrator
    return Orchestrator(
        playbook_dir=str(PLAYBOOK_DIR),
        db_path=DB_PATH,
        operator=operator,
        auto_mode=auto_mode,
    )


def _get_loader():
    from ..engine.playbook_loader import PlaybookLoader
    return PlaybookLoader(str(PLAYBOOK_DIR))


@click.group()
@click.version_option(version="1.0.0", prog_name="ir-engine")
def cli():
    """IR Playbook Engine — Incident Response Automation Framework."""
    pass


# ── Playbooks ──────────────────────────────────────────────────

@cli.group()
def playbooks():
    """Manage IR playbooks."""
    pass


@playbooks.command("list")
def playbooks_list():
    """List all available playbooks."""
    loader = _get_loader()
    try:
        pbs = loader.load_all()
    except FileNotFoundError:
        console.print("[red]Playbook directory not found.[/red]")
        sys.exit(1)

    if not pbs:
        console.print("[yellow]No playbooks found.[/yellow]")
        return

    table = Table(title="Available IR Playbooks", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Name", style="bold")
    table.add_column("Severity", justify="center")
    table.add_column("Phases", justify="center")
    table.add_column("Steps", justify="center")
    table.add_column("Framework", style="dim")

    severity_colors = {
        "critical": "red", "high": "yellow", "medium": "blue",
        "low": "green", "info": "dim",
    }

    for pb in pbs:
        sev = pb.severity
        color = severity_colors.get(sev, "white")
        table.add_row(
            pb.id,
            pb.name,
            f"[{color}]{sev.upper()}[/{color}]",
            str(len(pb.phases)),
            str(pb.total_steps),
            pb.framework,
        )

    console.print(table)


@playbooks.command("show")
@click.argument("name")
def playbooks_show(name: str):
    """Show details of a specific playbook."""
    loader = _get_loader()
    loader.load_all()
    pb = loader.get_by_name(name)

    if not pb:
        console.print(f"[red]Playbook not found: {name}[/red]")
        sys.exit(1)

    console.print(Panel(
        f"[bold]ID:[/bold] {pb.id}\n"
        f"[bold]Name:[/bold] {pb.name}\n"
        f"[bold]Version:[/bold] {pb.version}\n"
        f"[bold]Severity:[/bold] {pb.severity.upper()}\n"
        f"[bold]Framework:[/bold] {pb.framework}\n"
        f"[bold]Author:[/bold] {pb.author}\n"
        f"[bold]Description:[/bold] {pb.description}\n"
        f"[bold]Triggers:[/bold] {', '.join(pb.triggers) if pb.triggers else 'N/A'}",
        title=f"[bold cyan]📋 {pb.name}[/bold cyan]",
        border_style="cyan",
    ))

    for phase in pb.phases:
        table = Table(title=f"Phase: {phase.name}", show_lines=True)
        table.add_column("Step ID", style="cyan", no_wrap=True)
        table.add_column("Action", style="bold")
        table.add_column("Description")
        table.add_column("Sev Bump", justify="center")

        for step in phase.steps:
            bump = ""
            if step.severity_bump > 0:
                bump = f"[red]+{step.severity_bump}[/red]"
            elif step.severity_bump < 0:
                bump = f"[green]{step.severity_bump}[/green]"

            desc = step.message or step.description or step.command or ""
            if len(desc) > 80:
                desc = desc[:77] + "..."

            table.add_row(step.id, step.action, desc, bump)

        console.print(table)


# ── Incidents ──────────────────────────────────────────────────

@cli.group()
def incident():
    """Manage incidents."""
    pass


@incident.command("start")
@click.option("--playbook", "-p", required=True, help="Playbook ID or name")
@click.option("--severity", "-s", default="medium",
              type=click.Choice(["critical", "high", "medium", "low", "info"]))
@click.option("--operator", "-o", default="", help="Operator name")
def incident_start(playbook: str, severity: str, operator: str):
    """Start a new incident with a playbook."""
    orch = _get_orchestrator(operator=operator)
    try:
        inc = orch.start_incident(playbook, severity=severity, operator=operator)
        console.print(f"\n[green]✓ Incident {inc.id} created successfully.[/green]")
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@incident.command("status")
@click.option("--id", "incident_id", required=True, help="Incident ID")
def incident_status(incident_id: str):
    """Show incident status."""
    orch = _get_orchestrator()
    try:
        status = orch.get_status(incident_id)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)

    console.print(Panel(
        "\n".join(f"[bold]{k}:[/bold] {v}" for k, v in status.items()),
        title=f"[bold cyan]📊 Incident {incident_id}[/bold cyan]",
        border_style="cyan",
    ))


@incident.command("list")
@click.option("--status", "-s", default=None, help="Filter by status")
def incident_list(status: str):
    """List all incidents."""
    orch = _get_orchestrator()
    incidents = orch.list_incidents()

    if status:
        incidents = [i for i in incidents if i.get("status") == status]

    if not incidents:
        console.print("[yellow]No incidents found.[/yellow]")
        return

    table = Table(title="Incidents", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Playbook")
    table.add_column("Severity", justify="center")
    table.add_column("Status", justify="center")
    table.add_column("Operator")
    table.add_column("Created", style="dim")

    for inc in incidents:
        table.add_row(
            inc["id"],
            inc["playbook_id"],
            inc.get("severity", "").upper(),
            inc.get("status", ""),
            inc.get("operator", ""),
            inc.get("created_at", "")[:19],
        )

    console.print(table)


@incident.command("run")
@click.option("--id", "incident_id", required=True, help="Incident ID")
@click.option("--auto", is_flag=True, help="Auto-mode (skip prompts)")
def incident_run(incident_id: str, auto: bool):
    """Run an incident through its playbook interactively."""
    orch = _get_orchestrator(auto_mode=auto)
    try:
        orch.run_interactive(incident_id)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@incident.command("close")
@click.option("--id", "incident_id", required=True, help="Incident ID")
@click.option("--notes", "-n", default="", help="Closing notes")
def incident_close(incident_id: str, notes: str):
    """Close an incident."""
    orch = _get_orchestrator()
    try:
        orch.close_incident(incident_id, notes=notes)
        console.print(f"[green]✓ Incident {incident_id} closed.[/green]")
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


# ── Reports ────────────────────────────────────────────────────

@cli.group()
def report():
    """Generate incident reports."""
    pass


@report.command("generate")
@click.option("--id", "incident_id", required=True, help="Incident ID")
@click.option("--format", "fmt", default="executive",
              type=click.Choice(["executive", "technical", "both"]))
def report_generate(incident_id: str, fmt: str):
    """Generate an incident report."""
    from ..storage.database import IncidentDatabase
    from ..reporting.executive_report import ExecutiveReportGenerator
    from ..reporting.technical_report import TechnicalReportGenerator

    db = IncidentDatabase(DB_PATH)
    inc_data = db.get_incident(incident_id)
    if not inc_data:
        console.print(f"[red]Incident not found: {incident_id}[/red]")
        sys.exit(1)

    timeline = db.get_timeline(incident_id)
    evidence = db.get_evidence(incident_id)

    if fmt in ("executive", "both"):
        gen = ExecutiveReportGenerator(REPORTS_DIR)
        path = gen.generate(incident_id, inc_data, timeline, evidence)
        console.print(f"[green]✓ Executive report: {REPORTS_DIR}/{incident_id}_executive.md[/green]")

    if fmt in ("technical", "both"):
        gen = TechnicalReportGenerator(REPORTS_DIR)
        path = gen.generate(incident_id, inc_data, timeline, evidence)
        console.print(f"[green]✓ Technical report: {REPORTS_DIR}/{incident_id}_technical.md[/green]")


@report.command("timeline")
@click.option("--id", "incident_id", required=True, help="Incident ID")
def report_timeline(incident_id: str):
    """Generate an incident timeline."""
    from ..storage.database import IncidentDatabase
    from ..reporting.timeline_gen import TimelineGenerator

    db = IncidentDatabase(DB_PATH)
    inc_data = db.get_incident(incident_id)
    if not inc_data:
        console.print(f"[red]Incident not found: {incident_id}[/red]")
        sys.exit(1)

    timeline = db.get_timeline(incident_id)
    gen = TimelineGenerator(REPORTS_DIR)
    gen.generate(incident_id, inc_data, timeline)
    console.print(f"[green]✓ Timeline: {REPORTS_DIR}/{incident_id}_timeline.md[/green]")


def main():
    cli()


if __name__ == "__main__":
    main()
