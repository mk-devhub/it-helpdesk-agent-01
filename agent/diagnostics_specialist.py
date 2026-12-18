"""Acme Corp Diagnostics Specialist (Read-Only Sub-Agent).

Specialized in:
- Employee Directory Verification
- Hardware Telemetry & Compliance Diagnostics
- IT Knowledge Base Search & Runbook Lookup
"""

import time
from typing import Any, Dict, Optional

from agent.plugins.telemetry_plugin import TelemetryPlugin
from mcp_tools.mcp_server import dispatch_tool_call


class DiagnosticsSpecialist:
    """Read-only sub-agent routed to fast execution model (e.g. Gemini 2.5 Flash)."""

    def __init__(self, telemetry: TelemetryPlugin):
        self.telemetry = telemetry
        self.name = "diagnostics_specialist"
        self.model = "gemini-2.5-flash"  # Strategic Model Routing

    def handle_lookup_employee(self, query: str, trace_id: str = "trace-diag") -> Dict[str, Any]:
        """Look up employee information."""
        intent = f"Look up employee matching query '{query}' in Acme directory."
        start_time = time.time()
        with self.telemetry.tracer.start_as_current_span(f"{self.name}.lookup_employee") as span:
            span.set_attribute("query", query)
            span.set_attribute("model", self.model)
            res = dispatch_tool_call("lookup_employee_directory", {"query": query})
            duration = (time.time() - start_time) * 1000

            outcome = f"Found {len(res.get('employees', []))} matching employee(s)" if res.get("status") == "success" else res.get("message", "Failed")
            self.telemetry.log_intent_vs_outcome(
                agent_name=self.name,
                tool_name="lookup_employee_directory",
                intended_action=intent,
                actual_outcome=outcome,
                status=res.get("status", "unknown"),
                duration_ms=duration,
                trace_id=trace_id
            )
            return res

    def handle_diagnose_device(self, device_id: Optional[str] = None, employee_id: Optional[str] = None, trace_id: str = "trace-diag") -> Dict[str, Any]:
        """Run device hardware and VPN telemetry diagnostics."""
        target = device_id or employee_id or "unknown"
        intent = f"Inspect network compliance and VPN status for device/employee '{target}'."
        start_time = time.time()
        with self.telemetry.tracer.start_as_current_span(f"{self.name}.diagnose_device") as span:
            span.set_attribute("target", target)
            res = dispatch_tool_call("diagnose_device_connectivity", {"device_id": device_id, "employee_id": employee_id})
            duration = (time.time() - start_time) * 1000

            outcome = f"Retrieved diagnostics for {len(res.get('devices', []))} device(s)" if res.get("status") == "success" else res.get("message", "Failed")
            self.telemetry.log_intent_vs_outcome(
                agent_name=self.name,
                tool_name="diagnose_device_connectivity",
                intended_action=intent,
                actual_outcome=outcome,
                status=res.get("status", "unknown"),
                duration_ms=duration,
                trace_id=trace_id
            )
            return res

    def handle_search_kb(self, query: str, category: Optional[str] = None, trace_id: str = "trace-diag") -> Dict[str, Any]:
        """Search knowledge base articles."""
        intent = f"Search knowledge base articles for keyword '{query}'."
        start_time = time.time()
        with self.telemetry.tracer.start_as_current_span(f"{self.name}.search_kb") as span:
            span.set_attribute("query", query)
            res = dispatch_tool_call("search_knowledge_base_articles", {"query": query, "category": category})
            duration = (time.time() - start_time) * 1000

            outcome = f"Matched {res.get('total_found', 0)} article(s)" if res.get("status") == "success" else res.get("message", "Failed")
            self.telemetry.log_intent_vs_outcome(
                agent_name=self.name,
                tool_name="search_knowledge_base_articles",
                intended_action=intent,
                actual_outcome=outcome,
                status=res.get("status", "unknown"),
                duration_ms=duration,
                trace_id=trace_id
            )
            return res
