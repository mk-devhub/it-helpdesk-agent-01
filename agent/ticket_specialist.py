"""Acme Corp Ticket Specialist (Mutating Sub-Agent).

Specialized in:
- IT Support Incident Ticket Creation
- Elevated Access Requests with Human-In-The-Loop (HITL) before_tool_callback Verification
"""

import time
from typing import Any, Dict, Tuple

from agent.plugins.telemetry_plugin import TelemetryPlugin
from mcp_tools.mcp_server import dispatch_tool_call


class TicketSpecialist:
    """Mutating sub-agent with HITL safety controls routed to fast execution model (Gemini 2.5 Flash)."""

    def __init__(self, telemetry: TelemetryPlugin):
        self.telemetry = telemetry
        self.name = "ticket_specialist"
        self.model = "gemini-2.5-flash"  # Strategic Model Routing

    def before_tool_callback(self, tool_name: str, args: Dict[str, Any]) -> Tuple[bool, str]:
        """Human-In-The-Loop safety guard callback.

        Intercepts mutating, high-stakes actions before execution.
        """
        if tool_name == "request_elevated_access_approval":
            if not args.get("human_approval_confirmed", False):
                return False, (
                    f"[HUMAN_CONFIRMATION_REQUIRED]: Submitting an elevated access request for "
                    f"resource '{args.get('resource_name')}' with permission level '{args.get('access_level')}' "
                    f"requires explicit human authorization. Please respond with confirmation to proceed."
                )
        return True, "Proceed"

    def handle_create_ticket(
        self,
        employee_id: str,
        title: str,
        description: str,
        category: str,
        priority: str = "medium",
        trace_id: str = "trace-ticket"
    ) -> Dict[str, Any]:
        """Create a new IT incident ticket."""
        intent = f"Create '{priority}' priority ticket for employee '{employee_id}': {title}."
        start_time = time.time()
        with self.telemetry.tracer.start_as_current_span(f"{self.name}.create_ticket") as span:
            span.set_attribute("employee_id", employee_id)
            span.set_attribute("priority", priority)

            args = {
                "employee_id": employee_id,
                "title": title,
                "description": description,
                "category": category,
                "priority": priority
            }
            res = dispatch_tool_call("create_it_support_ticket", args)
            duration = (time.time() - start_time) * 1000

            outcome = f"Created ticket ID {res.get('ticket', {}).get('ticket_id')}" if res.get("status") == "success" else res.get("message", "Failed")
            self.telemetry.log_intent_vs_outcome(
                agent_name=self.name,
                tool_name="create_it_support_ticket",
                intended_action=intent,
                actual_outcome=outcome,
                status=res.get("status", "unknown"),
                duration_ms=duration,
                trace_id=trace_id
            )
            return res

    def handle_request_access(
        self,
        employee_id: str,
        resource_name: str,
        access_level: str,
        justification: str,
        human_approval_confirmed: bool = False,
        trace_id: str = "trace-ticket"
    ) -> Dict[str, Any]:
        """Process elevated access request with explicit HITL hook verification."""
        args = {
            "employee_id": employee_id,
            "resource_name": resource_name,
            "access_level": access_level,
            "justification": justification,
            "human_approval_confirmed": human_approval_confirmed
        }

        # Trigger before_tool_callback
        allowed, reason = self.before_tool_callback("request_elevated_access_approval", args)
        if not allowed:
            self.telemetry.log_event("hitl_stop_enforced", {
                "agent_name": self.name,
                "tool_name": "request_elevated_access_approval",
                "reason": reason,
                "status": "halted_for_user_confirmation"
            }, trace_id=trace_id)
            return {
                "status": "requires_human_confirmation",
                "message": reason,
                "approval_status": "halted_for_user_confirmation"
            }

        intent = f"Submit elevated access request for '{employee_id}' on '{resource_name}' ({access_level})."
        start_time = time.time()
        with self.telemetry.tracer.start_as_current_span(f"{self.name}.request_access") as span:
            span.set_attribute("resource_name", resource_name)
            span.set_attribute("access_level", access_level)
            res = dispatch_tool_call("request_elevated_access_approval", args)
            duration = (time.time() - start_time) * 1000

            outcome = res.get("message", "Success") if res.get("status") == "success" else res.get("message", "Failed")
            self.telemetry.log_intent_vs_outcome(
                agent_name=self.name,
                tool_name="request_elevated_access_approval",
                intended_action=intent,
                actual_outcome=outcome,
                status=res.get("status", "unknown"),
                duration_ms=duration,
                trace_id=trace_id
            )
            return res

