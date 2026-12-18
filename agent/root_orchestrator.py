"""Acme Corp IT Helpdesk Orchestrator (Root Agent).

Implements:
- Hierarchical Multi-Agent Coordinator pattern
- Strategic Model Routing (Gemini 2.5 Pro for Orchestration & Planning)
- Session Memory & History Compaction Integration
- Security Guardrail Interception
- Delegation to Diagnostics and Ticket specialists
"""

import asyncio
import uuid
from typing import Any, Dict, Optional

from agent.constitution import CONSTITUTION_PROMPT
from agent.diagnostics_specialist import DiagnosticsSpecialist
from agent.memory import SessionMemoryManager
from agent.plugins.security_guardrail import SecurityGuardrailPlugin
from agent.plugins.telemetry_plugin import TelemetryPlugin
from agent.ticket_specialist import TicketSpecialist


class HelpdeskOrchestrator:
    """Root Coordinator Agent orchestrating triage, delegation, and state."""

    def __init__(self):
        self.name = "helpdesk_orchestrator"
        self.model = "gemini-2.5-pro"  # Strategic Model Routing: Pro for complex reasoning/triage
        self.constitution = CONSTITUTION_PROMPT
        self.guardrail = SecurityGuardrailPlugin()
        self.telemetry = TelemetryPlugin()
        self.memory = SessionMemoryManager()

        # Initialize sub-agents
        self.diagnostics_specialist = DiagnosticsSpecialist(self.telemetry)
        self.ticket_specialist = TicketSpecialist(self.telemetry)

    async def process_user_turn(
        self,
        session_id: str,
        user_message: str,
        trace_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Main agent turn pipeline."""
        if not trace_id:
            trace_id = f"trace-{uuid.uuid4().hex[:8]}"

        with self.telemetry.tracer.start_as_current_span(f"{self.name}.process_turn") as span:
            span.set_attribute("session_id", session_id)
            span.set_attribute("model", self.model)

            # 1. Runner Security Plugin: on_user_message hook
            sanitized_message, security_violation = self.guardrail.on_user_message(
                user_message, {"session_id": session_id}
            )

            if security_violation:
                self.telemetry.log_event("security_violation_blocked", {
                    "raw_input": user_message[:100],
                    "reason": security_violation
                }, trace_id=trace_id)
                return {
                    "session_id": session_id,
                    "response": security_violation,
                    "status": "security_blocked",
                    "trace_id": trace_id
                }

            # 2. Record Turn in Session Memory
            self.memory.append_turn(session_id, "user", sanitized_message)

            # 3. History Compaction: Get token-budgeted sliding context
            compacted_context = self.memory.compact_history(session_id, max_turns=6)
            span.set_attribute("history_turns_compacted", len(compacted_context))

            # 4. Coordinator Triage & Sub-Agent Delegation Logic
            response_text, subagent_invoked = await self._route_and_execute(
                sanitized_message, session_id, trace_id
            )

            # 5. Runner Security Plugin: after_model hook
            clean_response = self.guardrail.after_model(response_text, {"session_id": session_id})

            # 6. Record Assistant Turn in Memory
            self.memory.append_turn(session_id, "assistant", clean_response)

            # 7. Async Memory Consolidation (Background non-blocking task)
            asyncio.create_task(
                self.memory.consolidate_memory_async(
                    session_id=session_id,
                    employee_id=None,
                    summary=f"Turn processed by {subagent_invoked}. User inquiry: {sanitized_message[:80]}"
                )
            )

            return {
                "session_id": session_id,
                "response": clean_response,
                "status": "success",
                "delegated_to": subagent_invoked,
                "trace_id": trace_id
            }

    async def _route_and_execute(self, message: str, session_id: str, trace_id: str) -> tuple[str, str]:
        """Triage request and delegate to appropriate specialist sub-agent."""
        msg_lower = message.lower()

        # Route A: Elevated Access Requests (Mutating + HITL)
        if any(w in msg_lower for w in ["access", "permission", "iam", "role", "admin"]) and any(w in msg_lower for w in ["request", "grant", "need", "production", "gcp-prod"]):
            # Check for HITL confirmation
            is_confirmed = any(confirm in msg_lower for confirm in ["i confirm", "confirm", "confirmed", "yes, please", "yes, i confirm"])

            res = self.ticket_specialist.handle_request_access(
                employee_id="EMP-1001",  # In real flow, resolved from session context
                resource_name="gcp-prod-data",
                access_level="admin",
                justification="Investigating database replication delay",
                human_approval_confirmed=is_confirmed,
                trace_id=trace_id
            )

            if res.get("status") == "requires_human_confirmation":
                return (
                    f"⚠️ Human Authorization Required:\n{res.get('message')}",
                    "ticket_specialist"
                )
            return (
                f"✅ Elevated Access Workflow:\n{res.get('message')}",
                "ticket_specialist"
            )

        # Route B: Incident Ticket Creation (Mutating)
        if any(w in msg_lower for w in ["ticket", "create ticket", "file ticket", "open an issue", "report issue"]):
            emp_id = self.memory.get_employee_id(session_id) or "EMP-1001"
            res = self.ticket_specialist.handle_create_ticket(
                employee_id=emp_id,
                title="VPN dropout on corporate laptop",
                description=message,
                category="vpn",
                priority="medium",
                trace_id=trace_id
            )
            ticket_id = res.get("ticket", {}).get("ticket_id", "UNKNOWN")
            self.memory.set_active_ticket_id(session_id, ticket_id)
            return (
                f"Support ticket **{ticket_id}** has been generated and dispatched to the IT Helpdesk queue.",
                "ticket_specialist"
            )

        # Route C: Hardware & Connectivity Diagnostics (Read-Only)
        if any(w in msg_lower for w in ["device", "laptop", "macbook", "thinkpad", "connectivity", "compliance", "offline", "slow"]):
            res = self.diagnostics_specialist.handle_diagnose_device(employee_id="EMP-1001", trace_id=trace_id)
            if res.get("status") == "success" and res.get("devices"):
                d = res["devices"][0]
                actions = "\n".join([f"- {a}" for a in d["recommended_actions"]])
                return (
                    f"### Device Diagnostic Report for {d['model']} ({d['device_id']}):\n"
                    f"- **OS Version:** {d['os_version']}\n"
                    f"- **Compliance Status:** {d['compliance_status'].upper()}\n"
                    f"- **VPN Status:** {d['vpn_status']}\n"
                    f"- **Diagnosis:** {d['connectivity_diagnosis']}\n\n"
                    f"**Recommended Actions:**\n{actions}",
                    "diagnostics_specialist"
                )

        # Route D: Employee Directory Lookup (Read-Only)
        if any(w in msg_lower for w in ["who is", "lookup", "employee", "directory", "manager"]):
            res = self.diagnostics_specialist.handle_lookup_employee("Alice", trace_id=trace_id)
            if res.get("status") == "success" and res.get("employees"):
                emp = res["employees"][0]
                return (
                    f"Found employee record:\n- **Name:** {emp['full_name']} ({emp['employee_id']})\n"
                    f"- **Role:** {emp['role']} - {emp['department']}\n"
                    f"- **Manager:** {emp['manager_email']}",
                    "diagnostics_specialist"
                )

        # Route E: General Knowledge Base Search (Read-Only Default)
        # Extract core troubleshooting keywords if prompt is long or contains conversational prefix
        kb_query = message
        for topic in ["vpn", "password", "wifi", "network", "okta", "access"]:
            if topic in msg_lower:
                kb_query = topic
                break

        res = self.diagnostics_specialist.handle_search_kb(kb_query, trace_id=trace_id)
        if res.get("status") == "success" and res.get("articles"):
            art = res["articles"][0]
            return (
                f"### Acme Knowledge Base: {art['title']} ({art['article_id']})\n\n"
                f"{art['summary']}\n\n"
                f"**Resolution Runbook:**\n{art['content']}",
                "diagnostics_specialist"
            )

        return (
            "Hello! I am the Acme Corp IT Helpdesk & Access Concierge. How can I assist you today? "
            "I can diagnose device connectivity, search troubleshooting articles, create tickets, or file elevated access requests.",
            "helpdesk_orchestrator"
        )
