# AIDO Experiment Sandbox

A language-based data science platform by **GenBio.AI**. Users interact with an AI assistant through a chat interface to perform data analysis — the assistant generates and executes Python code in a secure sandbox, producing visualizations, tables, and downloadable artifacts in real time.

## Features

https://www.loom.com/share/8bcc8193b4f645649385b6696025eb3c

- **Project & Session Management** — CRUD for projects; multiple sessions per project with isolated files, messages, and artifacts
- **AI Chat & Code Execution** — Natural language requests → LLM-generated Python code → executed in an isolated E2B sandbox → results streamed back via WebSocket
- **Prompt & Code Validation** — Off-topic prompts are rejected; generated code is checked for dangerous operations (AST-based) before execution
- **Auto-Retry on Failure** — Failed executions are automatically sent back to the LLM for correction and re-run
- **File Management** — Drag-and-drop upload (CSV, TSV, Excel) with automatic schema extraction; @mention files in chat to reference datasets
- **Artifacts & Visualization** — Plotly charts, HTML tables, PNG/SVG plots, CSV exports, and text output; gallery view with full-screen detail dialog
- **Version Control** — Create named snapshots, restore to a previous version, and compare two versions side-by-side
- **Sharing** — Time-limited share links with public read-only view; fork a shared session to continue the analysis in a new session
- **Developer Experience** — Auto-generated TypeScript types from OpenAPI, pre-commit hooks (Black, Ruff, ESLint, Prettier), backend test suite, Swagger/ReDoc API docs, Docker builds, Alembic auto-migration on deploy

## Tech Stack

### Frontend

- **Next.js 16** (App Router) with **React 19** and **TypeScript**
- **Tailwind CSS 4** + **shadcn/ui** (Radix UI primitives)
- **Zustand** for client state, **TanStack React Query** for server state
- **openapi-fetch** + **openapi-typescript** for type-safe API calls auto-generated from the backend OpenAPI schema
- **React-Hook-Form** + **Zod** for managing the forms and schema validation
- **Plotly.js** for interactive charts, **react-markdown** + **react-syntax-highlighter** for rich content
- **pnpm** as the package manager

### Backend

- **FastAPI** with **Python 3.11**
- **SQLAlchemy 2.0** (async) + **Alembic** for database migrations
- **PostgreSQL** (via Supabase in production)
- **OpenAI API** for LLM-powered code generation
- **E2B Code Interpreter** for sandboxed Python execution
- **Vercel Blob** for file/artifact storage
- **WebSockets** for real-time streaming responses
- **Poetry** as the package manager

### Infrastructure

- **Google Cloud Run** for hosting (frontend and backend)
- **Google Cloud Build** for CI/CD
- **Docker** multi-stage builds for both services
- **Husky** + **lint-staged** for pre-commit hooks

## Project Structure

```
AIDOExperimentSandbox/
├── frontend/                # Next.js application
│   ├── src/
│   │   ├── app/             # Pages (App Router)
│   │   ├── components/      # UI components (chat, artifacts, files, projects, versions)
│   │   ├── hooks/           # Custom React hooks
│   │   ├── lib/             # API client, WebSocket, Zustand stores, validations
│   │   └── types/           # TypeScript type definitions (auto-generated + manual)
│   ├── Dockerfile
│   └── cloudbuild.yaml
│
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/             # REST + WebSocket endpoints
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   ├── services/        # Business logic (orchestrator, LLM, sandbox, storage)
│   │   ├── db/              # Database engine and session config
│   │   └── utils/           # Code validation, file parsing, logging
│   ├── migrations/          # Alembic database migrations
│   ├── tests/               # Test suite
│   ├── Dockerfile
│   └── cloudbuild.yaml
│
└── package.json             # Root monorepo scripts (lint, format, husky)
```

## Development Setup

### Prerequisites

- **Python 3.11+**
- **Node.js 24+** with **pnpm**
- **PostgreSQL 14+**
- **Poetry** (Python package manager)

