# RepoPilot

AI-powered code review gatekeeper for development teams.

## Overview

RepoPilot is an automated PR review system that uses multiple AI agents to:

- Analyze code changes for security, performance, and quality issues
- Suggest test cases for uncovered code paths
- Generate fixes for low-risk issues
- Verify changes in a sandbox environment
- Post structured review comments on PRs

## Architecture

```
Webhook (GitHub/GitLab)
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│                    Pipeline Orchestrator                      │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │Retriever │→│ Reviewer │→│   Test   │                   │
│  │  Agent   │  │  Agent   │  │  Agent   │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
│       │              │              │                        │
│       ▼              ▼              ▼                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │   Fix    │→│ Verifier │→│ Reporter │                   │
│  │  Agent   │  │  Agent   │  │  Agent   │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                    PR Comment + Status
```

## Agents

| Agent | Responsibility |
|-------|---------------|
| RetrieverAgent | Locate related modules, call chains, similar changes, docs |
| ReviewerAgent | Security, performance, edge case, maintainability review |
| TestAgent | Generate unit/integration/edge case test suggestions |
| FixAgent | Generate patches for low-risk issues only |
| VerifierAgent | Run lint, typecheck, tests in sandbox |
| ReporterAgent | Format findings as structured PR comments |

## Quick Start

### Prerequisites

- Python 3.11+
- Redis
- GitHub App or GitLab webhook

### Installation

```bash
# Clone repository
git clone https://github.com/your-org/repopilot.git
cd repopilot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your API keys and configuration
```

### Running

```bash
# Start Redis
redis-server

# Start Celery worker
celery -A app.tasks worker --loglevel=info

# Start API server
uvicorn app.main:app --reload --port 8000
```

### Configuration

Key environment variables:

| Variable | Description |
|----------|-------------|
| `CLAUDE_API_KEY` | Anthropic API key |
| `OPENAI_API_KEY` | OpenAI API key |
| `DEFAULT_LLM_PROVIDER` | `claude` or `openai` |
| `GITHUB_WEBHOOK_SECRET` | GitHub webhook secret |
| `RISK_THRESHOLD_AUTO_FIX` | Max risk level for auto-fix (`low`) |

## Development

### Project Structure

```
app/
├── agents/          # AI agent implementations
│   ├── base.py      # Base agent interface
│   ├── retriever.py # Context retrieval
│   ├── reviewer.py  # Code review
│   ├── test.py      # Test generation
│   ├── fix.py       # Fix generation
│   ├── verifier.py  # Sandbox verification
│   └── reporter.py  # Report formatting
├── llm/             # LLM abstraction layer
│   ├── base.py      # Base LLM interface
│   ├── claude.py    # Claude implementation
│   ├── openai_llm.py # OpenAI implementation
│   └── factory.py   # Provider factory
├── models/          # Data models
│   ├── pr.py        # PR-related models
│   ├── review.py    # Review result models
│   └── agent.py     # Agent/pipeline state
├── rag/             # RAG components
│   ├── embeddings.py # Embedding models
│   ├── vectorstore.py # Vector storage
│   └── context.py   # Context builder
├── tasks/           # Celery tasks
│   ├── celery.py    # Celery config
│   └── review.py    # Review pipeline
├── utils/           # Utilities
│   ├── git.py       # Git operations
│   ├── diff.py      # Diff parsing
│   └── sandbox.py   # Sandbox execution
├── webhook/         # Webhook handlers
│   ├── github.py    # GitHub webhooks
│   └── gitlab.py    # GitLab webhooks
├── config.py        # Configuration
└── main.py          # FastAPI app
```

### Adding a New Agent

1. Create a new file in `app/agents/`
2. Extend `BaseAgent`
3. Implement the `run()` method
4. Add the agent to the pipeline in `app/tasks/review.py`

## License

MIT
