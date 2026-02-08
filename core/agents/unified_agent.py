"""
Unified agent combining memory, planning, execution, and response.

Implements a single-agent flow that can be upgraded to multi-agent later.
"""

import json
import logging
from pathlib import Path
from typing import Any

from core.agents.base_agent import BaseAgent
from core.agents.state import AgentState
from core.llm.provider import LLMProvider
from core.llm.tool_formatter import format_tool_call_for_execution, format_tools_for_provider
from core.memory.context_builder import ContextBuilder
from core.memory.session_store import SessionStore
from core.skills.base_skill import SkillContext
from core.skills.skill_manager import SkillManager

logger = logging.getLogger(__name__)


class UnifiedAgent(BaseAgent):
    """
    Single agent that handles the full conversation flow:
    1. Memory: Load context from session + RAG
    2. Planning: Decide what skills to use
    3. Execution: Run skills and collect results
    4. Response: Generate final answer
    5. Memory Update: Extract and store new facts
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        skill_manager: SkillManager,
        context_builder: ContextBuilder,
        session_store: SessionStore,
        settings: Any,
    ):
        """
        Initialize unified agent.

        Args:
            llm_provider: LLM provider for generation
            skill_manager: Skill manager for execution
            context_builder: Context builder for memory
            session_store: Session store for memory updates
            settings: Application settings
        """
        super().__init__("unified")
        self.llm = llm_provider
        self.skill_manager = skill_manager
        self.context_builder = context_builder
        self.session_store = session_store
        self.settings = settings

    async def _step1_memory(self, state: AgentState) -> AgentState:
        """Step 1: Load context from memory."""
        self.logger.info("Step 1: Loading memory context")

        session_key = state["session_key"]
        user_message = state["messages"][-1]["content"] if state["messages"] else ""

        # Build context
        context = await self.context_builder.build_context(
            session_key=session_key, user_query=user_message, include_rag=True
        )

        state["context"] = context
        self.logger.debug(f"Context loaded: {len(context)} characters")

        return state

    async def _step2_planning(self, state: AgentState) -> AgentState:
        """Step 2: Plan which skills to use."""
        self.logger.info("Step 2: Planning")

        # Get all available skills
        skills = self.skill_manager.registry.list_all()
        skill_descriptions = "\n".join(
            [f"- {skill.name}: {skill.description}" for skill in skills]
        )

        # Build planning prompt
        user_message = state["messages"][-1]["content"] if state["messages"] else ""
        context = state.get("context", "")

        planning_messages = [
            {
                "role": "system",
                "content": f"""You are a planning assistant. Given a user request and available skills, create a plan.

Available Skills:
{skill_descriptions}

**IMPORTANT GUIDELINES:**
- If the user asks about **current/recent/latest** information, news, or events → USE web_search skill
- If the user asks to "search", "find", "look up", or "get information" → USE web_search skill
- If the user asks about specific facts that might change over time → USE web_search skill
- If the user wants to read/write files, execute commands, manage notes/todos → USE the appropriate skill
- ONLY skip skills if the request is purely conversational (greetings, clarifications, etc.)

Respond with a JSON object containing:
- "needs_skills": boolean (true if ANY skill should be used)
- "plan": list of strings (step-by-step plan)
- "skills_to_use": list of skill names to execute (e.g., ["web_search"])