### 1. Clone and install root dependencies

```bash
git clone git@github.com:andyvalencia1105/AnalyticsSandbox.git
cd AIDOExperimentSandbox
npm install
```

### 2. Backend

```bash
cd backend

# Copy environment file and fill in your API keys
cp .env.example .env
```

Edit `.env` with your credentials:

| Variable            | Description                                                                                     |
| ------------------- | ----------------------------------------------------------------------------------------------- |
| `DATABASE_URL`      | PostgreSQL connection string (default: `postgresql://postgres:postgres@localhost:5432/aido_db`) |
| `OPENAI_API_KEY`    | OpenAI API key                                                                                  |
| `E2B_API_KEY`       | E2B sandbox API key                                                                             |
| `VERCEL_BLOB_TOKEN` | Vercel Blob storage token                                                                       |

```bash
# Install dependencies
poetry install

# Create database
python scripts/create_database.py

# Run migrations
alembic upgrade head

# Start the dev server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 3. Frontend

```bash
cd frontend

# Create environment file
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/" > .env.local
echo "NEXT_PUBLIC_WS_URL=ws://localhost:8000/" >> .env.local

# Install dependencies
pnpm install

# Generate API types from the running backend
pnpm generate:types

# Start the dev server
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Linting

```bash
# Lint and format both frontend and backend
npm run lint:all
```

For linting, Black and Ruff should be installed already on the backend.

## Deployment

Both services are deployed to **Google Cloud Run** via **Cloud Build**. Each service has its own `Dockerfile` and `cloudbuild.yaml`.

### Backend

The backend Docker image runs `alembic upgrade head` on startup (auto-migration), then starts Uvicorn on port 8080.

```bash
cd backend

gcloud builds submit --config cloudbuild.yaml --region us-central1

gcloud run deploy analytics-sandbox-backend --image us-central1-docker.pkg.dev/${project_id}/cloud-run-source-deploy/analytics-sandbox-backend --region us-central1 --allow-unauthenticated --set-env-vars "DATABASE_URL=your-pg-url,OPENAI_API_KEY=your-key,E2B_API_KEY=your-key,VERCEL_BLOB_TOKEN=your-token,CORS_ORIGINS=${frontend_url}"
```

### Frontend

The frontend builds as a Next.js standalone output. The API and WebSocket URLs are injected as build arguments.

```bash
cd frontend

gcloud builds submit -gcloud builds submit --config cloudbuild.yaml --region us-central1 --substitutions "_NEXT_PUBLIC_API_URL=${api_url},_NEXT_PUBLIC_WS_URL=${ws_url}"

gcloud run deploy analytics-sandbox-frontend --image us-central1-docker.pkg.dev/${project_id}/cloud-run-source-deploy/analytics-sandbox-frontend --region us-central1 --allow-unauthenticated
```

## Potential Improvements

- **Authentication & User Management** — User registration, login (OAuth / JWT), and role-based access control
- **Message Queue for Concurrent Requests** — Message broker (Redis / RabbitMQ / Cloud Tasks) for sandbox execution, enabling horizontal scaling
- **Enhanced Shared Session Collaboration** — While users continue chatting on the shared session, the project/session management should be enhanced
- **Multi-LLM Provider Support & API Key Management** — Settings page to manage API keys and switch between providers (OpenAI, Anthropic, Gemini, open-source models)
- **Frontend Testing** — Unit tests (Vitest / React Testing Library) and end-to-end tests (Playwright / Cypress)
- **LLM Response Streaming** — Token-by-token streaming to the client for lower perceived latency
- **Rate Limiting & Usage Quotas** — Per-user API rate limits and usage caps to control LLM and sandbox costs
- **Session Export** — Export a session as a Jupyter notebook, PDF, or HTML report
- **Enhanced Artifact Interactivity** — Edit and re-run code in the browser, tweak chart parameters, transform table outputs
