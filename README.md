# MiniClaw - Production-Grade AI Assistant

A production-ready, multi-channel AI assistant built with async Python, featuring hybrid memory, multi-LLM support, and extensible skills system.

## Features

✨ **Multi-Channel Support**
- Telegram bot with command handlers
- Discord bot with mentions/DMs
- HTTP REST API with OpenAPI docs
- CLI chat interface

🧠 **Hybrid Memory System**
- Markdown-based session storage (human-readable)
- ChromaDB vector store for RAG
- Automatic fact extraction and memory updates
- Git-versioned conversation history

🤖 **Multi-LLM Support**
- OpenAI (GPT-4o)
- Anthropic (Claude Sonnet 4)
- Unified provider interface for easy extension

🛠️ **Extensible Skills System**
- **Web**: Search (Serper), scraping (BeautifulSoup), browser automation (Playwright)
- **System**: File operations (sandboxed), shell commands (allowlisted)
- **Productivity**: Notes management, to-do lists
- **Data**: CSV processing (pandas), JSON querying

🏗️ **Production-Ready Architecture**
- Async/await throughout
- Type hints with Pydantic validation
- Structured logging (JSON + console)
- Retry logic with exponential backoff
- Git auto-commit for version control
- Comprehensive error handling

## Quick Start

### 1. Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager
- Git

### 2. Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd miniclaw

# Create and activate virtual environment with uv
uv venv
source .venv/bin/activate  # On macOS/Linux
# .venv\\Scripts\\activate  # On Windows

# Install dependencies
uv pip install -e .
```

### 3. Configuration

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your API keys
# Required:
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-...

# Optional (for web search):
SERPER_API_KEY=...

# Optional (for Telegram):
TELEGRAM_BOT_TOKEN=...

# Optional (for Discord):
DISCORD_BOT_TOKEN=...
```

### 4. Run MiniClaw

**CLI Chat** (easiest way to test):
```bash
python scripts/chat_cli.py
```

**Telegram Bot**:
```bash
python main.py --telegram
```

**Discord Bot**:
```bash
python main.py --discord
```

**HTTP API**:
```bash
python main.py --api
# API docs: http://localhost:8000/docs
```

**All Channels**:
```bash
python main.py --all
```

## Usage Examples

### CLI Chat

```bash
$ python scripts/chat_cli.py

You: What's the weather like in San Francisco?
Agent: Let me search for that information...
[Response with weather data]

You: Create a note about today's meeting
Agent: I'll create that note for you...
[Note created]

You: exit
Goodbye!
```

### HTTP API

```bash
# Chat endpoint
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "user_id": "user123"}'

# List sessions
curl http://localhost:8000/sessions

# Get session details
curl http://localhost:8000/sessions/http_user123

# List available skills
curl http://localhost:8000/skills
```

### Testing Skills

```bash
# Test web search
python scripts/test_skill.py web_search '{"query": "Python async programming"}'

# Test file operations
python scripts/test_skill.py file_operations '{"action": "list", "path": "."}'

# Test CSV processing
python scripts/test_skill.py csv_process '{"action": "summary", "filepath": "data.csv"}'
```

## Project Structure

```
miniclaw/
├── main.py                 # Main entry point
├── config/                 # Configuration
│   ├── settings.py         # Pydantic settings
│   └── logging_config.py   # Logging setup
├── core/                   # Core components
│   ├── agents/             # Agent implementations
│   ├── llm/                # LLM provider abstraction
│   ├── memory/             # Memory system
│   ├── orchestrator/       # Workflow coordination
│   └── skills/             # Skills framework
├── skills/                 # Skill implementations
│   ├── web/                # Web skills
│   ├── system/             # System skills
│   ├── productivity/       # Productivity skills
│   └── data/               # Data processing skills
├── platforms/              # Channel plugins
│   ├── telegram_plugin.py  # Telegram integration
│   ├── discord_plugin.py   # Discord integration
│   └── router.py           # Message routing
├── api/                    # FastAPI backend
│   └── app.py              # REST API
├── scripts/                # Utility scripts
│   ├── chat_cli.py         # CLI interface
│   ├── test_skill.py       # Skill testing
│   ├── seed_knowledge.py   # Knowledge seeding
│   ├── export_session.py   # Session export
│   └── git_history.py      # Git history viewer
├── utils/                  # Utilities
│   ├── exceptions.py       # Custom exceptions
│   ├── retry.py            # Retry decorators
│   └── git_helper.py       # Git automation
└── data/                   # Data directory
    ├── sessions/           # Session storage (markdown)
    └── chromadb/           # Vector store
```

