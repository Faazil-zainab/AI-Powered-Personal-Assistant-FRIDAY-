"""planner.py
Workflow planning using local Ollama Llama3.
"""

import json
from typing import List

import ollama

from workflow_agent import WorkflowStep


MODEL_NAME = "llama3"

_PLANNER_SYSTEM_PROMPT = (
    "You are a workflow planner for an offline desktop assistant. "
    "Break the user request into a short list of executable steps in JSON. "
    "Use only these action names: browser_search, generate_notes, save_report, speak. "
    "Return strict JSON array with items: title, action, params."
)


def _parse_steps_json(raw_text: str) -> List[WorkflowStep]:
    """Parse model JSON output into WorkflowStep objects."""
    cleaned = raw_text.strip()

    if "```" in cleaned:
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    if "[" in cleaned and "]" in cleaned:
        start = cleaned.find("[")
        end = cleaned.rfind("]")
        cleaned = cleaned[start : end + 1]

    data = json.loads(cleaned)
    steps: List[WorkflowStep] = []

    if not isinstance(data, list):
        return steps

    for item in data:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "Step")).strip()
        action = str(item.get("action", "speak")).strip().lower()
        params = item.get("params", {}) or {}

        if not isinstance(params, dict):
            params = {}

        steps.append(WorkflowStep(title=title, action=action, params=params))

    return steps


def _fallback_steps(user_command: str) -> List[WorkflowStep]:
    """Fallback deterministic planning when model output is unavailable."""
    lowered = user_command.lower().strip()

    if lowered.startswith("research "):
        topic = user_command[len("research "):].strip()
        return [
            WorkflowStep(
                title="Search topic on browser",
                action="browser_search",
                params={"query": topic},
            ),
            WorkflowStep(
                title="Generate study notes",
                action="generate_notes",
                params={"topic": topic},
            ),
            WorkflowStep(
                title="Notify completion",
                action="speak",
                params={"text": f"Research workflow finished for {topic}."},
            ),
        ]

    if lowered.startswith("prepare report "):
        topic = user_command[len("prepare report "):].strip()
        return [
            WorkflowStep(
                title="Generate report notes",
                action="generate_notes",
                params={"topic": topic},
            ),
            WorkflowStep(
                title="Save report file",
                action="save_report",
                params={"topic": topic},
            ),
        ]

    if lowered.startswith("prepare notes "):
        topic = user_command[len("prepare notes "):].strip()
        return [
            WorkflowStep(
                title="Generate notes",
                action="generate_notes",
                params={"topic": topic},
            )
        ]

    return [
        WorkflowStep(
            title="Inform unsupported workflow",
            action="speak",
            params={"text": "I could not create a workflow for that request."},
        )
    ]


def plan_workflow(user_command: str) -> List[WorkflowStep]:
    """Create workflow steps from command using local Ollama Llama3."""
    command = (user_command or "").strip()
    if not command:
        return []

    try:
        response = ollama.chat(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": _PLANNER_SYSTEM_PROMPT},
                {"role": "user", "content": command},
            ],
            options={"temperature": 0.2},
        )
        content = response.get("message", {}).get("content", "[]").strip()
        steps = _parse_steps_json(content)
        if steps:
            return steps
    except Exception:
        pass

    return _fallback_steps(command)
