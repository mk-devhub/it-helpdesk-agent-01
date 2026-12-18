"""Model Context Protocol (MCP) Server for Acme Corp Synthetic IT Helpdesk.

Exposes tools with Pydantic JSON schemas, guided error handling, and descriptive docstrings.
"""

import json
from typing import Any, Callable, Dict, Type

from pydantic import BaseModel

from mcp_tools.schemas import (
    CreateTicketRequest,
    DeviceDiagnosticsRequest,
    ElevatedAccessRequest,
    EmployeeLookupRequest,
    KnowledgeBaseSearchRequest,
)
from mcp_tools.tools.diagnostics import diagnose_device_connectivity, lookup_employee_directory
from mcp_tools.tools.knowledge_base import search_knowledge_base_articles
from mcp_tools.tools.ticketing import create_it_support_ticket, request_elevated_access_approval

# Registry of callable MCP tools
TOOLS_REGISTRY: Dict[str, Dict[str, Any]] = {
    "diagnose_device_connectivity": {
        "function": diagnose_device_connectivity,
        "schema": DeviceDiagnosticsRequest,
        "description": "Run network, OS patch compliance, and VPN telemetry diagnostics on assigned corporate hardware."
    },
    "lookup_employee_directory": {
        "function": lookup_employee_directory,
        "schema": EmployeeLookupRequest,
        "description": "Search Acme Corp employee directory by ID, name, or corporate email."
    },
    "search_knowledge_base_articles": {
        "function": search_knowledge_base_articles,
        "schema": KnowledgeBaseSearchRequest,
        "description": "Search the Acme IT troubleshooting Knowledge Base for articles and resolution runbooks."
    },
    "create_it_support_ticket": {
        "function": create_it_support_ticket,
        "schema": CreateTicketRequest,
        "description": "Create a new IT incident ticket in the Acme tracking system."
    },
    "request_elevated_access_approval": {
        "function": request_elevated_access_approval,
        "schema": ElevatedAccessRequest,
        "description": "Submit a request for elevated access to cloud or database resources. Enforces HITL human confirmation."
    }
}


def dispatch_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a tool call with input schema validation and structured JSON return.

    Args:
        tool_name: Registered tool identifier.
        arguments: Raw dictionary arguments from model.

    Returns:
        Dictionary representation of the tool output or guided error response.
    """
    if tool_name not in TOOLS_REGISTRY:
        return {
            "status": "error",
            "error_code": "TOOL_NOT_FOUND",
            "message": f"Tool '{tool_name}' is not registered on this MCP server.",
            "recovery_guidance": f"Select from available tools: {list(TOOLS_REGISTRY.keys())}"
        }

    entry = TOOLS_REGISTRY[tool_name]
    func: Callable[..., Any] = entry["function"]
    schema_cls: Type[BaseModel] = entry["schema"]

    try:
        validated_args = schema_cls(**arguments)
        res = func(validated_args)
        return res.model_dump()
    except Exception as e:
        return {
            "status": "error",
            "error_code": "ARGUMENT_VALIDATION_FAILED",
            "message": f"Failed validating arguments for tool '{tool_name}': {str(e)}",
            "recovery_guidance": f"Review tool parameters against schema: {schema_cls.model_json_schema().get('properties', {})}"
        }


if __name__ == "__main__":
    print("Testing MCP Tool Server Dispatch...")
    # Test 1: Employee Lookup
    emp_res = dispatch_tool_call("lookup_employee_directory", {"query": "Alice"})
    print("Lookup Employee:", json.dumps(emp_res, indent=2))

    # Test 2: KB Search
    kb_res = dispatch_tool_call("search_knowledge_base_articles", {"query": "VPN"})
    print("KB Search:", json.dumps(kb_res, indent=2))

    # Test 3: HITL Access Request Stop
    hitl_res = dispatch_tool_call("request_elevated_access_approval", {
        "employee_id": "EMP-1001",
        "resource_name": "gcp-prod-data",
        "access_level": "admin",
        "justification": "Troubleshooting production database replication lag",
        "human_approval_confirmed": False
    })
    print("HITL Access Request Stop:", json.dumps(hitl_res, indent=2))
