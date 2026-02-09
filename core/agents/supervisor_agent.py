"""
Supervisor Agent.

Makes intelligent routing decisions to delegate tasks to specialists.
"""

import json
import logging
from typing import Any

from core.agents.state import AgentState
from core.llm.provider import LLMProvider


class SupervisorAgent:
    """
    Supervisor that analyzes tasks and routes to appropriate specialists.
    
    Uses LLM to make intelligent routing decisions based on:
    - Task requirements
    - Specialist capabilities
    - Previous specialist outputs
    - Overall conversation context
    """
    
    def __init__(self, llm: LLMProvider, logger: logging.Logger | None = None):
        self.llm = llm
        self.logger = logger or logging.getLogger(__name__)
        
        self.specialist_descriptions = {
            "research": "Expert at web search, scraping, and information gathering. Use for: 'search', 'find', 'look up', 'research', 'web', 'latest'.",
            "code": "Expert at file operations and shell commands. Use for: 'create file', 'edit', 'run command', 'execute', 'delete', 'move'.",
            "writing": "Expert at notes and todos. Use for: 'create note', 'remember', 'save', 'document', 'add todo', 'task list'.",
            "data": "Expert at data processing and analysis. Use for: 'analyze CSV', 'process JSON', 'calculate', 'statistics', 'data summary'."
        }
        
        # Memory query keywords - when user explicitly asks about history
        self.memory_query_keywords = [
            "remember", "recall", "what did", "what was", "what were",
            "previous", "earlier", "before", "last time", "we were",
            "history", "remind me", "you said", "i said", "we discussed",
            "conversation", "talked about", "mentioned"
        ]
    
    def _should_use_memory_context(self, user_message: str, has_specialist_work: bool) -> bool:
        """Determine if memory context should be injected into the prompt."""
        # Always use context when specialist work was done
        if has_specialist_work:
            return True
        
        # Check if user is explicitly asking about memory/history
        message_lower = user_message.lower()
        return any(keyword in message_lower for keyword in self.memory_query_keywords)
    
    async def route_task(self, state: AgentState) -> dict[str, Any]:
        """
        Determine which specialist should handle the current task.
        
        Returns:
            {
                "specialist": "research" | "code" | "writing" | "data" | "synthesize",
                "subtask": str,  # Specific instructions for specialist
                "reasoning": str  # Why this specialist was chosen
            }
        """
        user_task = state["task"]
        specialist_outputs = state.get("metadata", {}).get("specialist_outputs", [])
        iteration = state.get("metadata", {}).get("iteration", 0)
        conversation_context = state.get("context", "") or ""
        
        # Build routing decision prompt
        specialist_info = "\n".join([
            f"- **{name}**: {desc}"
            for name, desc in self.specialist_descriptions.items()
        ])
        
        previous_work = ""
        specialist_call_counts: dict[str, int] = {}
        if specialist_outputs:
            previous_work = "\n\n**Previous Specialist Work:**\n"
            for output in specialist_outputs:
                specialist = output.get("specialist", "unknown")
                specialist_call_counts[specialist] = specialist_call_counts.get(specialist, 0) + 1
                summary = str(output.get("result", {}))[:800]
                previous_work += f"- {specialist} (call #{specialist_call_counts[specialist]}): {summary}\n"
            
            previous_work += f"\n**Specialist Call Counts:** {specialist_call_counts}"
        
        system_prompt = f"""You are a task routing supervisor for an AI agent system.

**Available Specialists:**
{specialist_info}

**Your Job:**
1. Analyze the user's task
2. Decide which specialist should handle it next OR synthesize the final response

**CRITICAL RULES:**
- If a specialist has ALREADY been called for this task, you MUST choose "synthesize" unless the task explicitly requires a DIFFERENT specialist.
- NEVER re-route to the same specialist twice. The first call should gather everything needed.
- When in doubt, choose "synthesize" — it's better to give a partial answer than to loop endlessly.
- Most tasks only need ONE specialist call, then synthesize.
- Only use multiple specialists if the task genuinely requires DIFFERENT capabilities (e.g., research THEN write a note).

**Decision Options:**
- Route to a specialist: return specialist name and specific subtask
- Synthesize: return "synthesize" to create the final response from gathered data

**Guidelines:**
- Check the Previous Specialist Work section carefully — if work has been done, prefer "synthesize"
- Simple questions (greetings, factual) → synthesize immediately, no specialist needed
- If research was done, synthesize the findings — do NOT search again"""

        # Include conversation context if available
        context_section = ""
        if conversation_context:
            # Truncate context to avoid token overflow
            truncated_context = conversation_context[:2000]
            context_section = f"\n\n**Conversation History & Memory:**\n{truncated_context}"

        user_prompt = f"""**User Task:** {user_task}

**Iteration:** {iteration}{context_section}{previous_work}

**Decision Required:**
Which specialist should work next, or should we synthesize the final response?

Respond in JSON format:
{{
    "specialist": "research|code|writing|data|synthesize",
    "subtask": "specific instructions for the specialist",
    "reasoning": "why this specialist is the best choice"
}}"""

        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await self.llm.agenerate(
                messages,
                temperature=0.3,  # Lower for more deterministic routing
                max_tokens=500
            )
            
            content = response.get("content", "") or response.get("text", "")
            
            # Parse JSON response
            decision = self._parse_decision(content)
            
            self.logger.info(
                f"Supervisor decision: {decision['specialist']} - "
                f"{decision['reasoning']}"
            )
            
            return decision
            
        except Exception as e:
            self.logger.error(f"Routing failed: {e}", exc_info=True)
            # Fallback: synthesize
            return {
                "specialist": "synthesize",
                "subtask": "Create final response from available context",
                "reasoning": f"Routing error, falling back to synthesis: {e}"
            }
    
    def _parse_decision(self, content: str) -> dict[str, Any]:
        """Parse LLM response into routing decision."""
        try:
            # Try to find JSON in response
            start = content.find("{")
            end = content.rfind("}") + 1
            
            if start >= 0 and end > start:
                json_str = content[start:end]
                decision = json.loads(json_str)
                
                # Validate required fields
                if "specialist" not in decision:
                    raise ValueError("Missing 'specialist' field")
                
                # Validate specialist name
                valid_specialists = list(self.specialist_descriptions.keys()) + ["synthesize"]
                if decision["specialist"] not in valid_specialists:
                    self.logger.warning(
                        f"Invalid specialist '{decision['specialist']}', defaulting to synthesize"
                    )
                    decision["specialist"] = "synthesize"
                
                # Ensure subtask and reasoning exist
                decision.setdefault("subtask", "Process the user's task")
                decision.setdefault("reasoning", "Default routing")
                
                return decision
            
            else:
                raise ValueError("No JSON found in response")
                
        except Exception as e:
            self.logger.error(f"Failed to parse decision: {e}")
            # Fallback
            return {
                "specialist": "synthesize",
                "subtask": "Create final response",
                "reasoning": f"Parse error: {e}"
            }
    
    async def synthesize_response(self, state: AgentState) -> str:
        """
        Create final response by synthesizing all specialist outputs.
        """
        user_task = state["task"]
        specialist_outputs = state.get("metadata", {}).get("specialist_outputs", [])
        conversation_context = state.get("context", "") or ""
        
        # Determine if we should inject memory context
        use_memory = self._should_use_memory_context(user_task, bool(specialist_outputs))
        
        # Build context section for memory awareness (only if needed)
        memory_section = ""
        if use_memory and conversation_context:
            memory_section = f"\n\n**Your Memory (conversation history & facts about the user):**\n{conversation_context[:3000]}"
        
        # Handle simple queries without specialist work
        if not specialist_outputs:
            if use_memory:
                # User explicitly asked about memory/history
                system_prompt = f"""You are a helpful AI assistant named MiniClaw. The user is asking about past conversations or what you remember.

Refer to the conversation history and facts below to answer their question.{memory_section}"""
                user_prompt = f"User asked: {user_task}\n\nAnswer based on the conversation history provided above."
            else:
                # Simple greeting/query - no memory context needed
                system_prompt = """You are a helpful AI assistant named MiniClaw. Respond naturally and conversationally to the user's message.

Keep responses brief and friendly for simple greetings and questions."""
                user_prompt = f"User said: {user_task}\n\nProvide a brief, friendly response."
            
            try:
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
                
                response = await self.llm.agenerate(messages, temperature=0.8, max_tokens=300)
                return response.get("content", "") or response.get("text", "Hello! How can I help you?")
            except Exception as e:
                self.logger.error(f"Simple synthesis failed: {e}")
                return "Hello! How can I help you today?"
        
        # Build synthesis prompt for specialist work
        work_summary = "\n\n".join([
            f"**{output['specialist'].title()} Specialist:**\n{json.dumps(output.get('result', {}), indent=2)}"
            for output in specialist_outputs
        ])
        
        system_prompt = f"""You are a response synthesizer for an AI agent system called MiniClaw.

**Your Job:**
- Review all specialist work
- Create a coherent, helpful response for the user
- Highlight key findings and actions taken
- Be concise but complete
- Use conversation history to provide contextual responses

**Guidelines:**
- Summarize what was accomplished
- Present information clearly
- If files were created, mention them
- If research was done, share key findings
- If todos were created, confirm them
- Reference past conversations when relevant{memory_section}"""

        user_prompt = f"""**User's Original Task:** {user_task}

**Specialist Work Completed:**
{work_summary}

**Task:**
Create a final response that addresses the user's task based on all the specialist work."""

        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await self.llm.agenerate(
                messages,
                temperature=0.7,  # Higher for more natural synthesis
                max_tokens=1000
            )
            
            final_response = response.get("content", "") or response.get("text", "")
            
            self.logger.info("Synthesized final response")
            
            return final_response
            
        except Exception as e:
            self.logger.error(f"Synthesis failed: {e}", exc_info=True)
            return f"Task completed with {len(specialist_outputs)} specialist(s). See logs for details."
