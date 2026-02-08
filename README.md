# 🦞 MiniClaw - Production-Grade AI Assistant

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Async](https://img.shields.io/badge/async-asyncio-green.svg)](https://docs.python.org/3/library/asyncio.html)
[![Type Hints](https://img.shields.io/badge/type%20hints-pydantic-purple.svg)](https://pydantic-docs.helpmanual.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **A production-ready, multi-channel AI assistant with hybrid memory, extensible skills, and enterprise-grade architecture.**

MiniClaw is a powerful AI assistant that runs everywhere - Telegram, Discord, HTTP API, or CLI. Built with async Python and designed for real-world deployment, it combines intelligent memory management, multi-LLM support, and a modular skills system.

---

## ✨ Why MiniClaw?

🚀 **Ready for Production**
- Fully async architecture with `async/await` throughout
- Type-safe with Pydantic validation and comprehensive error handling
- Built-in retry logic with exponential backoff
- Structured logging (JSON + console) for observability

🧠 **Intelligent Memory**
- Hybrid system: Markdown storage + ChromaDB vector search
- Automatic fact extraction and long-term memory
- RAG (Retrieval-Augmented Generation) for context-aware responses
- Git-versioned conversation history

🔌 **Multi-Channel Support**
- **Telegram**: Full-featured bot with command handlers & markdown
- **Discord**: Server mentions + DM support with typing indicators
- **HTTP API**: RESTful endpoints with auto-generated OpenAPI docs
- **CLI**: Interactive terminal interface for local testing

⚡ **Extensible Skills System**
9 production-ready skills across 4 categories - easily add your own!

---

## 🎯 Features

### 🤖 Multi-LLM Support
- **OpenAI** (GPT-4o, GPT-3.5)
- **Anthropic** (Claude Sonnet 4)
- Unified interface - switch providers with one line

### 🛠️ Built-in Skills

| Category | Skills | What They Do |
|----------|--------|--------------|
| 🌐 **Web** | Search, Scraper, Browser | Query Tavily/Serper, scrape with BeautifulSoup, automate with Playwright |
| 💻 **System** | Files, Shell | Sandboxed file ops, allowlisted shell commands |
| 📝 **Productivity** | Notes, Todos | Markdown notes, task management |
| 📊 **Data** | CSV, JSON | Process with pandas, query with JQ-like syntax |

### 📚 Hybrid Memory Architecture
```
Conversations → Markdown files (human-readable)
                    ↓
            Fact Extraction (LLM)
                    ↓
            Vector Embeddings
                    ↓
            ChromaDB (RAG search)
                    ↓
            Git Auto-commit
```

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.11+**
- **[uv](https://github.com/astral-sh/uv)** (fast Python package manager)
- **Git**

### Installation (30 seconds)

```bash
# Clone and enter directory
git clone https://github.com/yourusername/miniclaw.git
cd miniclaw

# Create virtual environment with uv
uv venv && source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate on Windows

# Install dependencies
uv pip install -e .
```

### Configuration

```bash
# Create environment file
cp .env.example .env

# Add your API keys (required)
nano .env
```

**Minimum required keys:**
```bash
OPENAI_API_KEY=sk-...           # For LLM + embeddings
TAVILY_API_KEY=tvly-...         # For web search (optional)
```

**For messaging platforms:**
```bash
TELEGRAM_BOT_TOKEN=123456:ABC-...  # Get from @BotFather
DISCORD_BOT_TOKEN=MTQ3...          # From Discord Developer Portal
```

### Run Your First Chat

```bash
# Test locally with CLI
python scripts/chat_cli.py
```

```
🦞 MiniClaw CLI
Type 'exit' to quit

You: What is the latest news about AI?
Agent: Let me search for that...
[Searches web with Tavily API]
[Returns formatted results with sources]

You: Create a note about this
Agent: ✓ Note created: ai_news.md
```

---

## 💬 Usage

### Telegram Bot
```bash
python main.py --telegram
```
Features: Commands (`/start`, `/help`, `/reset`), markdown formatting, typing indicators

### Discord Bot  
```bash
python main.py --discord
```
Features: Mention `@MiniClaw` in servers, DM support, role-based access

### HTTP API
```bash
python main.py --api
# Access at http://localhost:8000/docs
```

**Example API calls:**
```bash
# Chat
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "user_id": "user123"}'

# List sessions
curl http://localhost:8000/sessions

# View skills
curl http://localhost:8000/skills
```

### All Channels Simultaneously
```bash
python main.py --all
```

---

## 🏗️ Architecture

MiniClaw follows a layered architecture with clear separation of concerns:

**Layers**: User Channels → Message Router → Orchestrator → Unified Agent → Skills/LLM/Memory

For detailed architecture documentation, diagrams, and design decisions, see **[ARCHITECTURE.md](ARCHITECTURE.md)**.

---

## 🧪 Development

### Adding a Custom Skill

Skills are auto-discovered from the `skills/` directory. Create your own:

```python
# skills/custom/my_skill.py

from core.skills.base_skill import BaseSkill, SkillContext
from pydantic import BaseModel, Field

class MySkillInput(BaseModel):
    """Input validation with Pydantic."""
    query: str = Field(..., description="What to search for")
    max_results: int = Field(default=10, ge=1, le=100)

class MySkill(BaseSkill):
    """Custom skill with type-safe inputs."""
    
    def __init__(self):
        super().__init__(
            name="my_custom_skill",
            description="Does something amazing",
            category="custom",
            input_schema=MySkillInput,
        )

    async def _execute(self, context: SkillContext, **kwargs) -> dict:
        """
        Async execution - automatically retried on failure.
        
        Args:
            context: Contains logger, session_key, etc.
            **kwargs: Validated by MySkillInput schema
            
        Returns:
            Dict with 'success' key and result data
        """
        query = kwargs['query']
        max_results = kwargs['max_results']
        
        # Your logic here
        results = await self._do_something(query, max_results)
        
        return {
            "success": True,
            "results": results,
            "metadata": {"query": query}
        }
```

**That's it!** MiniClaw will automatically:
- Discover your skill on startup
- Validate inputs with Pydantic
- Provide retry logic and error handling
- Make it available to the agent

### Adding a New LLM Provider

Extend the `LLMProvider` base class:

```python
# core/llm/provider.py

class MyCustomProvider(LLMProvider):
    """Custom LLM integration."""
    
    async def agenerate(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """Async generation from your LLM."""
        # Call your LLM API
        response = await my_llm_api.chat(messages)
        return response.text

# Register in LLMFactory
LLMFactory.register("mycustom", MyCustomProvider)
```

Then in `.env`:
```bash
DEFAULT_PROVIDER=mycustom
MYCUSTOM_API_KEY=...
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file (see `.env.example` for template):

```bash
# ============================================
# LLM Configuration
# ============================================
DEFAULT_PROVIDER=openai                    # openai | anthropic
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o                        # gpt-4o | gpt-3.5-turbo
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-sonnet-4-20250514   # Latest Claude

# ============================================
# Memory & Context
# ============================================
MAX_CONTEXT_TOKENS=4000                    # Context window per request
RAG_TOP_K=5                                # Top K similar memories to retrieve
RAG_SIMILARITY_THRESHOLD=0.7               # Semantic similarity cutoff (0-1)

# ============================================
# Agent Behavior
# ============================================
MAX_ITERATIONS=10                          # Max reasoning loops
SKILL_EXECUTION_TIMEOUT=60                 # Seconds per skill execution

# ============================================
# Web Search
# ============================================
TAVILY_API_KEY=tvly-...                   # Primary search (recommended)
SERPER_API_KEY=...                         # Fallback search

# ============================================
# Messaging Platforms
# ============================================
TELEGRAM_BOT_TOKEN=123456:ABC-...          # From @BotFather
DISCORD_BOT_TOKEN=MTQ3...                  # Discord Developer Portal

# ============================================
# Git Versioning
# ============================================
GIT_ENABLED=true                           # Auto-commit conversations
GIT_AUTO_COMMIT=true
GIT_COMMIT_FREQUENCY=per_message           # per_message | per_session

# ============================================
# API Server
# ============================================
API_HOST=0.0.0.0                           # Bind address
API_PORT=8000                              # HTTP port
```

### Advanced Configuration

Edit `config/settings.py` for fine-grained control:

```python
class MemorySettings(BaseSettings):
    use_rag: bool = True
    max_memory_tokens: int = 2000
    fact_extraction_enabled: bool = True
    # ... and more
```

---

## 🔒 Security & Best Practices

### 🛡️ Sandboxing
- **File operations**: Restricted to `data/` directory by default
- **Shell commands**: Allowlist-only execution (see `config/settings.py`)
- **Skill timeouts**: Prevent runaway executions

### 🔐 Secrets Management
- All API keys in `.env` (gitignored)
- Never log sensitive data
- Use environment-specific configs (dev/staging/prod)

### 📊 Observability
```python
# Structured logging out of the box
{
  "timestamp": "2026-02-08T10:30:45Z",
  "level": "INFO",
  "logger": "unified_agent",
  "message": "Executing skill: web_search",
  "context": {
    "session_key": "telegram_user123",
    "skill": "web_search",
    "duration_ms": 1234
  }
}
```

---

## 🚀 Deployment

### Docker (Recommended)

```dockerfile
# Dockerfile (example)
FROM python:3.11-slim

WORKDIR /app
COPY . .

RUN pip install uv && uv pip install -e .

CMD ["python", "main.py", "--all"]
```

```bash
# Build and run
docker build -t miniclaw:latest .
docker run -d --env-file .env -p 8000:8000 miniclaw:latest
```

### Systemd Service (Linux)

```ini
# /etc/systemd/system/miniclaw.service
[Unit]
Description=MiniClaw AI Assistant
After=network.target

[Service]
Type=simple
User=miniclaw
WorkingDirectory=/opt/miniclaw
EnvironmentFile=/opt/miniclaw/.env
ExecStart=/opt/miniclaw/.venv/bin/python main.py --all
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable miniclaw
sudo systemctl start miniclaw
sudo systemctl status miniclaw
```

### Cloud Platforms

**Heroku**:
```bash
# Add Procfile
echo "worker: python main.py --all" > Procfile
git push heroku main
```

**Railway / Render**:
- Point to this repo
- Add environment variables in dashboard
- Deploy automatically on push

---

## 📊 Monitoring

### Health Checks

The HTTP API includes health endpoints:

```bash
# Basic health
curl http://localhost:8000/health

# Detailed status
curl http://localhost:8000/status
```

### Metrics (Future Roadmap)

- [ ] Prometheus metrics endpoint
- [ ] Grafana dashboards
- [ ] OpenTelemetry tracing
- [ ] Error tracking (Sentry)

---

## 🗺️ Roadmap

### Near-Term (v1.x)
- [x] Multi-channel support (Telegram, Discord, API, CLI)
- [x] Hybrid memory system
- [x] Extensible skills framework
- [x] Multi-LLM support
- [ ] Web UI dashboard
- [ ] Voice input/output
- [ ] Image generation skills

### Mid-Term (v2.x)
- [ ] Multi-agent orchestration (LangGraph)
- [ ] MCP (Model Context Protocol) tool servers
- [ ] PostgreSQL persistent storage
- [ ] Mem0 integration for advanced memory
- [ ] Kubernetes deployment manifests

### Long-Term (v3.x)
- [ ] Fine-tuned models for specific tasks
- [ ] Plugin marketplace
- [ ] Self-improving prompts via RLHF
- [ ] Distributed deployment (multi-region)

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Code Standards
- Type hints for all functions
- Pydantic models for data validation
- Async/await for I/O operations
- Docstrings (Google style)
- Unit tests for new skills

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

Built with these amazing tools:
- [OpenAI](https://openai.com) - GPT models
- [Anthropic](https://anthropic.com) - Claude models
- [ChromaDB](https://trychroma.com) - Vector database
- [FastAPI](https://fastapi.tiangolo.com) - Modern web framework
- [Pydantic](https://pydantic-docs.helpmanual.io) - Data validation
- [python-telegram-bot](https://python-telegram-bot.org) - Telegram SDK
- [discord.py](https://discordpy.readthedocs.io) - Discord SDK

---

## 💬 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/miniclaw/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/miniclaw/discussions)
- **Email**: your.email@example.com

---

<div align="center">

**Built with ❤️ for the AI community**

[⭐ Star this repo](https://github.com/yourusername/miniclaw) • [🐛 Report Bug](https://github.com/yourusername/miniclaw/issues) • [💡 Request Feature](https://github.com/yourusername/miniclaw/issues)

</div>
