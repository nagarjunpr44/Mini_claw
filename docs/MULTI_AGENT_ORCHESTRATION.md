# Multi-Agent Orchestration with LangGraph

MiniClaw now supports two orchestration modes:

## Orchestration Modes

### 1. Simple Orchestrator (Default)
- **Type**: Single-agent linear workflow
- **Best for**: Straightforward tasks, backward compatibility
- **Agent**: Uses the unified agent that handles all skills
- **Config**: `ORCHESTRATOR_TYPE=simple` (default)

### 2. Supervisor Orchestrator (Multi-Agent)
- **Type**: Hierarchical supervisor pattern with LangGraph
- **Best for**: Complex tasks requiring multiple domains of expertise
- **Agents**: Supervisor + 4 specialist agents (research, code, writing, data)
- **Config**: `ORCHESTRATOR_TYPE=supervisor`

---

## Configuration

Add to your `.env` file or use the defaults in `config/settings.py`:

```env
# Orchestration settings
ORCHESTRATOR_TYPE=simple              # "simple" or "supervisor"
ENABLE_CHECKPOINTING=true             # Enable LangGraph checkpointing
MAX_SUPERVISOR_ITERATIONS=10          # Max routing iterations
SPECIALIST_TIMEOUT=120                # Specialist execution timeout (seconds)
```

**Default behavior**: Uses `simple` orchestrator with sensible defaults.

---

## Architecture

### Supervisor Orchestration Workflow

```
User Message
    ↓
Load Memory Context
    ↓
┌─────────────────────────────────┐
│  Supervisor Agent               │
│  (Analyzes & Routes)            │
└─────────────────────────────────┘
    ↓
    ├─→ Research Specialist (web search, scraping)
    ├─→ Code Specialist (files, shell commands)
    ├─→ Writing Specialist (notes, todos)
    └─→ Data Specialist (CSV, JSON, analysis)
    ↓
Loop back to Supervisor
    ↓
Synthesize Final Response
    ↓
Update Memory
    ↓
Return Response
```

---

## Specialist Agents

### 1. Research Specialist
- **Skills**: web_search, web_scraper, browser_automate
- **Purpose**: Information gathering, web research
- **Example**: "Search for the latest AI research papers"

### 2. Code Specialist
- **Skills**: file_operations, shell_execute
- **Purpose**: File manipulation, shell commands
- **Example**: "Create a Python script in src/utils/"

### 3. Writing Specialist
- **Skills**: notes_manage, todos_manage
- **Purpose**: Note-taking, documentation, task management
- **Example**: "Create a note summarizing the research"

### 4. Data Specialist
- **Skills**: csv_process, json_query
- **Purpose**: Data analysis, processing structured data
- **Example**: "Analyze the sales data in data/sales.csv"

---

## How It Works

### 1. Supervisor Routing

The supervisor uses an LLM to make intelligent routing decisions:

```python
# Supervisor decides which specialist to use
decision = supervisor.route_task(state)
# Returns: {"specialist": "research", "subtask": "...", "reasoning": "..."}
```

### 2. Specialist Execution

Each specialist:
- Receives specific instructions from the supervisor
- Executes tasks using their allowed skills
- Records results in shared state
- Determines if more specialists are needed

### 3. Multi-Specialist Chaining

Specialists can chain together:

**Example flow**: 
1. User: "Research AI trends and create a summary note"
2. Supervisor → Research Specialist (gathers information)
3. Research Specialist completes → flags need for writer
4. Supervisor → Writing Specialist (creates note with research)
5. Writing Specialist completes
6. Supervisor → Synthesize final response

---

## LangGraph Features

### State Management
- Shared `AgentState` across all nodes
- Metadata tracking (iterations, specialist outputs)
- Context preservation between specialists

### Checkpointing
- Enabled by default with `MemorySaver`
- Conversation state persisted across runs
- Resumable workflows

### Conditional Routing
- Dynamic specialist selection based on task analysis
- Iteration limits prevent infinite loops
- Automatic synthesis when work is complete

