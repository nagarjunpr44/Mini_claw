"""
FastAPI backend for MiniClaw.

Provides HTTP/REST API for interacting with the agent.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from api.middleware.logging import LoggingMiddleware
from api.routes.travel_routes import router as travel_router
from core.orchestrator.simple_orchestrator import SimpleOrchestrator
from platforms.base_channel import MessageContext, MessageType
from utils.exceptions import MiniClawError, SessionNotFoundError

logger = logging.getLogger(__name__)


# Pydantic models for API
class ChatRequest(BaseModel):
    """Chat request model."""

    message: str
    user_id: str | None = None
    session_key: str | None = None


class ChatResponse(BaseModel):
    """Chat response model."""

    response: str
    session_key: str
    timestamp: str


class SessionInfo(BaseModel):
    """Session information model."""

    session_key: str
    user_id: str
    channel: str
    created_at: str
    message_count: int


class SkillInfo(BaseModel):
    """Skill information model."""

    name: str
    description: str
    category: str
    parameters: dict[str, Any]


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    uptime: float


def create_app(orchestrator: SimpleOrchestrator, settings: Any) -> FastAPI:
    """
    Create and configure FastAPI application.

    Args:
        orchestrator: Agent orchestrator
        settings: Application settings

    Returns:
        Configured FastAPI app
    """
    app = FastAPI(
        title="MiniClaw API",
        description="Production-grade AI assistant API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Add logging middleware
    app.add_middleware(LoggingMiddleware)
    
    # Include routers
    app.include_router(travel_router)
    
    # Mount static files for web UI
    web_ui_path = Path(__file__).parent.parent / "web_ui"
    app.mount("/static", StaticFiles(directory=str(web_ui_path / "static")), name="static")

    # Store startup time
    startup_time = datetime.now()

    @app.get("/", response_model=dict)
    async def root():
        """Root endpoint."""
        return {"message": "MiniClaw API", "version": "1.0.0", "docs": "/docs"}

    @app.get("/ui", response_class=FileResponse)
    async def web_ui():
        """Serve web UI."""
        return FileResponse(str(web_ui_path / "templates" / "index.html"))

    @app.get("/health", response_model=HealthResponse)
    async def health_check():
        """Health check endpoint."""
        uptime = (datetime.now() - startup_time).total_seconds()
        return HealthResponse(status="healthy", version="1.0.0", uptime=uptime)

    @app.post("/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest):
        """
        Chat with the agent.

        Args:
            request: Chat request with message and optional user/session identifiers

        Returns:
            Chat response
        """
        try:
            # Generate user_id and session_key if not provided
            user_id = request.user_id or "http_user"
            session_key = request.session_key or f"http_{user_id}"

            logger.info(f"Chat request from {user_id}: {request.message[:50]}...")

            # Route message through orchestrator
            response = await orchestrator.run_conversation(
                session_key=session_key,
                user_message=request.message,
                user_id=user_id,
                channel="http",
            )

            return ChatResponse(
                response=response,
                session_key=session_key,
                timestamp=datetime.now().isoformat(),
            )

        except MiniClawError as e:
            logger.error(f"Chat failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @app.get("/sessions", response_model=list[SessionInfo])
    async def list_sessions():
        """
        List all sessions.

        Returns:
            List of session information
        """
        try:
            sessions = await orchestrator.session_store.list_sessions()

            result = []
            for session_key in sessions:
                try:
                    metadata = await orchestrator.session_store.load_metadata(session_key)
                    messages = await orchestrator.session_store.load_messages(session_key)

                    result.append(
                        SessionInfo(
                            session_key=session_key,
                            user_id=metadata.user_id,
                            channel=metadata.channel,
                            created_at=metadata.created_at.isoformat(),
                            message_count=len(messages),
                        )
                    )
                except Exception as e:
                    logger.warning(f"Failed to load session {session_key}: {e}")
                    continue

            return result

        except Exception as e:
            logger.error(f"Failed to list sessions: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to list sessions")

    @app.get("/sessions/{session_key}", response_model=dict)
    async def get_session(session_key: str):
        """
        Get session details.

        Args:
            session_key: Session identifier

        Returns:
            Session details with messages
        """
        try:
            if not await orchestrator.session_store.session_exists(session_key):
                raise HTTPException(status_code=404, detail="Session not found")

            metadata = await orchestrator.session_store.load_metadata(session_key)
            messages = await orchestrator.session_store.load_messages(session_key)
            memory_facts = await orchestrator.session_store.load_memory(session_key)

            return {
                "session_key": session_key,
                "user_id": metadata.user_id,
                "channel": metadata.channel,
                "created_at": metadata.created_at.isoformat(),
                "updated_at": metadata.updated_at.isoformat(),
                "message_count": len(messages),
                "messages": [{"role": msg.role, "content": msg.content, "timestamp": msg.timestamp.isoformat()} for msg in messages],
                "memory_facts": memory_facts,
            }

        except SessionNotFoundError:
            raise HTTPException(status_code=404, detail="Session not found")
        except Exception as e:
            logger.error(f"Failed to get session: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to get session")

    @app.get("/skills", response_model=list[SkillInfo])
    async def list_skills():
        """
        List all available skills.

        Returns:
            List of skill information
        """
        try:
            skills = orchestrator.skill_manager.registry.list_all()

            return [
                SkillInfo(
                    name=skill.name,
                    description=skill.description,
                    category=skill.category,
                    parameters=skill.input_schema.model_json_schema() if skill.input_schema else {},
                )
                for skill in skills
            ]

        except Exception as e:
            logger.error(f"Failed to list skills: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to list skills")

    @app.get("/commits/{session_key}", response_model=list[dict])
    async def get_session_commits(session_key: str):
        """
        Get git commits for a session.

        Args:
            session_key: Session identifier

        Returns:
            List of commit information
        """
        try:
            from utils.git_helper import get_session_commits

            commits = await get_session_commits(session_key)

            return [
                {
                    "hash": commit["hash"],
                    "message": commit["message"],
                    "author": commit["author"],
                    "date": commit["date"],
                }
                for commit in commits
            ]

        except Exception as e:
            logger.error(f"Failed to get commits: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to get commits")

    return app
