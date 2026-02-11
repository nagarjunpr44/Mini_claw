"""
Supervisor Orchestrator using LangGraph.

Multi-agent orchestration with hierarchical supervisor pattern.
"""

import logging
import random
from typing import Any

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from config.settings import Settings
from core.agents.state import AgentState
from core.agents.supervisor_agent import SupervisorAgent
from core.agents.specialists.research_specialist import ResearchSpecialist
from core.agents.specialists.code_specialist import CodeSpecialist
from core.agents.specialists.writing_specialist import WritingSpecialist
from core.agents.specialists.data_specialist import DataSpecialist
from core.agents.specialists.travel_specialist import TravelSpecialist
from core.llm.provider import LLMFactory
from core.memory.context_builder import ContextBuilder
from core.memory.embeddings_manager import EmbeddingsManager
from core.memory.session_store import SessionStore
from core.memory.vector_store import VectorStore
from core.skills.skill_manager import SkillManager
from utils.git_helper import auto_commit

logger = logging.getLogger(__name__)


class SupervisorOrchestrator:
    """
    LangGraph-based multi-agent orchestrator with hierarchical supervisor.
    
    Workflow:
    1. Load memory context
    2. Supervisor analyzes task and routes to specialist
    3. Specialist executes task
    4. Loop back to supervisor (checks if more work needed)
    5. When done, synthesize final response
    6. Update memory with results
    """
    
    def __init__(self, settings: Settings):
        """
        Initialize orchestrator with all required components.
        
        Args:
            settings: Application settings
        """
        self.settings = settings

        # Initialize components (same as SimpleOrchestrator)
        self.session_store = SessionStore(settings.sessions_dir)

        # Initialize embeddings and vector store
        self.embeddings_manager = EmbeddingsManager(
            api_key=settings.llm.openai_api_key,
            model=settings.llm.openai_embedding_model,
            cache_size=settings.memory.embedding_cache_size,
        )

        self.vector_store = VectorStore(
            persist_dir=settings.chromadb_dir,
            collection_name="miniclaw_knowledge",
            embeddings_manager=self.embeddings_manager,
        )

        # Initialize context builder
        self.context_builder = ContextBuilder(
            session_store=self.session_store,
            vector_store=self.vector_store,
            max_tokens=settings.memory.max_context_tokens,
            rag_top_k=settings.memory.rag_top_k,
            rag_similarity_threshold=settings.memory.rag_similarity_threshold,
        )

        # Initialize skill manager
        self.skill_manager = SkillManager(
            skills_dir=settings.data_dir.parent / "skills",
            default_timeout=settings.agent.skill_execution_timeout,
        )

        # Discover and register skills
        skill_count = self.skill_manager.discover_and_register_skills()
        logger.info(f"Loaded {skill_count} skills")

        # Initialize LLM provider
        self.llm_provider = LLMFactory.get_provider(
            provider_name=settings.llm.default_provider,
            api_key=(
                settings.llm.openai_api_key
                if settings.llm.default_provider == "openai"
                else settings.llm.anthropic_api_key
            ),
            model=(
                settings.llm.openai_model
                if settings.llm.default_provider == "openai"
                else settings.llm.anthropic_model
            ),
        )
        
        # Initialize multi-agent components
        self.supervisor = SupervisorAgent(self.llm_provider, logger)
        
        # Fast LLM for simple queries (gpt-4o-mini is ~3x faster than main model)
        self.fast_llm = LLMFactory.get_provider(
            provider_name="openai",
            api_key=settings.llm.openai_api_key,
            model="gpt-4o-mini",
        )
        
        self.specialists = {
            "research": ResearchSpecialist(
                self.llm_provider, self.skill_manager, settings, logger
            ),
            "code": CodeSpecialist(
                self.llm_provider, self.skill_manager, settings, logger
            ),
            "writing": WritingSpecialist(
                self.llm_provider, self.skill_manager, settings, logger
            ),
            "data": DataSpecialist(
                self.llm_provider, self.skill_manager, settings, logger
            ),
            "travel": TravelSpecialist(
                self.llm_provider, self.skill_manager, settings, logger
            )
        }
        
        # Checkpointing setup (before building graph)
        self.checkpointer = None
        if settings.orchestration.enable_checkpointing:
            self.checkpointer = MemorySaver()
            logger.info("Checkpointing enabled with MemorySaver")
        
        # Build LangGraph workflow
        self.graph = self._build_graph()
        
        logger.info("SupervisorOrchestrator initialized with multi-agent workflow")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph StateGraph with all nodes and edges."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("memory_load", self._memory_load_node)
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("research_specialist", self._research_node)
        workflow.add_node("code_specialist", self._code_node)
        workflow.add_node("writing_specialist", self._writing_node)
        workflow.add_node("data_specialist", self._data_node)
        workflow.add_node("travel_specialist", self._travel_node)
        workflow.add_node("synthesize", self._synthesize_node)
        workflow.add_node("memory_update", self._memory_update_node)
        
        # Set entry point
        workflow.set_entry_point("memory_load")
        
        # Memory load → Supervisor
        workflow.add_edge("memory_load", "supervisor")
        
        # Supervisor → Specialists (conditional routing)
        workflow.add_conditional_edges(
            "supervisor",
            self._route_from_supervisor,
            {
                "research": "research_specialist",
                "code": "code_specialist",
                "writing": "writing_specialist",
                "data": "data_specialist",
                "travel": "travel_specialist",
                "synthesize": "synthesize"
            }
        )
        
        # All specialists loop back to supervisor
        for specialist in ["research_specialist", "code_specialist", "writing_specialist", "data_specialist", "travel_specialist"]:
            workflow.add_edge(specialist, "supervisor")
        
        # Synthesize → Memory Update → END
        workflow.add_edge("synthesize", "memory_update")
        workflow.add_edge("memory_update", END)
        
        return workflow.compile(checkpointer=self.checkpointer)
    
    # ===== Node Functions =====
    
    async def _memory_load_node(self, state: AgentState) -> AgentState:
        """Load relevant memory context."""
        logger.info("Loading memory context...")
        
        try:
            # Build context using context builder
            context = await self.context_builder.build_context(
                session_key=state["session_key"],
                user_query=state.get("messages", [{}])[-1].get("content", ""),
                include_rag=True,
                max_recent_messages=self.settings.memory.max_context_tokens // 100
            )
            
            state["context"] = context
            logger.info("Memory context loaded")
            
        except Exception as e:
            logger.error(f"Memory load failed: {e}", exc_info=True)
            state["context"] = None
        
        return state
    
    async def _supervisor_node(self, state: AgentState) -> AgentState:
        """Supervisor makes routing decision."""
        iteration = state["metadata"].get("iteration", 0)
        max_iterations = self.settings.orchestration.max_supervisor_iterations
        max_same_calls = self.settings.orchestration.max_same_specialist_calls
        
        logger.info(f"Supervisor iteration {iteration}/{max_iterations}")
        
        # Check iteration limit
        if iteration >= max_iterations:
            logger.warning(f"Max iterations reached ({max_iterations}), synthesizing")
            state["metadata"]["supervisor_decision"] = {
                "specialist": "synthesize",
                "subtask": "Synthesize due to iteration limit",
                "reasoning": "Maximum iterations reached",
                "original_task": state.get("messages", [{}])[-1].get("content", "")
            }
            return state
        
        # Make routing decision (using last user message as task)
        task = state.get("messages", [{}])[-1].get("content", "")
        
        # Temporarily set task for supervisor
        temp_state = {**state, "task": task}
        decision = await self.supervisor.route_task(temp_state)
        
        # Enforce same-specialist limit
        chosen = decision.get("specialist", "synthesize")
        if chosen != "synthesize":
            specialist_outputs = state["metadata"].get("specialist_outputs", [])
            call_count = sum(1 for o in specialist_outputs if o.get("specialist") == chosen)
            if call_count >= max_same_calls:
                logger.warning(
                    f"Specialist '{chosen}' already called {call_count} time(s) "
                    f"(limit={max_same_calls}), forcing synthesize"
                )
                decision = {
                    "specialist": "synthesize",
                    "subtask": f"Synthesize from {chosen} results (same-specialist limit reached)",
                    "reasoning": f"{chosen} already called {call_count} time(s), synthesizing available data"
                }
        
        state["metadata"]["supervisor_decision"] = {
            **decision,
            "original_task": task
        }
        state["metadata"]["iteration"] = iteration + 1
        
        return state
    
    async def _research_node(self, state: AgentState) -> AgentState:
        """Research specialist node."""
        logger.info("Executing Research specialist...")
        state = await self.specialists["research"].execute(state)
        return state
    
    async def _code_node(self, state: AgentState) -> AgentState:
        """Code specialist node."""
        logger.info("Executing Code specialist...")
        state = await self.specialists["code"].execute(state)
        return state
    
    async def _writing_node(self, state: AgentState) -> AgentState:
        """Writing specialist node."""
        logger.info("Executing Writing specialist...")
        state = await self.specialists["writing"].execute(state)
        return state
    
    async def _data_node(self, state: AgentState) -> AgentState:
        """Data specialist node."""
        logger.info("Executing Data specialist...")
        state = await self.specialists["data"].execute(state)
        return state
    
    async def _travel_node(self, state: AgentState) -> AgentState:
        """Travel specialist node."""
        logger.info("🧳 Executing Travel specialist...")
        state = await self.specialists["travel"].execute(state)
        return state
    
    async def _synthesize_node(self, state: AgentState) -> AgentState:
        """Synthesize final response."""
        logger.info("Synthesizing final response...")
        
        # Create temporary state with task for synthesis
        task = state.get("messages", [{}])[-1].get("content", "")
        temp_state = {**state, "task": task}
        
        final_response = await self.supervisor.synthesize_response(temp_state)
        state["final_response"] = final_response
        
        return state
    
    async def _memory_update_node(self, state: AgentState) -> AgentState:
        """Update memory with task results and extract facts."""
        logger.info("Updating memory...")
        
        try:
            # Append assistant message to session
            await self.session_store.append_message(
                session_key=state["session_key"],
                role="assistant",
                content=state.get("final_response", ""),
                metadata={
                    "specialists_used": [
                        out["specialist"]
                        for out in state["metadata"].get("specialist_outputs", [])
                    ],
                    "iteration_count": state["metadata"].get("iteration", 0)
                }
            )
            logger.info("Memory updated successfully")
            
        except Exception as e:
            logger.error(f"Memory update failed: {e}", exc_info=True)
        
        # Extract and store long-term memory facts
        try:
            user_message = state.get("messages", [{}])[-1].get("content", "")
            assistant_response = state.get("final_response", "")
            
            if user_message and assistant_response:
                extraction_messages = [
                    {
                        "role": "system",
                        "content": """Extract key facts about the user from this conversation. Return a JSON object with a "facts" array.

Only include notable information like:
- User preferences or interests
- Personal information they shared
- Important decisions or actions taken
- Topics they frequently ask about
- Context that should be remembered for future conversations

If there are no notable facts to remember, return {"facts": []}.
Return format: {"facts": ["fact 1", "fact 2", ...]}""",
                    },
                    {
                        "role": "user",
                        "content": f"User: {user_message}\nAssistant: {assistant_response}",
                    },
                ]
                
                response = await self.llm_provider.agenerate(
                    extraction_messages, temperature=0.2, max_tokens=300
                )
                content = response.get("content", "") or response.get("text", "")
                if isinstance(content, list):
                    content = content[0].get("text", "") if content else ""
                
                # Parse facts from JSON
                import json
                start_idx = content.find("{")
                end_idx = content.rfind("}") + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = content[start_idx:end_idx]
                    data = json.loads(json_str)
                    facts = data.get("facts", [])
                    
                    if facts:
                        await self.session_store.update_memory(
                            state["session_key"], facts
                        )
                        logger.info(f"Extracted and saved {len(facts)} memory facts")
                    else:
                        logger.debug("No notable facts to extract")
                        
        except Exception as e:
            logger.warning(f"Memory fact extraction failed: {e}")
        
        # Index conversation in vector store for RAG retrieval
        try:
            user_message = state.get("messages", [{}])[-1].get("content", "")
            assistant_response = state.get("final_response", "")
            
            if user_message and assistant_response:
                from datetime import datetime
                conversation_text = f"User: {user_message}\nAssistant: {assistant_response}"
                await self.vector_store.add_documents(
                    docs=[conversation_text],
                    metadatas=[{
                        "session_key": state["session_key"],
                        "user_id": state.get("user_id", ""),
                        "timestamp": datetime.now().isoformat(),
                        "type": "conversation",
                    }]
                )
                logger.debug("Indexed conversation in vector store")
        except Exception as e:
            logger.warning(f"Vector store indexing failed: {e}")
        
        return state
    
    # ===== Routing Functions =====
    
    def _route_from_supervisor(self, state: AgentState) -> str:
        """
        Conditional edge function: route based on supervisor's decision.
        
        Returns the next node name.
        """
        decision = state["metadata"].get("supervisor_decision", {})
        specialist = decision.get("specialist", "synthesize")
        
        logger.info(f"Routing to: {specialist}")
        
        # Map specialist names to node names
        routing_map = {
            "research": "research",
            "code": "code",
            "writing": "writing",
            "data": "data",
            "synthesize": "synthesize"
        }
        
        return routing_map.get(specialist, "synthesize")
    
    # ===== Public API =====
    
    # Static response pools for zero-latency replies
    GREETING_RESPONSES = [
        "Hey! What's up?",
        "Yo! What can I do for you?",
        "Hey there! How can I help?",
        "What's good? Need anything?",
        "Hey! 👋",
        "Sup! Need something?",
        "Hey! Fire away.",
        "Yo! What do you need?",
    ]
    
    THANKS_RESPONSES = [
        "No problem! 🙌",
        "Anytime!",
        "You're welcome!",
        "Happy to help!",
        "Got you! 👊",
    ]
    
    ACKNOWLEDGE_RESPONSES = [
        "Got it! 👍",
        "Cool!",
        "Alright!",
        "Sure thing!",
        "Noted!",
    ]
    
    def _is_simple_query(self, message: str) -> bool:
        """Fast detection of simple queries that can bypass the supervisor graph."""
        message_lower = message.lower().strip()
        message_len = len(message.split())
        
        # Simple greetings (1-2 words)
        simple_greetings = [
            "hi", "hello", "hey", "yo", "sup", "wassup", "howdy",
            "good morning", "good afternoon", "good evening", "good night",
            "thanks", "thank you", "ok", "okay", "cool", "nice", "great"
        ]
        
        if message_lower in simple_greetings or message_len <= 2:
            # But exclude memory queries even if short
            memory_keywords = ["remember", "recall", "what", "when", "where", "who", "how", "why"]
            if not any(kw in message_lower for kw in memory_keywords):
                return True
        
        # Action keywords that need supervisor routing
        action_keywords = [
            "search", "find", "look up", "research", "create", "make",
            "build", "write", "edit", "delete", "run", "execute",
            "analyze", "calculate", "process", "note", "todo", "remember"
        ]
        
        if any(kw in message_lower for kw in action_keywords):
            return False
        
        # Short questions are simple
        if message_len <= 5 and message.strip().endswith("?"):
            return True
        
        return False
    
    def _get_static_response(self, message: str) -> str | None:
        """Return an instant static response if the message is a greeting/acknowledgement."""
        message_lower = message.lower().strip().rstrip("!.")
        
        greetings = {
            "hi", "hello", "hey", "yo", "sup", "wassup", "howdy",
            "heya", "hola", "hii", "hiii", "yoo", "yooo"
        }
        
        thanks = {"thanks", "thank you", "thx", "ty", "tysm", "thank u"}
        
        acks = {"ok", "okay", "cool", "nice", "great", "alright", "k", "kk", "sure", "np", "fine"}
        
        good_times = {"good morning", "good afternoon", "good evening", "good night", "gm", "gn"}
        
        if message_lower in greetings:
            return random.choice(self.GREETING_RESPONSES)
        if message_lower in thanks:
            return random.choice(self.THANKS_RESPONSES)
        if message_lower in acks:
            return random.choice(self.ACKNOWLEDGE_RESPONSES)
        if message_lower in good_times:
            time_responses = {
                "good morning": "Good morning! ☀️ What's on the agenda?",
                "gm": "Good morning! ☀️ What's on the agenda?",
                "good afternoon": "Good afternoon! What can I help with?",
                "good evening": "Good evening! Need anything?",
                "good night": "Good night! 🌙",
                "gn": "Good night! Sleep well! 🌙",
            }
            return time_responses.get(message_lower, "Hey! How's it going?")
        
        return None
    
    async def _fast_response(self, user_message: str, session_key: str) -> str:
        """Generate instant response for simple queries without full graph."""
        # Try zero-LLM static response first (truly instant)
        static = self._get_static_response(user_message)
        if static:
            logger.info("Using static response (zero-LLM)")
            return static
        
        # For slightly complex simple queries, use a fast model
        logger.info("Using fast-model for simple query")
        
        system_prompt = """You are MiniClaw, a helpful AI assistant. Respond briefly and naturally.

Keep it short (1-2 sentences max) and friendly."""
        
        user_prompt = f"User said: {user_message}\n\nGive a brief, natural response."
        
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # Use fast LLM (gpt-4o-mini) for quick responses
            response = await self.fast_llm.agenerate(
                messages, temperature=0.9, max_tokens=80
            )
            return response.get("content", "") or response.get("text", "Hey! How can I help?")
        except Exception as e:
            logger.error(f"Fast response failed: {e}")
            return "Hey! How can I help?"
    
    async def run_conversation(
        self, session_key: str, user_message: str, user_id: str, channel: str = "unknown"
    ) -> str:
        """
        Run a conversation turn using multi-agent workflow.
        
        Args:
            session_key: Session identifier
            user_message: User's message
            user_id: User identifier
            channel: Channel name (telegram, discord, http)
        
        Returns:
            Assistant's response
        """
        logger.info(f"Running multi-agent conversation for session {session_key}")
        
        try:
            # Create session if it doesn't exist
            if not await self.session_store.session_exists(session_key):
                await self.session_store.create_session(
                    session_key=session_key, user_id=user_id, channel=channel
                )
            
            # Append user message
            await self.session_store.append_message(
                session_key=session_key, role="user", content=user_message
            )
            
            # Fast-path check for simple queries
            if self._is_simple_query(user_message):
                logger.info("Simple query detected, using fast-path")
                final_response = await self._fast_response(user_message, session_key)
                
                # Quick memory update (skip fact extraction for trivial exchanges)
                await self.session_store.append_message(
                    session_key=session_key,
                    role="assistant",
                    content=final_response,
                    metadata={"fast_path": True}
                )
                logger.info("Fast-path response completed")
                return final_response
            
            # Initialize state
            initial_state: AgentState = {
                "messages": [{"role": "user", "content": user_message}],
                "session_key": session_key,
                "user_id": user_id,
                "context": None,
                "current_intent": None,
                "plan": [],
                "skill_results": {},
                "final_response": None,
                "next_agent": None,
                "metadata": {
                    "iteration": 0,
                    "specialist_outputs": [],
                    "supervisor_decision": {},
                },
                "iteration_count": 0,
            }
            
            # Execute graph
            config = {"configurable": {"thread_id": session_key}}
            final_state = await self.graph.ainvoke(initial_state, config=config)
            
            final_response = final_state.get(
                "final_response", "I apologize, but I couldn't generate a response."
            )
            
            # Auto-commit if enabled
            if self.settings.git_config.auto_commit:
                if self.settings.git_config.commit_frequency == "per_message":
                    try:
                        await auto_commit(
                            message=f"Session {session_key}: new message",
                            files=[f"data/sessions/{session_key}/"],
                        )
                    except Exception as e:
                        logger.warning(f"Git auto-commit failed: {e}")
            
            specialists_used = len(final_state["metadata"].get("specialist_outputs", []))
            logger.info(
                f"Multi-agent conversation completed. "
                f"Specialists used: {specialists_used}"
            )
            
            return final_response
            
        except Exception as e:
            logger.error(f"Multi-agent conversation failed: {e}", exc_info=True)
            return f"I encountered an error: {e}"
