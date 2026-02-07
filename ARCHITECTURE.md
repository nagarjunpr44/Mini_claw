# MiniClaw Architecture

## Overview

MiniClaw is a production-grade AI assistant built with async Python, featuring a modular architecture that separates concerns and enables easy extension.

## Architecture Principles

1. **Async-First**: All I/O operations are asynchronous for maximum concurrency
2. **Type-Safe**: Comprehensive type hints and Pydantic validation throughout
3. **Modular**: Clean separation between layers with well-defined interfaces
4. **Observable**: Structured logging and execution timing at every layer
5. **Resilient**: Retry logic, timeout handling, and graceful error recovery
6. **Extensible**: Plugin-based architecture for skills, channels, and LLM providers

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontends                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ Telegram │  │ Discord  │  │ HTTP API │  │   CLI    │       │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘       │
│       └─────────────┴─────────────┴─────────────┘               │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                    Channel Plugins                               │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │             MessageRouter (routes to orchestrator)          │ │
│  └────────────────────────────────────────────────────────────┘ │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                   SimpleOrchestrator                             │
│  Coordinates: Agent → Session → Memory → Git                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                     UnifiedAgent                                 │
│  5-Step Execution Flow:                                          │
│  1. Memory     → Load context (session + RAG)                   │
│  2. Planning   → Decide which skills to use                     │
│  3. Execution  → Execute skills via SkillManager                │
│  4. Response   → Generate final answer                          │
│  5. Memory     → Extract and store new facts                    │
└───────┬───────────────────────┬──────────────┬──────────────────┘
        │                       │              │
┌───────▼──────┐   ┌───────────▼─────┐  ┌────▼──────────┐
│ LLM Provider │   │  SkillManager    │  │ ContextBuilder │
│              │   │                  │  │                │
│ - OpenAI     │   │ - Auto-discover  │  │ - Session load │
│ - Anthropic  │   │ - Execute skills │  │ - RAG query    │
│              │   │ - Timeout/retry  │  │ - Context merge│
└──────────────┘   └───────────┬──────┘  └────┬───────────┘
                               │              │
                   ┌───────────▼──────────────▼───────────┐
                   │         Skills Registry               │
                   │  ┌─────────────────────────────────┐ │
                   │  │ Web, System, Productivity, Data │ │
                   │  └─────────────────────────────────┘ │
                   └──────────────────────────────────────┘
