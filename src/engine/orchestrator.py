"""Main orchestrator — wires together all engine components."""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..models.incident import Incident
from ..models.playbook import Playbook, PlaybookPhase, PlaybookStep
from ..models.timeline import TimelineEvent
from .action_runner import ActionRunner
from .decision_engine import DecisionEngine
from .playbook_loader import PlaybookLoader
from .severity import SeverityManager
from ..storage.database import IncidentDatabase

console = Console()


class Orchestrator:
    """Main IR playbook execution engine."""

    def __init__(
        self,
        playbook_dir: str = "playbooks",
        db_path: str = "incidents.db",
        operator: str = "",
        auto_mode: bool = False,
    ):
        self.loader = PlaybookLoader(playbook_dir)
        self.db = IncidentDatabase(db_path)
        self.operator = operator
        self.auto_mode = auto_mode

    def start_incident(
        self,
        playbook_id: str,
        severity: str = "medium",
        operator: str = "",
        variables: Optional[Dict[str, str]] = None,
    ) -> Incident:
        """Create a new incident from a playbook."""
        # Find playbook
        playbook = self.loader.get_by_name(playbook_id)
        if not playbook:
            self.loader.load_all()
            playbook = self.loader.get_by_name(playbook_id)
        if not playbook:
            raise ValueError(f"Playbook not found: {playbook_id}")

        # Generate incident ID
        existing = self.db.list_incidents()
        year = datetime.now().year
        seq = len([i for i in existing if str(year) in i["id"]]) + 1
        inc_id = Incident.generate_id(year, seq)

        op = operator or self.operator or "unknown"

        # Create incident
        incident = Incident(
            id=inc_id,
            playbook_id=playbook.id,
            severity=severity or playbook.severity,
            operator=op,
            variables={**playbook.variables, **(variables or {})},
        )

        if playbook.phases:
            incident.current_phase = playbook.phases[0].id
            if playbook.phases[0].steps:
                incident.current_step = playbook.phases[0].steps[0].id

        # Log creation
        event = TimelineEvent.create(
            phase="initialization",
            step_id="incident_created",
            action="document",
            description=f"Incident {inc_id} created using playbook {playbook.name}",
            operator=op,
            incident_id=inc_id,
        )
        incident.add_timeline_event(event)

        # Save
        self.db.save_incident(incident)
        self.db.save_timeline_event(event)

        console.print(Panel(
            f"[bold]Incident ID:[/bold] {inc_id}\n"
            f"[bold]Playbook:[/bold] {playbook.name}\n"
            f"[bold]Severity:[/bold] {severity}\n"
            f"[bold]Operator:[/bold] {op}\n"
            f"[bold]Phases:[/bold] {len(playbook.phases)} | "
            f"[bold]Steps:[/bold] {playbook.total_steps}",
            title="[bold green]🚨 Incident Created[/bold green]",
            border_style="green",
        ))

        return incident

    def run_interactive(
        self,
        incident_id: str,
    ) -> None:
        """Run an incident interactively through all playbook steps."""
        incident = self._load_incident(incident_id)
        playbook = self._load_playbook(incident.playbook_id)

        severity_mgr = SeverityManager(incident.severity)
        decision_engine = DecisionEngine(auto_mode=self.auto_mode)
        action_runner = ActionRunner(
            operator=incident.operator, auto_mode=self.auto_mode
        )

        console.print(Panel(
            f"[bold]Incident:[/bold] {incident.id}\n"
            f"[bold]Playbook:[/bold] {playbook.name}\n"
            f"[bold]Starting Phase:[/bold] {incident.current_phase}\n"
            f"[bold]Mode:[/bold] {'Auto' if self.auto_mode else 'Interactive'}",
            title="[bold cyan]▶ Starting Playbook Execution[/bold cyan]",
            border_style="cyan",
        ))

        # Find starting position
        started = False
        for phase in playbook.phases:
            if not started and incident.current_phase and phase.id != incident.current_phase:
                continue
            started = True

            console.rule(f"[bold]{phase.name}[/bold] ({phase.id})")
            incident.current_phase = phase.id
            incident.update_status(self._phase_to_status(phase.id))

            skip_to: Optional[str] = None

            for step in phase.steps:
                if skip_to:
                    if step.id != skip_to:
                        continue
                    skip_to = None

                incident.current_step = step.id
                console.print(f"\n[bold]Step:[/bold] {step.id} ({step.action})")

                # Execute action
                event = action_runner.execute(
                    step, phase.name, incident.id, incident.variables
                )
                incident.add_timeline_event(event)
                self.db.save_timeline_event(event)

                # Handle severity bumps
                if step.severity_bump:
                    new_sev = severity_mgr.apply_bump(
                        step.severity_bump,
                        reason=f"Step {step.id}",
                        step_id=step.id,
                    )
                    incident.update_severity(new_sev)
                    console.print(
                        f"  [yellow]⚡ Severity → {new_sev.upper()}[/yellow]"
                    )

                # Handle branching decisions
                if step.action == "prompt" and step.options:
                    next_step, choice = decision_engine.evaluate_step(
                        step, incident.variables
                    )
                    if next_step:
                        skip_to = next_step
                        console.print(
                            f"  [dim]Branching to: {next_step}[/dim]"
                        )

                # Save progress
                self.db.save_incident(incident)

        # Complete
        incident.update_status("recovered")
        final_event = TimelineEvent.create(
            phase="completion",
            step_id="playbook_complete",
            action="document",
            description=f"Playbook execution completed for {incident.id}",
            operator=incident.operator,
            incident_id=incident.id,
        )
        incident.add_timeline_event(final_event)
        self.db.save_incident(incident)
        self.db.save_timeline_event(final_event)

        console.print(Panel(
            f"[bold]Incident:[/bold] {incident.id}\n"
            f"[bold]Final Severity:[/bold] {incident.severity}\n"
            f"[bold]Timeline Events:[/bold] {len(incident.timeline_events)}\n"
            f"[bold]Status:[/bold] {incident.status}",
            title="[bold green]✅ Playbook Execution Complete[/bold green]",
            border_style="green",
        ))

    def run_step(
        self, incident_id: str, step_id: str
    ) -> TimelineEvent:
        """Run a single step within an incident."""
        incident = self._load_incident(incident_id)
        playbook = self._load_playbook(incident.playbook_id)

        step = playbook.get_step(step_id)
        if not step:
            raise ValueError(f"Step not found: {step_id}")

        phase = playbook.get_phase_for_step(step_id)
        action_runner = ActionRunner(
            operator=incident.operator, auto_mode=self.auto_mode
        )

        event = action_runner.execute(
            step, phase.name if phase else "unknown", incident.id, incident.variables
        )
        incident.add_timeline_event(event)
        incident.current_step = step_id
        if phase:
            incident.current_phase = phase.id

        self.db.save_incident(incident)
        self.db.save_timeline_event(event)
        return event

    def get_status(self, incident_id: str) -> Dict:
        """Get current incident status."""
        incident = self._load_incident(incident_id)
        playbook = self._load_playbook(incident.playbook_id)

        return {
            "id": incident.id,
            "playbook": playbook.name if playbook else incident.playbook_id,
            "status": incident.status,
            "severity": incident.severity,
            "current_phase": incident.current_phase,
            "current_step": incident.current_step,
            "operator": incident.operator,
            "timeline_events": len(incident.timeline_events),
            "affected_hosts": incident.affected_hosts,
            "affected_users": incident.affected_users,
            "created_at": incident.created_at,
            "updated_at": incident.updated_at,
        }

    def close_incident(self, incident_id: str, notes: str = "") -> Incident:
        """Close an incident."""
        incident = self._load_incident(incident_id)
        incident.update_status("closed")
        if notes:
            incident.notes = notes

        event = TimelineEvent.create(
            phase="closure",
            step_id="incident_closed",
            action="document",
            description=f"Incident {incident_id} closed. {notes}",
            operator=incident.operator,
            incident_id=incident_id,
        )
        incident.add_timeline_event(event)

        self.db.save_incident(incident)
        self.db.save_timeline_event(event)

        console.print(Panel(
            f"[bold]Incident:[/bold] {incident.id}\n"
            f"[bold]Closed at:[/bold] {incident.closed_at}\n"
            f"[bold]Notes:[/bold] {notes or 'N/A'}",
            title="[bold red]🔒 Incident Closed[/bold red]",
            border_style="red",
        ))
        return incident

    def list_incidents(self) -> List[Dict]:
        """List all incidents."""
        return self.db.list_incidents()

    def _load_incident(self, incident_id: str) -> Incident:
        """Load an incident from the database."""
        data = self.db.get_incident(incident_id)
        if not data:
            raise ValueError(f"Incident not found: {incident_id}")
        return Incident.from_dict(data)

    def _load_playbook(self, playbook_id: str) -> Optional[Playbook]:
        """Load a playbook by ID."""
        pb = self.loader.get_by_name(playbook_id)
        if not pb:
            self.loader.load_all()
            pb = self.loader.get_by_name(playbook_id)
        return pb

    @staticmethod
    def _phase_to_status(phase_id: str) -> str:
        """Map phase ID to incident status."""
        mapping = {
            "identification": "identified",
            "detection": "identified",
            "containment": "contained",
            "eradication": "eradicated",
            "recovery": "recovered",
            "lessons_learned": "recovered",
            "post_incident": "recovered",
        }
        return mapping.get(phase_id, "identified")
