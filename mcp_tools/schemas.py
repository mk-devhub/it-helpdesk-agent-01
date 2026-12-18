"""Pydantic input and output schemas for Acme Corp IT Helpdesk & Access Concierge tools.

Implements strict validation, descriptive field definitions, and guided error models.
"""

from typing import Optional, List, Literal, Any, Dict
from pydantic import BaseModel, Field


# ---------------------------
# Common / Error Responses
# ---------------------------
class ToolErrorResponse(BaseModel):
    """Guided error response returned to the LLM when an operation fails or needs recovery."""
    status: Literal["error"] = "error"
    error_code: str = Field(description="Machine-readable error identifier (e.g., NOT_FOUND, VALIDATION_ERROR)")
    message: str = Field(description="Detailed explanation of the failure")
    recovery_guidance: str = Field(description="Specific actionable instructions for the LLM on how to recover")


# ---------------------------
# Employee Schemas
# ---------------------------
class EmployeeLookupRequest(BaseModel):
    """Input parameters for querying employee directory."""
    query: str = Field(
        ...,
        description="Search term such as employee ID (e.g., 'EMP-1001'), full name, or email address",
        min_length=2,
        examples=["EMP-1001", "Alice Chen", "bob.smith@acme-corp.synthetic"]
    )


class EmployeeInfo(BaseModel):
    employee_id: str
    full_name: str
    email: str
    department: str
    role: str
    manager_email: Optional[str] = None
    clearance_level: str
    status: str


class EmployeeLookupResponse(BaseModel):
    status: Literal["success"] = "success"
    employees: List[EmployeeInfo] = Field(default_factory=list, description="List of matching employee profiles")


# ---------------------------
# Device Diagnostics Schemas
# ---------------------------
class DeviceDiagnosticsRequest(BaseModel):
    """Input parameters for running device connectivity and health diagnostics."""
    device_id: Optional[str] = Field(
        None,
        description="Corporate Hardware Asset ID (e.g., 'DEV-9001')",
        examples=["DEV-9001"]
    )
    employee_id: Optional[str] = Field(
        None,
        description="Employee ID to look up all assigned devices if device_id is unknown",
        examples=["EMP-1001"]
    )


class DeviceDiagnosticsResult(BaseModel):
    device_id: str
    assigned_to_employee_id: str
    device_type: str
    model: str
    os_version: str
    ip_address: Optional[str]
    compliance_status: str
    vpn_status: str
    connectivity_diagnosis: str
    recommended_actions: List[str]


class DeviceDiagnosticsResponse(BaseModel):
    status: Literal["success"] = "success"
    devices: List[DeviceDiagnosticsResult]


# ---------------------------
# Knowledge Base Schemas
# ---------------------------
class KnowledgeBaseSearchRequest(BaseModel):
    """Input parameters for searching Acme IT troubleshooting knowledge base."""
    query: str = Field(
        ...,
        description="Keywords describing the IT issue (e.g., 'VPN disconnection', 'password reset', 'wifi 802.1x')",
        min_length=2
    )
    category: Optional[Literal["vpn", "passwords", "hardware", "access", "network"]] = Field(
        None,
        description="Optional category filter to refine search results"
    )


class KnowledgeBaseArticle(BaseModel):
    article_id: str
    title: str
    category: str
    summary: str
    content: str
    tags: List[str]


class KnowledgeBaseSearchResponse(BaseModel):
    status: Literal["success"] = "success"
    total_found: int
    articles: List[KnowledgeBaseArticle]


# ---------------------------
# Ticketing Schemas
# ---------------------------
class CreateTicketRequest(BaseModel):
    """Input parameters for creating an IT support ticket."""
    employee_id: str = Field(..., description="Employee ID reporting the problem (e.g., 'EMP-1001')")
    title: str = Field(..., description="Concise summary of the incident or service request", min_length=5)
    description: str = Field(..., description="Detailed symptom explanation, error messages, and attempted steps", min_length=10)
    category: Literal["vpn", "passwords", "hardware", "access", "network", "general"] = Field(..., description="Classification category")
    priority: Literal["low", "medium", "high", "critical"] = Field(
        default="medium",
        description="Urgency: 'low', 'medium', 'high', or 'critical' (P1 outage)"
    )


class TicketRecord(BaseModel):
    ticket_id: str
    employee_id: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_at: str


class CreateTicketResponse(BaseModel):
    status: Literal["success"] = "success"
    ticket: TicketRecord
    message: str


# ---------------------------
# Access Concierge / HITL Schemas
# ---------------------------
class ElevatedAccessRequest(BaseModel):
    """Input parameters for requesting elevated corporate access or role escalation."""
    employee_id: str = Field(..., description="Requester employee ID (e.g., 'EMP-1001')")
    resource_name: str = Field(..., description="Target system or database (e.g., 'gcp-prod-data', 'prod-sql-db')")
    access_level: Literal["read", "write", "admin"] = Field(..., description="Requested permission tier")
    justification: str = Field(..., description="Business rationale and approval ticket reference", min_length=10)
    human_approval_confirmed: bool = Field(
        default=False,
        description="Set to true ONLY after explicit Human-In-The-Loop interactive confirmation from the user"
    )


class ElevatedAccessResponse(BaseModel):
    status: Literal["success", "requires_human_confirmation"]
    request_id: str
    message: str
    approval_status: str
    requires_action_from: Optional[str] = None
