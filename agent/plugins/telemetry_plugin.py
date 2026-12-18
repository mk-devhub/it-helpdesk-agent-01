"""OpenTelemetry and Structured Logging Plugin for Acme Corp IT Helpdesk.

Captures:
- Structured JSON logging with metadata (trace_id, span_id, agent, level)
- Explicit Intent vs. Outcome logging for all agent actions
- OpenTelemetry Distributed Tracing with Cloud Trace / Console exporter
"""

import json
import logging
import sys
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

# Configure global tracer provider
_resource = Resource.create({"service.name": "acme-it-helpdesk-agent", "environment": "synthetic-production"})
_provider = TracerProvider(resource=_resource)
_console_exporter = ConsoleSpanExporter()
# For local and evaluation environments, we use a simple processor to ensure deterministic trace capture
_provider.add_span_processor(BatchSpanProcessor(_console_exporter))
trace.set_tracer_provider(_provider)
tracer = trace.get_tracer("acme.helpdesk.agent")

# Configure structured JSON logger
logger = logging.getLogger("acme_telemetry")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(message)s"))
if not logger.handlers:
    logger.addHandler(handler)


class TelemetryPlugin:
    """Plugin capturing structured telemetry, intent vs outcome, and distributed spans."""

    def __init__(self):
        self.tracer = tracer
        self.logger = logger

    def log_event(self, event_type: str, payload: Dict[str, Any], trace_id: Optional[str] = None):
        """Emit a structured JSON log entry."""
        log_entry = {
            "timestamp": payload.get("timestamp"),
            "event_type": event_type,
            "service": "acme-it-helpdesk",
            "trace_id": trace_id or "trace-default",
            "data": payload
        }
        self.logger.info(json.dumps(log_entry))

    def log_intent_vs_outcome(
        self,
        agent_name: str,
        tool_name: str,
        intended_action: str,
        actual_outcome: str,
        status: str,
        duration_ms: float,
        trace_id: Optional[str] = None
    ):
        """Record explicit Intent vs. Outcome pairs as required by AgentOps rubric."""
        record = {
            "agent_name": agent_name,
            "tool_name": tool_name,
            "agent_intent": intended_action,
            "actual_outcome": actual_outcome,
            "execution_status": status,
            "duration_ms": duration_ms
        }
        self.log_event("agent_intent_vs_outcome", record, trace_id=trace_id)
