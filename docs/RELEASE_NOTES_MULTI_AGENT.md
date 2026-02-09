# 🚀 New Feature: Multi-Agent Orchestration

MiniClaw now supports **LangGraph-based multi-agent orchestration** with a hierarchical supervisor pattern!

## What's New?

### Supervisor Orchestrator
- **4 Specialist Agents**: Research, Code, Writing, and Data specialists
- **Intelligent Routing**: LLM-powered supervisor routes tasks to the right specialist
- **Agent Chaining**: Specialists can work together (e.g., research → write → save)
- **State Checkpointing**: Resume conversations with persistent state

### Configuration-Based Switching
```bash
# Use simple orchestrator (default, backward compatible)
python main.py --api

# Use multi-agent supervisor
ORCHESTRATOR_TYPE=supervisor python main.py --api
```

## Quick Start

1. **Install dependencies** (already done if you have LangGraph):
   ```bash
   uv pip install "langgraph>=0.2.45"
   ```

2. **Try it out**:
   ```bash
   # Run test suite
   python test_orchestration.py
   
   # Or use in production
   ORCHESTRATOR_TYPE=supervisor python main.py --telegram
   ```

3. **Read the docs**:
   - [Multi-Agent Orchestration Guide](docs/MULTI_AGENT_ORCHESTRATION.md)

## Example Flows

### Complex Task Handling
**User**: "Research the latest Python 3.13 features and create a summary note"

**Workflow**:
1. Supervisor → Research Specialist (searches web)
2. Research Specialist → gathers information
3. Supervisor → Writing Specialist (creates note)
4. Writing Specialist → saves formatted note
5. Supervisor → Synthesizes final response

### File + Analysis Task
**User**: "Analyze data/sales.csv and save insights to notes"

**Workflow**:
1. Supervisor → Data Specialist (analyzes CSV)
2. Data Specialist → processes data, generates stats
3. Supervisor → Writing Specialist (documents findings)
4. Writing Specialist → creates structured note
5. Supervisor → Returns summary

## Architecture Highlights

- **BaseSpecialist**: Abstract base class for all specialists
- **Domain Boundaries**: Each specialist has strict skill boundaries (prevents conflicts)
- **LangGraph StateGraph**: Manages workflow with conditional routing
- **Checkpointing**: SQLite-based state persistence (optional)
- **Factory Pattern**: Easy orchestrator switching via config

## Files Created

```
core/
├── agents/
│   ├── base_specialist.py           # Abstract base for specialists
│   ├── supervisor_agent.py          # Routing and synthesis logic
│   ├── orchestrator_factory.py      # Factory for creating orchestrators
│   └── specialists/
│       ├── __init__.py
│       ├── research_specialist.py   # Web research
│       ├── code_specialist.py       # File/shell operations
│       ├── writing_specialist.py    # Notes and todos
│       └── data_specialist.py       # CSV/JSON analysis
└── orchestrator/
    └── supervisor_orchestrator.py    # LangGraph workflow

config/
└── settings.py                       # Added OrchestrationConfig

docs/
└── MULTI_AGENT_ORCHESTRATION.md     # Comprehensive guide

test_orchestration.py                 # Test suite
```

## Configuration Options

In `.env` or use defaults in `settings.py`:

```env
ORCHESTRATOR_TYPE=supervisor          # simple | supervisor
ENABLE_CHECKPOINTING=true             # Enable state persistence
MAX_SUPERVISOR_ITERATIONS=10          # Routing iteration limit
SPECIALIST_TIMEOUT=120                # Specialist timeout (seconds)
```

## Performance

### Simple Orchestrator
- **Latency**: Low (1-2 LLM calls)
- **Best for**: Single-domain tasks, fast responses

### Supervisor Orchestrator
- **Latency**: Higher (1 routing call + N specialist calls)
- **Best for**: Multi-step complex tasks, domain expertise needed

## Migration Guide

### Existing Users
No changes needed! The default remains `simple` orchestrator. All existing functionality works as before.

### Trying Multi-Agent
```python
from config.settings import get_settings
from core.agents.orchestrator_factory import OrchestratorFactory

settings = get_settings()
settings.orchestration.orchestrator_type = "supervisor"

orchestrator = OrchestratorFactory.create(settings)
response = await orchestrator.run_conversation(
    session_key="test",
    user_message="Research AI safety and create a note",
    user_id="user_123"
)
```

## What's Next?

This lays the foundation for:
- More specialist agents (vision, audio, code review)
- Parallel specialist execution
- Human-in-the-loop approvals
- Advanced routing strategies
- Visual workflow debugging

## Feedback?

Try the new multi-agent mode and share your experience! The system is designed to be production-ready while maintaining backward compatibility.

---

**Read more**: [Multi-Agent Orchestration Guide](docs/MULTI_AGENT_ORCHESTRATION.md)
