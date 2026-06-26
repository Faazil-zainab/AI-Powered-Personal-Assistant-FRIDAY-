"""workflow_agent.py
Autonomous multi-step workflow execution for FRIDAY.
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List


@dataclass
class WorkflowStep:
    """Represents one executable workflow step."""

    title: str
    action: str
    params: Dict[str, str] = field(default_factory=dict)


@dataclass
class WorkflowResult:
    """Final workflow execution details."""

    success: bool
    summary: str
    step_logs: List[str]


class WorkflowAgent:
    """Executes workflow steps using registered action handlers."""

    def __init__(self):
        self._action_handlers: Dict[str, Callable[[Dict[str, str]], str]] = {}

    def register_action(self, action_name: str, handler: Callable[[Dict[str, str]], str]) -> None:
        """Register an action function for workflow execution."""
        self._action_handlers[action_name.strip().lower()] = handler

    def execute(self, steps: List[WorkflowStep]) -> WorkflowResult:
        """Execute given workflow steps and return detailed result."""
        logs: List[str] = []

        for index, step in enumerate(steps, start=1):
            action_key = step.action.strip().lower()
            handler = self._action_handlers.get(action_key)

            if not handler:
                logs.append(f"{index}. {step.title}: failed (unknown action '{step.action}')")
                return WorkflowResult(
                    success=False,
                    summary="Workflow stopped due to unknown step action.",
                    step_logs=logs,
                )

            try:
                message = handler(step.params)
                logs.append(f"{index}. {step.title}: {message}")
            except Exception as exc:
                logs.append(f"{index}. {step.title}: failed ({exc})")
                return WorkflowResult(
                    success=False,
                    summary="Workflow stopped because a step failed.",
                    step_logs=logs,
                )

        return WorkflowResult(
            success=True,
            summary="Workflow completed successfully.",
            step_logs=logs,
        )
