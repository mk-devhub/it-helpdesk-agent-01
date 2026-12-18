"""Acme Corp IT Helpdesk & Access Concierge Constitution.

Loads externalized markdown system instructions for:
- Root Orchestrator Constitution
- Diagnostics Specialist (Read-Only)
- Ticket Specialist (Mutating)
"""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"


def load_prompt(filename: str) -> str:
    """Loads a markdown prompt file from the prompts directory."""
    path = PROMPTS_DIR / filename
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return ""


CONSTITUTION_PROMPT = load_prompt("orchestrator_constitution.md")
DIAGNOSTICS_SPECIALIST_PROMPT = load_prompt("diagnostics_specialist.md")
TICKET_SPECIALIST_PROMPT = load_prompt("ticket_specialist.md")
