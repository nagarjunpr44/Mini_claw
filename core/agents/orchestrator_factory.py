"""
Orchestrator Factory.

Creates the appropriate orchestrator based on configuration.
"""

import logging
from typing import Any, Literal

from config.settings import Settings


OrchestratorType = Literal["simple", "supervisor"]


class OrchestratorFactory:
    """
    Factory for creating orchestrators.
    
    Supports:
    - simple: Single-agent linear orchestration (default, backward compatible)
    - supervisor: Multi-agent hierarchical orchestration with LangGraph
    """
    
    @staticmethod
    def create(
        settings: Settings,
        logger: logging.Logger | None = None
    ) -> Any:
        """
        Create orchestrator instance based on settings.
        
        Args:
            settings: Application settings (includes orchestrator_type in settings.orchestration)
            logger: Optional logger
        
        Returns:
            Orchestrator instance (SimpleOrchestrator or SupervisorOrchestrator)
        
        Raises:
            ValueError: If orchestrator_type is invalid
        """
        logger = logger or logging.getLogger(__name__)
        
        orchestrator_type = settings.orchestration.orchestrator_type
        
        if orchestrator_type == "simple":
            logger.info("Creating SimpleOrchestrator (single-agent)")
            from core.orchestrator.simple_orchestrator import SimpleOrchestrator
            return SimpleOrchestrator(settings)
        
        elif orchestrator_type == "supervisor":
            logger.info("Creating SupervisorOrchestrator (LangGraph multi-agent)")
            from core.orchestrator.supervisor_orchestrator import SupervisorOrchestrator
            return SupervisorOrchestrator(settings)
        
        else:
            raise ValueError(
                f"Invalid orchestrator_type '{orchestrator_type}'. "
                f"Must be 'simple' or 'supervisor'."
            )
