"""FastAPI Server exposing A2A Protocol and Interactive Chat Endpoints.

Implements:
- /.well-known/agent-card.json
- /chat (user interaction endpoint)
- /a2a/message (Agent-to-Agent protocol communication endpoint)
- OpenTelemetry Distributed Tracing context propagation
"""

import os
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

from agent.root_orchestrator import HelpdeskOrchestrator
from mcp_tools.synthetic_db import init_db
from server.agent_card import get_agent_card

# Initialize database on startup


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Acme Corp Synthetic IT Helpdesk & Access Concierge",
    description="A2A-enabled Multi-Agent IT Helpdesk with MCP tools, OpenTelemetry, and Runner Security Plugin",
    version="1.0.0",
    lifespan=lifespan
)

orchestrator = HelpdeskOrchestrator()


class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(default="session-default", description="Conversation session ID")
    message: str = Field(..., description="User query or IT request")


class ChatResponse(BaseModel):
    session_id: str
    response: str
    status: str
    delegated_to: Optional[str] = None
    trace_id: str


class A2AMessageRequest(BaseModel):
    sender_agent: str = Field(..., description="A2A calling agent identifier")
    session_id: str = Field(default="a2a-session", description="Cross-agent session identifier")
    message: str = Field(..., description="Message payload from external agent")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


@app.get("/")
@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "acme-it-helpdesk-agent"}


@app.get("/.well-known/agent-card.json")
def get_well_known_agent_card(request: Request):
    """Exposes dynamic A2A protocol agent-card."""
    base_url = str(request.base_url).rstrip("/")
    return get_agent_card(host=base_url)


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """Interactive chat endpoint for employees and users."""
    session_id = req.session_id or "session-default"
    res = await orchestrator.process_user_turn(
        session_id=session_id,
        user_message=req.message
    )
    return ChatResponse(**res)


@app.post("/a2a/message", response_model=ChatResponse)
async def a2a_message_endpoint(req: A2AMessageRequest):
    """A2A protocol endpoint for receiving delegated requests from peer agents."""
    trace_id = req.metadata.get("trace_id") if req.metadata else None
    res = await orchestrator.process_user_turn(
        session_id=req.session_id,
        user_message=req.message,
        trace_id=trace_id
    )
    return ChatResponse(**res)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
