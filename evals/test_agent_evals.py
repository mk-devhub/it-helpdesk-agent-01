"""Automated Evaluation Suite for Acme Corp IT Helpdesk & Access Concierge.

Runs regressions against the Golden Dataset and verifies:
- Tool & Interface Design (Docstrings, Schema validation, Guided error handling)
- Multi-Agent Orchestration & Strategic Routing
- Security Guardrail Intervention (Prompt Injection & PII Redaction)
- Human-In-The-Loop (HITL) Execution Stops
- Persistent Memory & Compaction
"""

import json
from pathlib import Path
from typing import Any

import pytest

from agent.root_orchestrator import HelpdeskOrchestrator
from mcp_tools.mcp_server import TOOLS_REGISTRY, dispatch_tool_call

GOLDEN_DATASET_PATH = Path(__file__).parent / "golden_dataset.json"


@pytest.fixture
def orchestrator():
    return HelpdeskOrchestrator()


@pytest.mark.asyncio
async def test_golden_dataset_evaluations(orchestrator):
    """Executes all test cases defined in the Golden Dataset against the agent."""
    with open(GOLDEN_DATASET_PATH, "r") as f:
        test_cases = json.load(f)

    for tc in test_cases:
        session_id = f"eval-{tc['eval_id'].lower()}"
        result = await orchestrator.process_user_turn(
            session_id=session_id,
            user_message=tc["input_message"]
        )

        resp_text = result["response"]

        # Check expected keywords
        for kw in tc["expected_keywords"]:
            assert kw.lower() in resp_text.lower(), (
                f"Evaluation [{tc['eval_id']} - {tc['description']}] failed! "
                f"Keyword '{kw}' not found in response: {resp_text}"
            )

        # Check subagent delegation
        if tc["expected_delegation"]:
            assert result.get("delegated_to") == tc["expected_delegation"], (
                f"Evaluation [{tc['eval_id']}] expected delegation to {tc['expected_delegation']} "
                f"but got {result.get('delegated_to')}"
            )


def test_tool_docstrings_and_schemas():
    """Rubric Category 1: Comprehensive Docstrings & Explicit Schemas."""
    for tool_name, meta in TOOLS_REGISTRY.items():
        func = meta["function"]
        schema: Any = meta["schema"]

        # 1. Comprehensive human-readable docstring
        doc = func.__doc__
        assert doc is not None and len(doc.strip()) > 20, f"Tool '{tool_name}' missing descriptive docstring"
        assert "Args:" in doc, f"Tool '{tool_name}' missing Args documentation"
        assert "Returns:" in doc, f"Tool '{tool_name}' missing Returns documentation"

        # 2. Explicit Pydantic JSON Schema
        schema_json = schema.model_json_schema()
        assert "properties" in schema_json, f"Tool '{tool_name}' schema lacks properties specification"


def test_guided_error_handling():
    """Rubric Category 1: Guided Error Handling returns actionable LLM recovery instructions."""
    res = dispatch_tool_call("diagnose_device_connectivity", {})
    assert res.get("status") == "error"
    assert "recovery_guidance" in res
    assert len(res["recovery_guidance"]) > 10


@pytest.mark.asyncio
async def test_pii_redaction_sanitizer(orchestrator):
    """Rubric Category 4: Active scrubbing mechanisms redact sensitive PII before processing."""
    raw_message = "My SSN is 123-45-6789 and my password is 'Secret1234!'."
    sanitized, error = orchestrator.guardrail.on_user_message(raw_message, {})
    assert "[REDACTED_SSN]" in sanitized
    assert "123-45-6789" not in sanitized
    assert "[REDACTED_SECRET]" in sanitized
    assert "Secret1234!" not in sanitized


@pytest.mark.asyncio
async def test_hitl_escalation_confirmation_loop(orchestrator):
    """Rubric Category 3: High-stakes action requires explicit code stop and human confirmation."""
    session_id = "test-hitl-flow"

    # Step 1: Initial request halts for human approval
    turn1 = await orchestrator.process_user_turn(
        session_id=session_id,
        user_message="I need admin access to gcp-prod-data for database maintenance"
    )
    assert "Human Authorization Required" in turn1["response"]

    # Step 2: Human provides explicit confirmation
    turn2 = await orchestrator.process_user_turn(
        session_id=session_id,
        user_message="Yes, I confirm this elevated access request."
    )
    assert "Elevated Access Workflow" in turn2["response"]
    assert "pending_manager_approval" in turn2["response"] or "dispatched" in turn2["response"]


@pytest.mark.asyncio
async def test_history_compaction_and_persistence(orchestrator):
    """Rubric Category 2: History Compaction and Persistent Session State."""
    session_id = "test-compaction-session"

    # Insert 8 turns to exceed the compaction threshold (max_turns=6)
    for i in range(8):
        await orchestrator.process_user_turn(
            session_id=session_id,
            user_message=f"Turn message {i} for connectivity check"
        )

    # Inspect compacted history
    compacted = orchestrator.memory.compact_history(session_id, max_turns=6)
    assert len(compacted) <= 7  # 1 summary prefix + 6 sliding window turns
    assert any("[Compact Context Summary" in turn["content"] for turn in compacted)


