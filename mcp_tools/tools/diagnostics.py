"""Acme Corp Diagnostics MCP Tool Implementations.

Implements employee directory lookup and hardware asset diagnostics.
"""

from typing import Union

from mcp_tools.schemas import (
    DeviceDiagnosticsRequest,
    DeviceDiagnosticsResponse,
    DeviceDiagnosticsResult,
    EmployeeInfo,
    EmployeeLookupRequest,
    EmployeeLookupResponse,
    ToolErrorResponse,
)
from mcp_tools.synthetic_db import get_db_connection


def lookup_employee_directory(req: EmployeeLookupRequest) -> Union[EmployeeLookupResponse, ToolErrorResponse]:
    """Search the Acme Corp employee directory by employee ID, name, or corporate email.

    Args:
        req: Validated EmployeeLookupRequest containing the search query.

    Returns:
        EmployeeLookupResponse with matching personnel records, or ToolErrorResponse
        with recovery guidance if no matches are found.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    search_term = f"%{req.query.strip()}%"
    cursor.execute("""
        SELECT employee_id, full_name, email, department, role, manager_email, clearance_level, status
        FROM employees
        WHERE employee_id LIKE ? OR full_name LIKE ? OR email LIKE ?
    """, (search_term, search_term, search_term))

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return ToolErrorResponse(
            error_code="EMPLOYEE_NOT_FOUND",
            message=f"No employee found matching query '{req.query}'.",
            recovery_guidance="Verify the spelling of the name or use format 'EMP-####'. Try querying with a broader partial name (e.g. 'Alice')."
        )

    employees = [
        EmployeeInfo(
            employee_id=r["employee_id"],
            full_name=r["full_name"],
            email=r["email"],
            department=r["department"],
            role=r["role"],
            manager_email=r["manager_email"],
            clearance_level=r["clearance_level"],
            status=r["status"]
        )
        for r in rows
    ]

    return EmployeeLookupResponse(employees=employees)


def diagnose_device_connectivity(req: DeviceDiagnosticsRequest) -> Union[DeviceDiagnosticsResponse, ToolErrorResponse]:
    """Inspect network configuration, OS compliance status, and VPN telemetry for assigned corporate hardware.

    Args:
        req: Validated DeviceDiagnosticsRequest specifying either device_id or employee_id.

    Returns:
        DeviceDiagnosticsResponse detailing device health and recommendations, or
        ToolErrorResponse with actionable resolution instructions.
    """
    if not req.device_id and not req.employee_id:
        return ToolErrorResponse(
            error_code="MISSING_IDENTIFIER",
            message="Either 'device_id' or 'employee_id' must be provided to perform diagnostics.",
            recovery_guidance="Ask the user for their Employee ID or Device Asset Tag (e.g., 'DEV-9001') before calling this tool."
        )

    conn = get_db_connection()
    cursor = conn.cursor()

    if req.device_id:
        cursor.execute("SELECT * FROM devices WHERE device_id = ?", (req.device_id.strip(),))
    elif req.employee_id:
        cursor.execute("SELECT * FROM devices WHERE assigned_to = ?", (req.employee_id.strip(),))

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        ident = req.device_id or req.employee_id
        return ToolErrorResponse(
            error_code="DEVICE_NOT_FOUND",
            message=f"No active hardware assets found registered to identifier '{ident}'.",
            recovery_guidance="Use `lookup_employee_directory` to retrieve the valid employee ID and check their assigned hardware tag."
        )

    results = []
    for r in rows:
        rec_actions = []
        diag_summary = "Hardware online."

        if r["compliance_status"] == "outdated":
            diag_summary = "Device non-compliant: OS patches are overdue. Network quarantined."
            rec_actions.append("Run corporate Software Center / MDM to apply critical security patches.")
            rec_actions.append("Reboot system and re-verify network posture.")

        if r["vpn_status"] == "disconnected":
            diag_summary += " GlobalProtect tunnel inactive."
            rec_actions.append("Check Wi-Fi stability and authenticate via Okta SSO on GlobalProtect v6.2+.")

        results.append(
            DeviceDiagnosticsResult(
                device_id=r["device_id"],
                assigned_to_employee_id=r["assigned_to"],
                device_type=r["device_type"],
                model=r["model"],
                os_version=r["os_version"],
                ip_address=r["ip_address"],
                compliance_status=r["compliance_status"],
                vpn_status=r["vpn_status"],
                connectivity_diagnosis=diag_summary,
                recommended_actions=rec_actions if rec_actions else ["Device healthy. No action needed."]
            )
        )

    return DeviceDiagnosticsResponse(devices=results)