## Memory System

MiniClaw uses a hybrid memory approach:

1. **Session Storage** (Markdown):
   - `YYYY-MM-DD.md` - Daily conversation logs
   - `memory.md` - Curated facts about the user
   - `metadata.json` - Structured session metadata

2. **Vector Store** (ChromaDB):
   - Semantic search over conversation history
   - RAG (Retrieval-Augmented Generation)
   - Automatic embedding generation

3. **Git Versioning**:
   - Automatic commits after sessions
   - Version control for all conversations
   - Session history tracking

## Available Skills

| Category | Skill | Description |
|----------|-------|-------------|
| Web | web_search | Search the web using Serper API |
| Web | web_scraper | Scrape web pages with BeautifulSoup |
| Web | browser_automation | Automate browser with Playwright |
| System | file_operations | Read/write/list files (sandboxed) |
| System | shell_execute | Execute safe shell commands |
| Productivity | notes_manage | Create/read/update/delete notes |
| Productivity | todos_manage | Manage to-do lists |
| Data | csv_process | Process CSV files with pandas |
| Data | json_process | Parse and query JSON data |

## Utility Scripts

**Seed Knowledge Base**:
```bash
python scripts/seed_knowledge.py /path/to/docs --collection miniclaw_knowledge
```

**Export Session**:
```bash
python scripts/export_session.py session_key output.md --format markdown
```

**View Git History**:
```bash
python scripts/git_history.py session_key
```

## Development

### Adding New Skills

1. Create a new skill file in `skills/<category>/`
2. Inherit from `BaseSkill`
3. Implement `_execute()` method
4. Add input validation with Pydantic
5. Skills are auto-discovered on startup

Example:
```python
from core.skills.base_skill import BaseSkill, SkillContext
from pydantic import BaseModel, Field

class MySkillInput(BaseModel):
    param: str = Field(..., description="Parameter description")

class MySkill(BaseSkill):
    def __init__(self):
        super().__init__(
            name="my_skill",
            description="What this skill does",
            category="my_category",
            input_schema=MySkillInput,
        )

    async def _execute(self, context: SkillContext, **kwargs) -> dict:
        # Implementation here
        return {"success": True, "result": "..."}
```

### Adding New LLM Providers

1. Create a new provider in `core/llm/provider.py`
2. Inherit from `LLMProvider`
3. Implement `agenerate()` method
4. Register in `LLMFactory`

### Testing

```bash
# Test a single skill
python scripts/test_skill.py <skill_name> '<json_params>'

# Test via CLI
python scripts/chat_cli.py

# Test via API
python main.py --api
# Then use the OpenAPI docs at http://localhost:8000/docs
```

## Configuration

Key configuration options in `.env`:

```bash
# LLM Configuration
DEFAULT_PROVIDER=openai  # or anthropic
OPENAI_MODEL=gpt-4o
ANTHROPIC_MODEL=claude-sonnet-4-20250514

# Memory Configuration
MAX_CONTEXT_TOKENS=4000
RAG_TOP_K=5
RAG_SIMILARITY_THRESHOLD=0.7

# Agent Configuration
MAX_ITERATIONS=10
SKILL_EXECUTION_TIMEOUT=60

# Git Configuration
GIT_ENABLED=true
GIT_AUTO_COMMIT=true
GIT_COMMIT_FREQUENCY=per_message

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
```

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed technical documentation.

## Roadmap

- [ ] Multi-agent orchestration with LangGraph
- [ ] MCP (Model Context Protocol) tool servers
- [ ] Postgres persistent storage
- [ ] Mem0 integration for advanced memory
- [ ] Web UI frontend
- [ ] Docker deployment
- [ ] Kubernetes manifests
- [ ] Monitoring and observability

## License

MIT License

## Contributing

Contributions welcome! Please open an issue or PR.

---

Built with ❤️ using Python, LangChain, FastAPI, and modern async patterns.