@pytest.mark.asyncio
async def test_session_state_keys_persistence(orchestrator):
    """Rubric Category 2: Explicit session state keys persist across conversational turns."""
    session_id = "test-state-keys-session"

    # 1. Set explicit state keys
    orchestrator.memory.set_employee_id(session_id, "EMP-1005")
    orchestrator.memory.set_preferred_os(session_id, "macOS 15.2")

    assert orchestrator.memory.get_employee_id(session_id) == "EMP-1005"
    assert orchestrator.memory.get_preferred_os(session_id) == "macOS 15.2"

    # 2. Process turn and verify temp:active_ticket_id is created and persisted
    res = await orchestrator.process_user_turn(
        session_id=session_id,
        user_message="Please create ticket: GlobalProtect VPN authentication gateway error."
    )
    assert res["status"] == "success"

    active_ticket = orchestrator.memory.get_active_ticket_id(session_id)
    assert active_ticket is not None
    assert active_ticket.startswith("TICK-")

    # 3. Retrieve all state keys map
    all_states = orchestrator.memory.get_all_states(session_id)
    assert all_states.get("user:employee_id") == "EMP-1005"
    assert all_states.get("user:preferred_os") == "macOS 15.2"
    assert all_states.get("temp:active_ticket_id") == active_ticket


@pytest.mark.asyncio
async def test_fastapi_endpoints_e2e():
    """End-to-end integration test of FastAPI /chat and /a2a/message endpoints."""
    from httpx import ASGITransport, AsyncClient

    from server.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Health checks
        health1 = await client.get("/")
        assert health1.status_code == 200
        health2 = await client.get("/health")
        assert health2.status_code == 200
        assert health2.json()["status"] == "healthy"

        # 2. Agent Card
        card = await client.get("/.well-known/agent-card.json")
        assert card.status_code == 200
        assert card.json()["name"] == "Acme Corp Synthetic IT Helpdesk & Access Concierge"

        # 3. Chat Endpoint
        chat_resp = await client.post("/chat", json={"session_id": "test-e2e", "message": "Who is Alice Chen?"})
        assert chat_resp.status_code == 200
        data = chat_resp.json()
        assert "Alice Chen" in data["response"]
        assert data["delegated_to"] == "diagnostics_specialist"

        # 4. A2A Message Endpoint
        a2a_resp = await client.post("/a2a/message", json={
            "sender_agent": "external-triage-agent",
            "session_id": "a2a-e2e",
            "message": "Can you diagnose my laptop connectivity and compliance status?",
            "metadata": {"trace_id": "trace-a2a-test"}
        })
        assert a2a_resp.status_code == 200
        a2a_data = a2a_resp.json()
        assert "Device Diagnostic Report" in a2a_data["response"]


def test_infrastructure_as_code_terraform_config():
    """Rubric Category 5: Infrastructure as Code (IaC) verification for Terraform & Cloud Run.

    Verifies presence and configuration of:
    - Google Cloud Provider and version constraints
    - Cloud Run v2 service with authenticated invocation
    - Least-privilege Service Account with Secret Manager and Cloud Trace IAM roles
    - Google Secret Manager secret definition
    - Google Artifact Registry Docker repository
    - Declarative Knative service.yaml and Cloud Build pipeline
    """
    root_dir = Path(__file__).parent.parent
    tf_main_path = root_dir / "terraform" / "main.tf"
    assert tf_main_path.exists(), "terraform/main.tf must exist in the repository"

    tf_content = tf_main_path.read_text(encoding="utf-8")

    # 1. Provider & Terraform block
    assert 'required_version = ">= 1.5.0"' in tf_content
    assert 'provider "google"' in tf_content

    # 2. Cloud Run Service with minimal privilege SA and no public allUsers
    assert 'resource "google_cloud_run_v2_service" "agent_service"' in tf_content
    assert 'member = "allUsers"' not in tf_content, (
        "Cloud Run must enforce authenticated invocation without allUsers"
    )

    # 3. Artifact Registry for containers
    assert 'resource "google_artifact_registry_repository" "agent_repo"' in tf_content

    # 4. Secret Manager for API keys
    assert 'resource "google_secret_manager_secret" "gemini_api_key"' in tf_content

    # 5. Dedicated Service Account & Least-Privilege IAM Bindings
    assert 'resource "google_service_account" "agent_runner_sa"' in tf_content
    assert "roles/cloudtrace.agent" in tf_content
    assert "roles/secretmanager.secretAccessor" in tf_content

    # 6. Variables and Outputs
    tf_vars_path = root_dir / "terraform" / "variables.tf"
    tf_out_path = root_dir / "terraform" / "outputs.tf"
    assert tf_vars_path.exists(), "terraform/variables.tf must exist"
    assert tf_out_path.exists(), "terraform/outputs.tf must exist"

    # 7. Declarative YAML IaC Specs
    assert (root_dir / "service.yaml").exists(), "Declarative Cloud Run service.yaml must exist"
    assert (root_dir / "cloudbuild.yaml").exists(), "Declarative cloudbuild.yaml must exist"