Example 1: "latest OpenAI news" → {{"needs_skills": true, "plan": ["Search web for latest OpenAI news", "Summarize results"], "skills_to_use": ["web_search"]}}
Example 2: "hello" → {{"needs_skills": false, "plan": ["Greet user"], "skills_to_use": []}}""",
            },
            {"role": "user", "content": f"Context:\n{context}\n\nUser Request: {user_message}"},
        ]

        # Generate plan
        response = await self.llm.agenerate(planning_messages, temperature=0.3)

        # Parse plan from response
        try:
            # Try to extract JSON from response
            content = response["content"]
            if isinstance(content, list):
                content = content[0]["text"] if content else ""

            # Find JSON in response
            start_idx = content.find("{")
            end_idx = content.rfind("}") + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = content[start_idx:end_idx]
                plan_data = json.loads(json_str)

                state["plan"] = plan_data.get("plan", [])
                state["metadata"] = state.get("metadata", {})
                state["metadata"]["needs_skills"] = plan_data.get("needs_skills", False)
                state["metadata"]["skills_to_use"] = plan_data.get("skills_to_use", [])

                self.logger.info(f"Plan created: {len(state['plan'])} steps")
            else:
                # No JSON found, create simple plan
                state["plan"] = ["Respond directly to user query"]
                state["metadata"] = {"needs_skills": False, "skills_to_use": []}
                self.logger.warning("Could not parse plan JSON, using direct response")

        except Exception as e:
            self.logger.warning(f"Failed to parse plan: {e}")
            state["plan"] = ["Respond directly to user query"]
            state["metadata"] = {"needs_skills": False, "skills_to_use": []}

        return state

    async def _step3_execution(self, state: AgentState) -> AgentState:
        """Step 3: Execute planned skills."""
        self.logger.info("Step 3: Executing skills")

        metadata = state.get("metadata", {})
        needs_skills = metadata.get("needs_skills", False)
        skills_to_use = metadata.get("skills_to_use", [])

        if not needs_skills or not skills_to_use:
            self.logger.info("No skills needed, skipping execution")
            state["skill_results"] = {}
            return state

        # Build skill context
        skill_context = SkillContext(
            session_key=state["session_key"],
            user_id=state["user_id"],
            logger=self.logger,
            settings=self.settings,
        )

        # Get user message for skill execution
        user_message = state["messages"][-1]["content"] if state["messages"] else ""

        # Execute skills with LLM tool calling
        skills = [self.skill_manager.registry.get(name) for name in skills_to_use if self.skill_manager.registry.has(name)]
        tool_defs = format_tools_for_provider(skills, self.llm.provider_name)

        execution_messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant that uses tools to answer questions. Call the appropriate tools to fulfill the user's request.",
            },
            {"role": "user", "content": user_message},
        ]

        # Get LLM to call tools
        try:
            response = await self.llm.agenerate(
                execution_messages, tools=tool_defs, temperature=0.2
            )

            # Execute tool calls
            tool_calls = response.get("tool_calls", [])
            results = {}

            for tool_call in tool_calls:
                skill_name, params = format_tool_call_for_execution(tool_call)

                if skill_name:
                    self.logger.info(f"Executing skill: {skill_name}")
                    result = await self.skill_manager.execute_skill(
                        skill_name, params, skill_context
                    )
                    results[skill_name] = result

            state["skill_results"] = results
            self.logger.info(f"Executed {len(results)} skills")

        except Exception as e:
            self.logger.error(f"Skill execution failed: {e}", exc_info=True)
            state["skill_results"] = {"error": str(e)}

        return state

    async def _step4_response(self, state: AgentState) -> AgentState:
        """Step 4: Generate final response."""
        self.logger.info("Step 4: Generating response")

        user_message = state["messages"][-1]["content"] if state["messages"] else ""
        context = state.get("context", "")
        plan = state.get("plan", [])
        skill_results = state.get("skill_results", {})

        # Build response prompt
        response_messages = [
            {
                "role": "system",
                "content": f"""You are a helpful AI assistant. Generate a natural, conversational response to the user.

Context:
{context}

Plan:
{chr(10).join(f'{i+1}. {step}' for i, step in enumerate(plan))}""",
            }
        ]

        # Add skill results if any
        if skill_results:
            results_text = "Skill Execution Results:\n"
            for skill_name, result in skill_results.items():
                success = result.get("success", False)
                result_data = result.get("result", {})
                results_text += f"\n{skill_name}: {'Success' if success else 'Failed'}\n"
                results_text += f"  {json.dumps(result_data, indent=2)}\n"

            response_messages.append({"role": "system", "content": results_text})

        response_messages.append({"role": "user", "content": user_message})

        # Generate response
        response = await self.llm.agenerate(response_messages, temperature=0.7)

        content = response["content"]
        if isinstance(content, list):
            content = content[0].get("text", "") if content else ""

        state["final_response"] = content
        self.logger.info(f"Response generated: {len(content)} characters")

        return state

    async def _step5_memory_update(self, state: AgentState) -> AgentState:
        """Step 5: Extract and store new memory facts."""
        self.logger.info("Step 5: Updating memory")

        # Extract facts from conversation
        user_message = state["messages"][-1]["content"] if state["messages"] else ""
        assistant_response = state.get("final_response", "")

        # Use LLM to extract key facts
        extraction_messages = [
            {
                "role": "system",
                "content": """Extract key facts about the user from this conversation. Return a JSON array of facts.

Only include notable information like:
- User preferences
- Personal information
- Important decisions or actions
- Context that should be remembered

Return format: {"facts": ["fact 1", "fact 2", ...]}""",
            },
            {
                "role": "user",
                "content": f"User: {user_message}\nAssistant: {assistant_response}",
            },
        ]

        try:
            response = await self.llm.agenerate(extraction_messages, temperature=0.2)
            content = response["content"]
            if isinstance(content, list):
                content = content[0].get("text", "") if content else ""

            # Parse facts
            start_idx = content.find("{")
            end_idx = content.rfind("}") + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = content[start_idx:end_idx]
                data = json.loads(json_str)
                facts = data.get("facts", [])

                if facts:
                    await self.session_store.update_memory(state["session_key"], facts)
                    self.logger.info(f"Updated memory with {len(facts)} facts")

        except Exception as e:
            self.logger.warning(f"Memory extraction failed: {e}")

        return state

    async def arun(self, state: AgentState) -> AgentState:
        """Execute full agent workflow."""
        self.logger.info(f"Running unified agent for session {state['session_key']}")

        # Execute all steps in sequence
        state = await self._step1_memory(state)
        state = await self._step2_planning(state)
        state = await self._step3_execution(state)
        state = await self._step4_response(state)
        state = await self._step5_memory_update(state)

        # Set next_agent to None (workflow complete)
        state["next_agent"] = None

        return state
