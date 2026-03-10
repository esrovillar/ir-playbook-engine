"""Decision engine for playbook step branching."""

from typing import Callable, Dict, Optional, Tuple

from rich.console import Console
from rich.prompt import Prompt

from ..models.playbook import PlaybookStep

console = Console()


class DecisionEngine:
    """Handle conditional branching in playbook execution."""

    def __init__(self, auto_mode: bool = False):
        self.auto_mode = auto_mode
        self.decisions: list = []

    def evaluate_step(
        self, step: PlaybookStep, variables: Dict[str, str]
    ) -> Tuple[str, str]:
        """
        Evaluate a step's branching logic.
        Returns (next_step_id, decision_value).
        If no branching, returns ("", "").
        """
        if step.action == "prompt" and step.options:
            choice = self._prompt_operator(step, variables)
            next_step = self._resolve_branch(step, choice)
            self.decisions.append({
                "step_id": step.id,
                "choice": choice,
                "next_step": next_step,
            })
            return next_step, choice

        return "", ""

    def _prompt_operator(
        self, step: PlaybookStep, variables: Dict[str, str]
    ) -> str:
        """Prompt the operator for a decision."""
        message = self._render_message(step.message, variables)

        if self.auto_mode:
            # In auto mode, pick the first option
            choice = step.options[0] if step.options else "confirmed"
            console.print(
                f"  [dim]Auto-mode decision:[/dim] [yellow]{choice}[/yellow]"
            )
            return choice

        console.print(f"\n  [bold cyan]Decision Required[/bold cyan]")
        console.print(f"  {message}")
        options_str = " / ".join(
            f"[bold]{opt}[/bold]" for opt in step.options
        )
        console.print(f"  Options: {options_str}")

        while True:
            choice = Prompt.ask(
                "  [cyan]►[/cyan] Your decision",
                choices=step.options,
                default=step.options[0] if step.options else None,
            )
            if choice in step.options:
                return choice
            console.print(f"  [red]Invalid choice. Select from: {step.options}[/red]")

    def _resolve_branch(self, step: PlaybookStep, choice: str) -> str:
        """Resolve which step to jump to based on the decision."""
        branch_map = {
            "confirmed": step.on_confirmed,
            "false_positive": step.on_false_positive,
            "yes": step.on_yes,
            "no": step.on_no,
        }

        # Direct match
        if choice in branch_map and branch_map[choice]:
            return branch_map[choice]

        # Try on_yes/on_no for confirmed/denied
        if choice in ("confirmed", "yes") and step.on_yes:
            return step.on_yes
        if choice in ("false_positive", "no", "denied") and step.on_no:
            return step.on_no

        # No branching defined — continue sequentially
        return ""

    def _render_message(self, message: str, variables: Dict[str, str]) -> str:
        """Replace {{variable}} placeholders in messages."""
        result = message
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", value or f"<{key}>")
        return result

    def get_history(self) -> list:
        """Return decision history."""
        return list(self.decisions)