```

## Component Details

### 1. Configuration Layer (`config/`)

**Purpose**: Centralized configuration management

**Components**:
- `settings.py`: Pydantic-based settings with environment variable loading
  - Nested configs: Git, LLM, Memory, Agent, API
  - Auto-directory creation
  - Type-safe with validation
- `logging_config.py`: Structured logging setup
  - JSON formatter for machine parsing
  - Console formatter for development
  - Rotating file handlers
  - Multiple log levels

**Key Patterns**:
- Singleton `get_settings()` function
- Environment variable precedence
- Fail-fast on missing required configs

### 2. Memory Layer (`core/memory/`)

**Purpose**: Hybrid memory system combining markdown storage and vector search

**Components**:

#### SessionStore
- **Responsibility**: Manage markdown-based session storage
- **Storage Structure**:
  ```
  data/sessions/<session_key>/
    ├── YYYY-MM-DD.md       # Daily conversation logs
    ├── memory.md           # Curated facts
    └── metadata.json       # Structured session data
  ```
- **Key Methods**:
  - `create_session()`: Initialize new session
  - `append_message()`: Add message to daily log
  - `update_memory()`: Curate facts in memory.md
  - `load_context()`: Load recent messages + facts

#### EmbeddingsManager
- **Responsibility**: Generate text embeddings with caching
- **Features**:
  - OpenAI embeddings API
  - LRU cache (1000 entries default)
  - Async API
  - Token counting

#### VectorStore
- **Responsibility**: Semantic search over conversations
- **Implementation**: ChromaDB with persistence
- **Features**:
  - Cosine similarity search
  - Metadata filtering
  - Batch operations
  - Collection management

#### ContextBuilder
- **Responsibility**: Build comprehensive context for agent
- **Algorithm**:
  1. Load curated facts from `memory.md`
  2. Load recent messages (configurable window)
  3. Perform vector search for relevant past conversations
  4. Merge and deduplicate
  5. Truncate to token limit

### 3. LLM Layer (`core/llm/`)

**Purpose**: Multi-provider abstraction for LLM interactions

**Design Pattern**: Strategy pattern with factory

**Components**:

#### LLMProvider (Abstract Base)
```python
class LLMProvider(ABC):
    @abstractmethod
    async def agenerate(
        self, 
        messages: list[dict],
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> dict:
        pass
```

#### Concrete Providers
- **OpenAIProvider**: Uses `langchain-openai`
  - Tool calling via native function calling API
  - Streaming support
  - Token usage tracking
- **AnthropicProvider**: Uses `langchain-anthropic`
  - Tool calling via Claude's native format
  - Message batching
  - Thinking blocks support

#### ToolFormatter
- **Responsibility**: Convert skill schemas to provider-specific tool formats
- **Functions**:
  - `format_tools_for_provider()`: Skill → OpenAI/Anthropic tool schema
  - `format_tool_call_for_execution()`: Parse LLM tool call → skill invocation

### 4. Skills System (`core/skills/` + `skills/`)

**Purpose**: Extensible capability system with auto-discovery

**Architecture**:

#### BaseSkill (Abstract Base)
```python
class BaseSkill(ABC):
    def __init__(
        self, 
        name: str, 
        description: str,
        category: str,
        input_schema: Type[BaseModel],
    ):
        # ...
    
    @abstractmethod
    async def _execute(
        self, 
        context: SkillContext, 
        **kwargs
    ) -> dict:
        pass
    
    async def execute(
        self, 
        context: SkillContext,
        params: dict,
    ) -> dict:
        # Validate input, execute, handle errors
```

**Key Features**:
- Pydantic validation for all inputs
- Automatic schema generation
- Execution timeout
- Structured error handling

#### SkillRegistry (Singleton)
- **Responsibility**: Global registry of available skills
- **Features**:
  - Register/unregister skills
  - List by category
  - Get by name
  - Thread-safe singleton

#### SkillManager
- **Responsibility**: Discover and execute skills
- **Features**:
  - Auto-discovery from `skills/` directory
  - Timeout handling per skill
  - Execution logging
  - Result standardization

### 5. Agent Layer (`core/agents/`)

**Purpose**: Agent logic and state management

**Components**:

#### AgentState (TypedDict)
```python
class AgentState(TypedDict, total=False):
    messages: list[dict]
    session_key: str
    user_id: str
    context: str | None
    current_intent: str | None
    plan: list[str]
    skill_results: dict[str, Any]
    final_response: str | None
    next_agent: str | None
    metadata: dict[str, Any]
    iteration_count: int
```

**Purpose**: LangGraph-compatible state structure for future multi-agent upgrade

#### UnifiedAgent
**5-Step Execution Flow**:

1. **Memory Step**:
   - Call `context_builder.build_context()`
   - Load session facts + recent messages + RAG
   - Store in `state["context"]`

2. **Planning Step**:
   - LLM call with available skills list
   - Generate structured plan (JSON)
   - Parse into `state["plan"]` and `state["metadata"]["skills_to_use"]`

3. **Execution Step**:
   - For each skill in plan:
     - Build tool definitions
     - LLM tool calling
     - Execute via `skill_manager`
   - Store results in `state["skill_results"]`

4. **Response Step**:
   - LLM call with context + plan + skill results
   - Generate natural language response
   - Store in `state["final_response"]`

5. **Memory Update Step**:
   - LLM extracts key facts from conversation
   - Update `memory.md` via `session_store`
   - Return updated state

### 6. Orchestrator (`core/orchestrator/`)

**Purpose**: Workflow coordination and session management

#### SimpleOrchestrator
**Responsibilities**:
1. Initialize all components (LLM, skills, memory)
2. Coordinate `run_conversation()` flow:
   - Create/load session
   - Append user message
   - Build and execute agent state
   - Save assistant response
   - Trigger git auto-commit
3. Handle errors gracefully

**Key Method**:
```python
async def run_conversation(
    session_key: str,
    user_message: str,
    user_id: str,
    channel: str = "unknown",
) -> str:
    # Full orchestration logic
```

### 7. Channel Plugins (`platforms/`)

**Purpose**: Multi-channel frontend abstraction

**Design Pattern**: Plugin architecture with registry

**Components**:

#### ChannelPlugin (Abstract Base)
```python
class ChannelPlugin(ABC):
    @abstractmethod
    async def start(self) -> None: pass
    
    @abstractmethod
    async def stop(self) -> None: pass
    
    @abstractmethod
    async def send_message(
        self, 
        context: MessageContext, 
        response: str
    ) -> None: pass
    
    @abstractmethod
    def get_capabilities(self) -> ChannelCapabilities: pass
```

#### Concrete Plugins

**TelegramChannelPlugin**:
- Uses `python-telegram-bot`
- Handles `/start`, `/help`, `/reset` commands
- Message routing to orchestrator
- Typing indicators
- Long message splitting

**DiscordChannelPlugin**:
- Uses `discord.py`
- Mentions and DM support
- Guild filtering
- Typing indicators
- Thread support

#### MessageRouter
- **Responsibility**: Route messages from channels to orchestrator
- **Decouples**: Channel plugins from agent logic
- **Key Method**:
  ```python
  async def route_message(
      context: MessageContext
  ) -> str:
      return await orchestrator.run_conversation(...)
  ```

### 8. HTTP API (`api/`)

**Purpose**: REST API for web-based interactions

**Framework**: FastAPI with OpenAPI documentation

**Endpoints**:
- `POST /chat`: Send message to agent
- `GET /sessions`: List all sessions
- `GET /sessions/{id}`: Get session details
- `GET /skills`: List available skills
- `GET /commits/{session}`: Git history for session
- `GET /health`: Health check

**Features**:
- CORS middleware
- Custom logging middleware
- Pydantic request/response models
- Automatic OpenAPI docs at `/docs`

### 9. Utilities (`utils/`)

**Purpose**: Cross-cutting concerns

**Components**:

#### exceptions.py
- `MiniClawError`: Base exception
- `SessionNotFoundError`
- `SkillExecutionError`
- `LLMProviderError`
- `MemoryError`

#### retry.py
- `@async_retry`: Async retry decorator
- `@sync_retry`: Sync retry decorator
- Exponential backoff with jitter
- Configurable max attempts

#### git_helper.py
- `auto_commit()`: Automatic git commit
- `get_session_commits()`: Query session history
- `checkout_session_version()`: Time-travel to past state

## Data Flow

### Typical Conversation Flow

```
1. User sends message via Telegram
   ↓
2. TelegramChannelPlugin receives update
   ↓
3. Build MessageContext with user_id, session_key, message
   ↓
4. MessageRouter.route_message(context)
   ↓
5. SimpleOrchestrator.run_conversation()
   ├─ Create/load session
   ├─ Append user message to YYYY-MM-DD.md
   ├─ Build AgentState
   │  ├─ messages: [{"role": "user", "content": "..."}]
   │  ├─ session_key, user_id, channel
   │  └─ Empty context, plan, results
   ├─ UnifiedAgent.arun(state)
   │  ├─ Step 1: Load context (session + RAG)
   │  ├─ Step 2: LLM planning (which skills?)
   │  ├─ Step 3: Execute skills (via SkillManager)
   │  ├─ Step 4: Generate response (LLM synthesis)
   │  └─ Step 5: Update memory (extract facts)
   ├─ Append assistant message to markdown
   └─ Git auto-commit if enabled
   ↓
6. MessageRouter returns response
   ↓
7. TelegramChannelPlugin.send_message()
   ↓
8. User receives response
```

## Skill Execution Detail

```
1. Agent determines skills needed (e.g., ["web_search"])
   ↓
2. SkillManager.execute_skill("web_search", params, context)
   ↓
3. SkillRegistry.get("web_search") → WebSearchSkill instance
   ↓
4. Skill.execute(context, params)
   ├─ Validate params (Pydantic)
   ├─ Log execution start
   ├─ Call _execute() with timeout
   │  ├─ Make external API call (e.g., Serper)
   │  └─ Process results
   ├─ Log execution end
   └─ Return standardized result
   ↓
5. Result added to state["skill_results"]
```

## Memory Operations

### Context Building

```
1. context_builder.build_context(session_key, query)
   ↓
2. Load curated facts
   ├─ Read data/sessions/<key>/memory.md
   └─ Parse markdown list items
   ↓
3. Load recent messages
   ├─ Read data/sessions/<key>/YYYY-MM-DD.md
   └─ Parse last N messages
   ↓
4. RAG query
   ├─ Generate embedding for user query
   ├─ vector_store.search(embedding, top_k=5)
   └─ Get similar past conversations
   ↓
5. Merge and deduplicate
   ↓
6. Truncate to MAX_CONTEXT_TOKENS
   ↓
7. Return formatted context string
```

### Memory Update

```
1. Agent completes conversation
   ↓
2. LLM extracts facts
   ├─ Prompt: "Extract key facts from this conversation"
   ├─ Input: user message + assistant response
   └─ Output: JSON list of facts
   ↓
3. session_store.update_memory(session_key, facts)
   ├─ Read existing memory.md
   ├─ Append new facts
   └─ Write back to memory.md
   ↓
4. Git auto-commit (if enabled)
```

## Error Handling Strategy

### Layers of Resilience

1. **Retry Layer** (`@async_retry`):
   - Transient failures (network, rate limits)
   - Exponential backoff with jitter
   - Max 3 attempts by default

2. **Timeout Layer** (asyncio.wait_for):
   - Prevent hanging operations
   - Configurable per skill
   - Default 60 seconds

3. **Validation Layer** (Pydantic):
   - Input validation at skill entry
   - Output validation for LLM responses
   - Clear error messages

4. **Exception Layer** (custom exceptions):
   - Specific exception types
   - Context-rich error messages
   - Logged with stack traces

5. **Fallback Layer** (graceful degradation):
   - Mock results when API keys missing
   - Empty results on RAG failure
   - Direct response when skills fail

## Upgrade Path: Single-Agent → Multi-Agent

Current implementation uses `SimpleOrchestrator` + `UnifiedAgent`. Designed for easy LangGraph upgrade:

### Current (Single-Agent)
```python
state = initial_state
state = await unified_agent.arun(state)
response = state["final_response"]
```

### Future (Multi-Agent with LangGraph)
```python
from langgraph.graph import StateGraph

graph = StateGraph(AgentState)
graph.add_node("memory", memory_agent)
graph.add_node("planner", planner_agent)
graph.add_node("executor", executor_agent)
graph.add_node("responder", responder_agent)
graph.add_edge("memory", "planner")
graph.add_edge("planner", "executor")
graph.add_edge("executor", "responder")
graph.set_entry_point("memory")

workflow = graph.compile()
state = await workflow.ainvoke(initial_state)
```

**Key Point**: AgentState is already LangGraph-compatible TypedDict.

## Performance Considerations

### Async Optimization
- All I/O is async (file, network, DB)
- Concurrent operations where possible
- Connection pooling for HTTP clients

### Caching Strategy
- Embeddings cached (LRU, 1000 entries)
- ChromaDB persisted to disk
- Session metadata cached in memory

### Rate Limiting
- Retry logic respects rate limits
- Exponential backoff prevents thundering herd
- Per-skill timeout prevents resource exhaustion

## Security Considerations

### Sandboxing
- **File operations**: Restricted to workspace directory
- **Shell commands**: Allowlist only (`ls`, `pwd`, `echo`, etc.)
- **API keys**: Environment variables only

### Input Validation
- Pydantic validation on all inputs
- Path traversal prevention in file skills
- Command injection prevention in shell skill

### Data Privacy
- Sessions stored locally (no cloud by default)
- Git history for audit trail
- User-specific session keys

## Testing Strategy

### Unit Testing
- Test individual skills with mock contexts
- Test LLM providers with mock responses
- Test memory operations with temp directories

### Integration Testing
- Test agent flow end-to-end
- Test channel plugins with mock orchestrator
- Test API endpoints with TestClient

### Manual Testing
- `scripts/test_skill.py` for skill testing
- `scripts/chat_cli.py` for agent testing
- OpenAPI docs for API testing

## Deployment Considerations

### Local Development
```bash
python main.py --telegram  # Single channel
python scripts/chat_cli.py  # CLI testing
```

### Production (Single Node)
```bash
python main.py --all  # All channels
# Use systemd/supervisor for process management
```

### Future: Containerized
```dockerfile
FROM python:3.11-slim
RUN pip install uv
COPY . /app
WORKDIR /app
RUN uv pip install -e .
CMD ["python", "main.py", "--all"]
```

### Future: Kubernetes
- StatefulSet for persistent storage
- ConfigMap for configuration
- Secret for API keys
- Service for API exposure

## Monitoring and Observability

### Current
- Structured JSON logging
- Execution timing at every layer
- Error stack traces

### Future
- Prometheus metrics
- OpenTelemetry tracing
- Grafana dashboards
- Health check endpoints

## Extension Points

### Adding New Skills
1. Create file in `skills/<category>/`
2. Inherit `BaseSkill`
3. Implement `_execute()`
4. Auto-discovered on startup

### Adding New LLM Providers
1. Inherit `LLMProvider`
2. Implement `agenerate()`
3. Register in `LLMFactory`

### Adding New Channels
1. Inherit `ChannelPlugin`
2. Implement `start()`, `stop()`, `send_message()`
3. Register in `ChannelRegistry`

### Adding MCP Tool Servers
1. Define MCP server connection
2. Wrap as skill in `skills/mcp/`
3. Auto-discovered with other skills

---

**Design Philosophy**: Start simple (single-agent, file-based storage), but architect for scale (LangGraph-ready, pluggable storage, multi-channel).
