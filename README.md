# InboxOps

AI-powered email operations automation backend. Reads emails, classifies intent, scores priority, decides actions, and executes business workflows — all with full audit logging and human approval controls.

## What It Does

```
Email arrives → Classify intent → Score priority → Plan actions → Execute → Report
```

An email comes in. The system reads it, classifies it (lead, support, meeting request, invoice, internal task, or low priority), scores its urgency and business value, decides what to do, and takes action:

- **Lead email** → CRM entry + Notion task + draft reply + follow-up reminder
- **Support email** → Notion ticket + draft reply + escalation if urgent
- **Meeting request** → Draft reply with availability + follow-up reminder
- **Invoice** → Flagged for finance review + Notion task
- **Internal task** → Notion task created
- **Low priority** → CRM entry only, no action

Every decision is logged. Sensitive actions (sending replies, updating records) require human approval before execution.

## Architecture

```
app/
├── api/           # FastAPI route handlers (thin controllers)
├── core/          # Config, structured logging
├── db/            # Database engine and session management
├── models/        # SQLModel database tables
├── schemas/       # Pydantic request/response schemas
├── services/      # Business logic (classifier, scorer, planner, drafter, CRM, audit, reporter)
├── agents/        # Orchestration pipeline
├── integrations/  # MCP server adapters (Gmail, Notion)
└── workers/       # Background scheduler
```

**Design principles:**
- Route handlers are thin — business logic lives in services
- Workflow orchestration is a clean linear pipeline, not over-engineered
- External services (Gmail, Notion) are behind adapter interfaces
- All secrets come from environment variables
- SQLite for development, structured for easy PostgreSQL migration

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI |
| AI | Claude API (structured tool use) |
| Database | SQLite (SQLModel/SQLAlchemy) |
| Schemas | Pydantic v2 |
| Integrations | MCP servers (Gmail, Notion) |
| Background jobs | APScheduler |
| Logging | structlog |
| Retries | tenacity |
| Testing | pytest |
| Containerization | Docker + Docker Compose |

## Quick Start

### Prerequisites

- Python 3.11+
- An LLM API key from any supported provider (all have free tiers except Anthropic):
  - **Groq** (recommended, free) — https://console.groq.com/keys
  - **Gemini** (free) — https://aistudio.google.com/apikey
  - **OpenAI** — https://platform.openai.com/api-keys
  - **Anthropic** — https://console.anthropic.com/
- No key? The system still runs using its built-in rule-based fallback classifier.

### Setup

```bash
# Clone and enter the project
cd inboxops

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env — set LLM_PROVIDER (groq | gemini | openai | anthropic) and LLM_API_KEY
```

### Switching AI providers

The classifier and drafter work with any supported provider — just edit `.env`:

```bash
LLM_PROVIDER=groq          # or: gemini | openai | anthropic
LLM_API_KEY=your-key-here  # key for the chosen provider
LLM_MODEL=                 # optional; blank uses the provider's default model
```

Groq and Gemini are OpenAI-compatible and used via the `openai` SDK; Anthropic
uses its native SDK. The choice is transparent to the rest of the app.

### Run

```bash
# Seed sample emails
python -m app.cli seed

# Start the API server
uvicorn app.main:app --reload

# In another terminal: process a specific email
python -m app.cli process 1

# List all emails
python -m app.cli list

# View a report
python -m app.cli report 1
```

### Docker

```bash
docker compose up --build
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check with service status |
| `POST` | `/emails/ingest` | Ingest a new email |
| `POST` | `/emails/{id}/process` | Process an email through the pipeline |
| `GET` | `/emails/` | List emails (filterable by status) |
| `GET` | `/emails/{id}` | Get a specific email |
| `GET` | `/approvals/pending` | List actions awaiting approval |
| `POST` | `/approvals/{action_id}` | Approve or reject an action |
| `GET` | `/reports/email/{id}` | JSON report for a processed email |
| `GET` | `/reports/email/{id}/markdown` | Markdown report |
| `GET` | `/reports/batch` | Batch report of all processed emails |
| `GET` | `/audit/` | Query audit logs |

## Email Processing Pipeline

```
1. INGEST     Store raw email, deduplicate by message ID
2. CLASSIFY   AI classification into 6 categories (with rule-based fallback)
3. SCORE      Priority scoring: urgency (1-5) × business_value (1-5) = score (1-25)
4. PLAN       Determine actions based on category + priority
5. EXECUTE    Run auto-approved actions, queue others for approval
6. REPORT     Generate Markdown + JSON report, save audit trail
```

### Classification

Uses Claude API with structured tool use for deterministic JSON output. Falls back to keyword-based rules when the API is unavailable.

### Priority Scoring

```
priority_score = urgency × business_value

urgency:        1 (low) → 5 (critical)    — based on category + keyword signals
business_value: 1 (minimal) → 5 (high)    — based on category + revenue signals
```

Keyword boosters: "urgent", "ASAP", "enterprise", "contract", "$" etc.
Low-confidence classifications get a -1 urgency penalty.

### Approval Flow

Actions flagged as `approval_required` enter `AWAITING_APPROVAL` status. An operator reviews pending approvals via the API and approves or rejects each one. Approved actions execute immediately. Stale approvals (>24h) trigger warnings via the background worker.

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/
```

## CLI Reference

```bash
python -m app.cli seed              # Load sample emails
python -m app.cli list              # List all emails
python -m app.cli list --status pending  # Filter by status
python -m app.cli process <id>      # Process a specific email
python -m app.cli report <id>       # Print Markdown report
python -m app.cli sync              # Sync from Gmail (requires MCP server)
python -m app.cli worker            # Start background scheduler
```

## MCP Server Integration

InboxOps connects to Gmail and Notion through their respective MCP servers. Configure the server URLs in `.env`:

```
GMAIL_MCP_SERVER_URL=http://localhost:3100
NOTION_MCP_SERVER_URL=http://localhost:3101
```

The system works without MCP servers running — it gracefully degrades and logs warnings. This lets you develop and test the core pipeline independently.

## Project Structure Decisions

**Why no LangGraph?** The email processing workflow is sequential (classify → score → plan → execute). A linear pipeline is simpler, easier to debug, and easier to explain than a graph framework for this use case.

**Why SQLite first?** Fast to set up, zero dependencies, good enough for development and demos. The SQLModel/SQLAlchemy layer means switching to PostgreSQL is a one-line config change.

**Why rule-based fallback?** The AI classifier is the primary path, but having a keyword-based fallback means the system works without an API key — useful for testing and demos.

**Why approval flow?** Production ops tools need human-in-the-loop for sensitive actions. This demonstrates understanding of real-world automation constraints.
