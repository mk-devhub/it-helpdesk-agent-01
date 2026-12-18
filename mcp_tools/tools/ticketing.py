"""Acme Corp Ticketing and Access Concierge MCP Tool Implementations.

Handles mutating actions such as ticket creation, incident escalation, and elevated access requests.
"""

import uuid
from datetime import datetime
from typing import Union

from mcp_tools.schemas import (
    CreateTicketRequest,
    CreateTicketResponse,
    ElevatedAccessRequest,
    ElevatedAccessResponse,
    TicketRecord,
    ToolErrorResponse,
)
from mcp_tools.synthetic_db import get_db_connection


def create_it_support_ticket(req: CreateTicketRequest) -> Union[CreateTicketResponse, ToolErrorResponse]:
    """Create a new IT support ticket in the Acme incident tracking system.

    Args:
        req: Validated CreateTicketRequest containing employee ID, title, description, category, and priority.

    Returns:
        CreateTicketResponse with generated ticket ID and tracking status, or
        ToolErrorResponse if the employee is invalid.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Validate employee exists
    cursor.execute("SELECT employee_id, full_name FROM employees WHERE employee_id = ?", (req.employee_id.strip(),))
    emp = cursor.fetchone()
    if not emp:
        conn.close()
        return ToolErrorResponse(
            error_code="INVALID_EMPLOYEE_ID",
            message=f"Cannot create ticket: Employee ID '{req.employee_id}' does not exist.",
            recovery_guidance="Use `lookup_employee_directory` to find the correct Employee ID before creating a ticket."
        )

    ticket_id = f"TICK-{uuid.uuid4().hex[:6].upper()}"
    now_str = datetime.now().astimezone().isoformat()

    cursor.execute("""
        INSERT INTO tickets (ticket_id, employee_id, title, description, category, priority, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?);
    """, (ticket_id, req.employee_id.strip(), req.title.strip(), req.description.strip(), req.category, req.priority, now_str, now_str))

    conn.commit()
    conn.close()

    record = TicketRecord(
        ticket_id=ticket_id,
        employee_id=req.employee_id,
        title=req.title,
        description=req.description,
        category=req.category,
        priority=req.priority,
        status="open",
        created_at=now_str
    )

    return CreateTicketResponse(
        ticket=record,
        message=f"Support ticket {ticket_id} has been registered with priority '{req.priority}'."
    )


def request_elevated_access_approval(req: ElevatedAccessRequest) -> Union[ElevatedAccessResponse, ToolErrorResponse]:
    """Submit an elevated access request for corporate cloud or database infrastructure.

    Requires explicit Human-In-The-Loop confirmation before completion.

    Args:
        req: Validated ElevatedAccessRequest containing requester, resource, tier, and justification.

    Returns:
        ElevatedAccessResponse indicating whether human approval is pending or granted,
        or ToolErrorResponse if validation fails.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Validate employee
    cursor.execute("SELECT manager_email FROM employees WHERE employee_id = ?", (req.employee_id.strip(),))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return ToolErrorResponse(
            error_code="INVALID_EMPLOYEE_ID",
            message=f"Access request rejected: Employee '{req.employee_id}' does not exist.",
            recovery_guidance="Verify the employee identity via `lookup_employee_directory` before submitting access requests."
        )

    manager_email = row["manager_email"]
    request_id = f"ACC-{uuid.uuid4().hex[:6].upper()}"

    # Human-In-The-Loop check: High-stakes mutating action
    if not req.human_approval_confirmed:
        conn.close()
        return ElevatedAccessResponse(
            status="requires_human_confirmation",
            request_id=request_id,
            message=(
                f"Elevated access request for '{req.resource_name}' with level '{req.access_level}' "
                f"is high-stakes and requires explicit human confirmation. "
                f"Please prompt the user: 'Do you confirm submitting an access request for {req.resource_name} ({req.access_level}) with justification: {req.justification}?' "
                f"Once the user confirms, re-call this tool with human_approval_confirmed=True."
            ),
            approval_status="halted_for_user_confirmation",
            requires_action_from="User (HITL Confirmation)"
        )

    # If confirmed by human
    cursor.execute("""
        INSERT INTO access_requests (request_id, employee_id, resource_name, access_level, justification, approval_status, approved_by)
        VALUES (?, ?, ?, ?, ?, 'pending_manager_approval', ?);
    """, (request_id, req.employee_id.strip(), req.resource_name.strip(), req.access_level, req.justification.strip(), manager_email))

    conn.commit()
    conn.close()

    return ElevatedAccessResponse(
        status="success",
        request_id=request_id,
        message=f"Access request {request_id} created and dispatched to manager ({manager_email}) for final approval.",
        approval_status="pending_manager_approval",
        requires_action_from=manager_email
    )
