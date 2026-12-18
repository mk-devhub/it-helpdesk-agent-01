"""A2A (Agent-to-Agent) Protocol Agent Card Definition.

Exposes /.well-known/agent-card.json declaring the agent's identity,
capabilities, schemas, and interaction endpoints.
"""

from typing import Dict, Any


def get_agent_card(host: str = "http://localhost:8080") -> Dict[str, Any]:
    """Generates the A2A compliant Agent Card."""
    return {
        "name": "Acme Corp Synthetic IT Helpdesk & Access Concierge",
        "description": "Enterprise IT support and access concierge agent orchestrating automated diagnostics, knowledge runbook search, incident ticketing, and HITL-governed elevated IAM access requests.",
        "version": "1.0.0",
        "protocol_version": "a2a-v1",
        "url": f"{host}/a2a",
        "provider": {
            "name": "Acme Corp Synthetic IT Operations",
            "organization": "Enterprise IT",
            "contact": "helpdesk-synthetic@acme-corp.synthetic"
        },
        "capabilities": [
            {
                "id": "it_diagnostics",
                "name": "Hardware Telemetry & VPN Diagnostics",
                "description": "Inspect compliance posture and VPN tunnel status for corporate hardware."
            },
            {
                "id": "kb_search",
                "name": "IT Troubleshooting Knowledge Base Search",
                "description": "Lookup indexed runbooks for GlobalProtect, Okta, Wi-Fi 802.1X, and GCP access."
            },
            {
                "id": "ticketing",
                "name": "Incident Ticket Creation & Tracking",
                "description": "Register and classify IT incident tickets."
            },
            {
                "id": "access_concierge",
                "name": "Elevated Access Concierge (HITL-governed)",
                "description": "Submit elevated access requests requiring explicit Human-In-The-Loop approval."
            }
        ],
        "endpoints": {
            "chat": f"{host}/chat",
            "a2a_message": f"{host}/a2a/message"
        },
        "security": {
            "runner_security_plugin": "Active",
            "prompt_injection_screening": True,
            "pii_redaction": True,
            "human_in_the_loop_stops": True
        }
    }
