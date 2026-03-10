"""Execute playbook step actions."""

from datetime import datetime
from typing import Callable, Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from ..models.playbook import PlaybookStep
from ..models.timeline import TimelineEvent

console = Console()


class ActionRunner:
    """Execute individual playbook step actions and log to timeline."""

    def __init__(self, operator: str = "", auto_mode: bool = False):
        self.operator = operator
        self.auto_mode = auto_mode
        self._action_handlers: Dict[str, Callable] = {
            "prompt": self._handle_prompt,
            "investigate": self._handle_investigate,
            "contain": self._handle_contain,
            "eradicate": self._handle_eradicate,
            "recover": self._handle_recover,
            "notify": self._handle_notify,
            "collect": self._handle_collect,
            "document": self._handle_document,
        }

    def execute(
        self,
        step: PlaybookStep,
        phase_name: str,
        incident_id: str,
        variables: Dict[str, str],
    ) -> TimelineEvent:
        """Execute a step action and return a timeline event."""
        handler = self._action_handlers.get(step.action)
        if not handler:
            result = f"Unknown action: {step.action}"
            console.print(f"  [red]⚠ {result}[/red]")
        else:
            result = handler(step, variables)

        return TimelineEvent.create(
            phase=phase_name,
            step_id=step.id,
            action=step.action,
            description=self._render(step.message or step.description, variables),
            operator=self.operator,
            automated=step.automated,
            result=result,
            incident_id=incident_id,
        )

    def _handle_prompt(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle prompt action — ask operator for input."""
        message = self._render(step.message, variables)
        console.print(Panel(
            message,
            title=f"[bold cyan]📋 {step.id}[/bold cyan]",
            border_style="cyan",
        ))

        if step.options:
            # Handled by DecisionEngine; just display
            return "prompt_displayed"

        if self.auto_mode:
            console.print("  [dim]Auto-mode: acknowledged[/dim]")
            return "auto_acknowledged"

        response = Prompt.ask("  [cyan]►[/cyan] Response")
        return f"operator_response: {response}"

    def _handle_investigate(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle investigate action — display investigation instructions."""
        message = self._render(step.message or step.description, variables)
        command = self._render(step.command, variables) if step.command else ""

        console.print(Panel(
            f"{message}\n\n[bold]Command/Procedure:[/bold]\n  {command}" if command else message,
            title=f"[bold yellow]🔍 INVESTIGATE: {step.id}[/bold yellow]",
            border_style="yellow",
        ))

        if step.collect:
            console.print("  [dim]Artifacts to collect:[/dim]")
            for item in step.collect:
                console.print(f"    • {item}")

        if self.auto_mode:
            return "investigation_noted"

        notes = Prompt.ask("  [yellow]►[/yellow] Investigation notes (or Enter to skip)", default="")
        return f"investigated: {notes}" if notes else "investigation_noted"

    def _handle_contain(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle contain action — simulated containment with logging."""
        target = self._render(step.target, variables) if step.target else "N/A"
        contain_type = step.type or "general"

        actions = {
            "network_isolate": f"🔒 Network isolation initiated for {target}",
            "disable_account": f"🔒 Account disabled: {target}",
            "block_ip": f"🔒 IP blocked at perimeter: {target}",
            "block_domain": f"🔒 Domain blocked: {target}",
            "quarantine_file": f"🔒 File quarantined: {target}",
            "disable_service": f"🔒 Service disabled: {target}",
            "revoke_session": f"🔒 Sessions revoked for: {target}",
            "block_c2": f"🔒 C2 communication blocked: {target}",
        }

        action_msg = actions.get(contain_type, f"🔒 Containment action ({contain_type}): {target}")

        console.print(Panel(
            f"{action_msg}\n\n[dim]Type: {contain_type} | Target: {target}[/dim]",
            title=f"[bold red]🛡️ CONTAIN: {step.id}[/bold red]",
            border_style="red",
        ))

        if not self.auto_mode:
            confirm = Prompt.ask(
                "  [red]►[/red] Execute containment?",
                choices=["yes", "no", "skip"],
                default="yes",
            )
            if confirm == "no":
                return f"containment_declined: {contain_type} on {target}"
            if confirm == "skip":
                return f"containment_skipped: {contain_type} on {target}"

        console.print(f"  [green]✓ Containment executed (simulated)[/green]")
        return f"contained: {contain_type} on {target}"

    def _handle_eradicate(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle eradicate action — remove threat artifacts."""
        message = self._render(step.message or step.description, variables)
        target = self._render(step.target, variables) if step.target else ""

        console.print(Panel(
            f"{message}" + (f"\n[bold]Target:[/bold] {target}" if target else ""),
            title=f"[bold magenta]🗑️ ERADICATE: {step.id}[/bold magenta]",
            border_style="magenta",
        ))

        if self.auto_mode:
            return f"eradication_executed: {step.type or 'general'}"

        confirm = Prompt.ask(
            "  [magenta]►[/magenta] Confirm eradication complete?",
            choices=["done", "partial", "skip"],
            default="done",
        )
        return f"eradication_{confirm}: {step.type or 'general'}"

    def _handle_recover(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle recover action — restore systems and services."""
        message = self._render(step.message or step.description, variables)

        console.print(Panel(
            message,
            title=f"[bold green]♻️ RECOVER: {step.id}[/bold green]",
            border_style="green",
        ))

        if self.auto_mode:
            return "recovery_executed"

        status = Prompt.ask(
            "  [green]►[/green] Recovery status",
            choices=["complete", "in_progress", "failed", "skip"],
            default="complete",
        )
        return f"recovery_{status}"

    def _handle_notify(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle notify action — send notifications to teams."""
        message = self._render(step.message or step.description, variables)
        recipients = step.notify or []

        console.print(Panel(
            f"{message}\n\n[bold]Recipients:[/bold] {', '.join(recipients) if recipients else 'N/A'}",
            title=f"[bold blue]📢 NOTIFY: {step.id}[/bold blue]",
            border_style="blue",
        ))

        for recipient in recipients:
            console.print(f"  [blue]→[/blue] Notification queued: {recipient}")

        return f"notified: {', '.join(recipients)}"

    def _handle_collect(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle collect action — gather evidence artifacts."""
        message = self._render(step.message or step.description, variables)
        artifacts = step.collect or []

        console.print(Panel(
            f"{message}\n\n[bold]Artifacts to collect:[/bold]",
            title=f"[bold cyan]📦 COLLECT: {step.id}[/bold cyan]",
            border_style="cyan",
        ))

        collected = []
        for artifact in artifacts:
            console.print(f"  [cyan]•[/cyan] {artifact}")
            collected.append(artifact)

        if not self.auto_mode and not artifacts:
            artifact_input = Prompt.ask(
                "  [cyan]►[/cyan] Artifact description (or Enter to skip)",
                default="",
            )
            if artifact_input:
                collected.append(artifact_input)

        return f"collected: {', '.join(collected)}" if collected else "collection_noted"

    def _handle_document(self, step: PlaybookStep, variables: Dict[str, str]) -> str:
        """Handle document action — record findings and observations."""
        message = self._render(step.message or step.description, variables)

        console.print(Panel(
            message,
            title=f"[bold white]📝 DOCUMENT: {step.id}[/bold white]",
            border_style="white",
        ))

        if self.auto_mode:
            return "documented"

        notes = Prompt.ask(
            "  [white]►[/white] Documentation notes",
            default="Acknowledged",
        )
        return f"documented: {notes}"

    @staticmethod
    def _render(text: str, variables: Dict[str, str]) -> str:
        """Replace {{variable}} placeholders."""
        if not text:
            return ""
        result = text
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", value or f"<{key}>")
        return result