---

## Usage

### CLI

```bash
# Use simple orchestrator (default)
python main.py --api

# Use supervisor orchestrator
ORCHESTRATOR_TYPE=supervisor python main.py --api
```

### API

```python
from config.settings import get_settings
from core.agents.orchestrator_factory import OrchestratorFactory

# Load settings
settings = get_settings()

# Override orchestrator type
settings.orchestration.orchestrator_type = "supervisor"

# Create orchestrator
orchestrator = OrchestratorFactory.create(settings)

# Run conversation
response = await orchestrator.run_conversation(
    session_key="user_123",
    user_message="Research quantum computing and create a note",
    user_id="user_123"
)
```

---

## Testing

Run the test suite to verify both orchestrators:

```bash
python test_orchestration.py
```

This will:
1. Test simple orchestrator (baseline)
2. Test supervisor orchestrator (multi-agent)
3. Show detailed execution logs
4. Report pass/fail status

---

## Extending the System

### Adding New Specialists

1. Create specialist class inheriting from `BaseSpecialist`:

```python
from core.agents.base_specialist import BaseSpecialist

class CustomSpecialist(BaseSpecialist):
    @property
    def system_prompt(self) -> str:
        return "You are a custom specialist..."
    
    @property
    def description(self) -> str:
        return "Expert at custom tasks. Use for: ..."
    
    async def _execute_task(self, state, subtask):
        # Implement custom logic
        pass
```

2. Register in `supervisor_orchestrator.py`:

```python
self.specialists["custom"] = CustomSpecialist(...)
```

3. Add routing node and edges in `_build_graph()`

### Modifying Routing Logic

Edit `SupervisorAgent.route_task()` to customize:
- Specialist selection criteria
- Routing prompts
- Decision-making logic

---

## Performance Considerations

### When to Use Each Mode

**Simple Orchestrator**:
- ✅ Single-domain tasks
- ✅ Fast response needed
- ✅ Straightforward queries
- ✅ Backward compatibility required

**Supervisor Orchestrator**:
- ✅ Multi-step complex tasks
- ✅ Tasks requiring multiple skills
- ✅ Need for specialist expertise
- ✅ Tasks that benefit from chaining (research → write → code)

### Resource Usage

- **Simple**: Lower latency, fewer LLM calls (1-2 per task)
- **Supervisor**: Higher latency, more LLM calls (1 per routing + specialist calls)

---

## Troubleshooting

### High Iteration Count

If hitting `MAX_SUPERVISOR_ITERATIONS`, check:
- Specialist prompts (ensure they signal completion)
- Routing logic (avoid loops)
- Task complexity (may need manual breakdown)

### Specialist Selection Issues

If wrong specialist chosen:
- Review specialist descriptions in `supervisor_agent.py`
- Adjust routing prompt in `SupervisorAgent.route_task()`
- Check supervisor LLM temperature (currently 0.3)

### Checkpointing Errors

If checkpoint issues occur:
- Disable checkpointing: `ENABLE_CHECKPOINTING=false`
- Clear checkpoint DB (default: in-memory with MemorySaver)
- Switch to SQLite checkpoint: implement in `supervisor_orchestrator.py`

---

## Future Enhancements

Planned features:
- [ ] More specialist agents (vision, audio, code review)
- [ ] Human-in-the-loop approvals
- [ ] Specialist confidence scoring
- [ ] Parallel specialist execution
- [ ] Advanced routing strategies (embeddings-based)
- [ ] Visual workflow debugging
- [ ] Prometheus metrics integration

---

## References

- **LangGraph Documentation**: https://langchain-ai.github.io/langgraph/
- **Hierarchical Supervisor Pattern**: https://langchain-ai.github.io/langgraph/tutorials/multi_agent/hierarchical/
- **BaseSpecialist**: [core/agents/base_specialist.py](../core/agents/base_specialist.py)
- **SupervisorAgent**: [core/agents/supervisor_agent.py](../core/agents/supervisor_agent.py)
