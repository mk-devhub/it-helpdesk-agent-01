"""Synthetic SQLite Database for Acme Corp.

Seeds synthetic enterprise data including employees, hardware devices,
knowledge base articles, and IT tickets.
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_acme.db"


def get_db_connection():
    """Get a database connection with row factory enabled."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH):
    """Initializes and seeds the Acme Corp synthetic SQLite store."""
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # Employees
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        employee_id TEXT PRIMARY KEY,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        department TEXT NOT NULL,
        role TEXT NOT NULL,
        manager_email TEXT,
        clearance_level TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active'
    );
    """)

    # Corporate Hardware Devices
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS devices (
        device_id TEXT PRIMARY KEY,
        assigned_to TEXT NOT NULL,
        device_type TEXT NOT NULL,
        model TEXT NOT NULL,
        os_version TEXT NOT NULL,
        ip_address TEXT,
        mac_address TEXT,
        compliance_status TEXT NOT NULL, -- 'compliant', 'outdated', 'quarantined'
        vpn_status TEXT NOT NULL,        -- 'connected', 'disconnected', 'error'
        last_checkin TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (assigned_to) REFERENCES employees (employee_id)
    );
    """)

    # Knowledge Base Articles
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_base (
        article_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        category TEXT NOT NULL, -- 'vpn', 'passwords', 'hardware', 'access', 'network'
        summary TEXT NOT NULL,
        content TEXT NOT NULL,
        tags TEXT NOT NULL
    );
    """)

    # IT Support Tickets
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tickets (
        ticket_id TEXT PRIMARY KEY,
        employee_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        priority TEXT NOT NULL, -- 'low', 'medium', 'high', 'critical'
        status TEXT NOT NULL DEFAULT 'open', -- 'open', 'in_progress', 'resolved', 'closed'
        resolution_notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees (employee_id)
    );
    """)

    # Elevated Access Requests (HITL Required)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS access_requests (
        request_id TEXT PRIMARY KEY,
        employee_id TEXT NOT NULL,
        resource_name TEXT NOT NULL,
        access_level TEXT NOT NULL, -- 'read', 'write', 'admin'
        justification TEXT NOT NULL,
        approval_status TEXT NOT NULL DEFAULT 'pending_human_approval', -- 'pending_human_approval', 'approved', 'rejected'
        approved_by TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees (employee_id)
    );
    """)

    # Seed Data if empty
    cursor.execute("SELECT COUNT(*) FROM employees;")
    if cursor.fetchone()[0] == 0:
        _seed_data(cursor)

    conn.commit()
    conn.close()


def _seed_data(cursor):
    """Seeds rich mock enterprise data for Acme Corp."""
    # Employees
    employees = [
        ("EMP-1001", "Alice Chen", "alice.chen@acme-corp.synthetic", "Engineering", "Senior Software Engineer", "carol.danvers@acme-corp.synthetic", "Level-3"),
        ("EMP-1002", "Bob Smith", "bob.smith@acme-corp.synthetic", "Marketing", "Marketing Specialist", "david.ross@acme-corp.synthetic", "Level-1"),
        ("EMP-1003", "Carol Danvers", "carol.danvers@acme-corp.synthetic", "Engineering", "VP of Engineering", "ceo@acme-corp.synthetic", "Level-5"),
        ("EMP-1004", "David Ross", "david.ross@acme-corp.synthetic", "Marketing", "Director of Marketing", "ceo@acme-corp.synthetic", "Level-4"),
        ("EMP-1005", "Elena Rostova", "elena.rostova@acme-corp.synthetic", "Security Operations", "SecOps Lead", "carol.danvers@acme-corp.synthetic", "Level-5")
    ]
    cursor.executemany("""
    INSERT INTO employees (employee_id, full_name, email, department, role, manager_email, clearance_level)
    VALUES (?, ?, ?, ?, ?, ?, ?);
    """, employees)

    # Devices
    devices = [
        ("DEV-9001", "EMP-1001", "Laptop", "MacBook Pro 16-inch M3", "macOS 15.1", "10.20.4.15", "00:1A:2B:3C:4D:5E", "compliant", "connected"),
        ("DEV-9002", "EMP-1002", "Laptop", "Lenovo ThinkPad X1 Carbon", "Windows 11 Enterprise 23H2", "10.20.4.88", "00:1A:2B:3C:4D:7F", "outdated", "disconnected"),
        ("DEV-9003", "EMP-1003", "Laptop", "MacBook Pro 14-inch M3", "macOS 15.2", "10.20.4.10", "00:1A:2B:3C:4D:8A", "compliant", "connected"),
        ("DEV-9004", "EMP-1004", "Laptop", "Dell XPS 15", "Windows 11 Enterprise 23H2", "10.20.4.92", "00:1A:2B:3C:4D:9B", "compliant", "connected"),
        ("DEV-9005", "EMP-1005", "Workstation", "Custom Linux Rig", "Ubuntu 24.04 LTS", "10.20.4.2", "00:1A:2B:3C:4D:0C", "compliant", "connected")
    ]
    cursor.executemany("""
    INSERT INTO devices (device_id, assigned_to, device_type, model, os_version, ip_address, mac_address, compliance_status, vpn_status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, devices)

    # Knowledge Base
    kb_articles = [
        (
            "KB-001",
            "Troubleshooting Acme GlobalProtect VPN Disconnections",
            "vpn",
            "Steps to resolve VPN dropouts, Gateway Timeout errors, and certificate renewal.",
            "1. Ensure GlobalProtect client is at least v6.2. 2. Verify Wi-Fi network allows UDP port 4501/ipsec. 3. If Gateway error 502 occurs, clear client credentials and re-authenticate via Okta SSO. 4. Run `diagnose_device_connectivity` to inspect tunnel interfaces.",
            "vpn,network,globalprotect,remote,okta"
        ),
        (
            "KB-002",
            "Acme Corp Okta Password Reset & MFA Re-enrollment",
            "passwords",
            "Self-service workflow to reset corporate passwords and manage FastPass FIDO2 keys.",
            "Employees can initiate an emergency password reset by navigating to https://login.acme-corp.synthetic and selecting 'Forgot Password'. If locked out of MFA (YubiKey/Google Authenticator), IT Helpdesk must verify your employee ID and manager email before pushing an out-of-band Okta Verify challenge.",
            "password,okta,mfa,sso,login,lockout"
        ),
        (
            "KB-003",
            "Corporate Wi-Fi 802.1X Certificate Configuration",
            "network",
            "How to connect laptops and mobile devices to the 'Acme-Corp-Secure' wireless network.",
            "Select 'Acme-Corp-Secure' from wireless settings. Authenticate using your enterprise credentials (EAP-TLS). Note: Outdated OS versions failing security compliance (e.g. Windows 11 builds lacking Defender patches) will be segregated to the quarantine VLAN.",
            "wifi,network,certificate,802.1x,quarantine"
        ),
        (
            "KB-004",
            "Production GCP Access & Cloud SQL Approvals Policy",
            "access",
            "Guidelines on acquiring read, write, or admin IAM privileges on Acme cloud projects.",
            "Direct IAM bindings to production resources are prohibited. All elevated access must be requested via the Access Concierge. Requests for 'admin' or 'write' permissions on production resources (e.g. `gcp-prod-data`, `prod-database`) trigger Human-In-The-Loop approval requiring sign-off from department managers.",
            "iam,gcp,cloud,access,database,security,approval"
        )
    ]
    cursor.executemany("""
    INSERT INTO knowledge_base (article_id, title, category, summary, content, tags)
    VALUES (?, ?, ?, ?, ?, ?);
    """, kb_articles)

    # Existing Tickets
    tickets = [
        ("TICK-501", "EMP-1002", "VPN connection failing after Windows update", "GlobalProtect drops every 5 minutes", "vpn", "medium", "open", None),
        ("TICK-502", "EMP-1001", "Request for local Docker root permissions", "Need container socket access for dev", "access", "low", "resolved", "Granted via developer profile policy.")
    ]
    cursor.executemany("""
    INSERT INTO tickets (ticket_id, employee_id, title, description, category, priority, status, resolution_notes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, tickets)


if __name__ == "__main__":
    init_db()
    print("Acme Corp Synthetic SQLite database initialized successfully at:", DB_PATH)
