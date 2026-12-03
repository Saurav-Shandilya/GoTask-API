# GoTask API

GoTask API is a lightweight, production-style Task Management REST API built with Go (`net/http`) and PostgreSQL. It serves as the demo application repository for **Agentix** (an AI-driven DevSecOps platform) to exercise its initial **CI Build Stage** on GitLab CI/CD.

> **Scope Note:** This repository intentionally implements **only the single `build` stage** in `.gitlab-ci.yml` (Go compilation + local Docker BuildKit image build + SHA256 digest capture). Testing, security scanning, registry publishing, and deployment stages are excluded by design for this phase.

---

## 1. Project Overview

GoTask API provides CRUD endpoints for managing tasks (`pending`, `in_progress`, `completed`) backed by PostgreSQL, structured JSON logging, graceful shutdown, multi-stage Docker BuildKit packaging, and a single-stage GitLab CI build pipeline ready for Agentix integration.

---

## 2. Architecture Overview

The application uses a clean layered Go architecture:

1. **Entrypoint (`cmd/api/main.go`)** — Loads environment configuration, initializes structured logging (`log/slog`), connects to PostgreSQL, ensures the schema exists, wires dependencies, registers `net/http` routes, and handles graceful shutdown (`SIGINT`/`SIGTERM`).
2. **Configuration (`internal/config/config.go`)** — Reads and validates application and database settings from environment variables without hardcoded credentials.
3. **Database (`internal/database/postgres.go`)** — Configures `database/sql` connection pooling and startup retry/ping handling.
4. **Models (`internal/models/task.go`)** — Defines `Task`, `TaskStatus`, and request DTOs.
5. **Repository (`internal/repository/task_repository.go`)** — Executes parameterized SQL queries against PostgreSQL.
6. **Service (`internal/service/task_service.go`)** — Enforces business validation rules (required title, valid status transitions, positive IDs).
7. **Handlers (`internal/handlers/`)** — Exposes JSON HTTP handlers for `/health` and `/api/v1/tasks`.

### Agentix Build Workflow Architecture

```text
GitLab Commit / MR
  └─> Agentix LangGraph Orchestrator
        └─> Build Agent (coordinates via GitLab API)
              └─> GitLab CI/CD (.gitlab-ci.yml — stage: build)
                    └─> GitLab Runner (isolated docker:dind)
                          ├─> go build -o bin/gotask-api ./cmd/api
                          └─> Docker BuildKit -> gotask-api:<commit-sha> + SHA256 digest
                    └─> Artifacts & Job Logs retrieved by Agentix
```

---

## 3. Technology Stack

| Category | Technology |
|---|---|
| Language | Go 1.22+ |
| HTTP Server | Go Standard Library (`net/http`) |
| Logging | Go Standard Library (`log/slog`) |
| Database | PostgreSQL 16 |
| Database Access | `database/sql` + `github.com/lib/pq` |
| API Specification | OpenAPI 3.0.3 (`docs/openapi.yaml`) |
| Containerization | Docker (multi-stage build) + Docker BuildKit |
| Local Orchestration | Docker Compose |
| CI/CD | GitLab CI/CD (single `build` stage) |

---

## 4. Project Folder Structure

```text
gotask-api/
├── cmd/
│   └── api/
│       └── main.go
├── internal/
│   ├── config/
│   │   └── config.go
│   ├── database/
│   │   └── postgres.go
│   ├── handlers/
│   │   ├── health.go
│   │   └── tasks.go
│   ├── models/
│   │   └── task.go
│   ├── repository/
│   │   └── task_repository.go
│   └── service/
│       └── task_service.go
├── migrations/
│   └── 001_create_tasks.sql
├── docs/
│   └── openapi.yaml
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitlab-ci.yml
├── go.mod
├── go.sum
├── Makefile
└── README.md
```

---

## 5. Prerequisites

- **Go 1.22+** (for local Go builds without Docker)
- **PostgreSQL 16+** (if running natively without Docker Compose)
- **Docker** (with BuildKit enabled) and **Docker Compose v2**
- **Git** and **curl** (for local API verification)
- **GitLab** project + **GitLab Runner** (for CI builds)

---

## 6. Local Installation Instructions

Clone the repository and download Go dependencies:

```bash
git clone <your-gitlab-repo-url>
cd gotask-api
go mod download
```

Compile the binary locally:

```bash
go build -o bin/gotask-api ./cmd/api
```

---

## 7. Environment Configuration

Copy `.env.example` to `.env` and update values as needed:

```bash
cp .env.example .env
```

| Variable | Description | Default / Example |
|---|---|---|
| `APP_NAME` | Application name reported in `/health` | `gotask-api` |
| `APP_PORT` | HTTP server listen port | `8080` |
| `APP_ENV` | Runtime environment label | `development` |
| `APP_VERSION` | Application version reported in `/health` | `1.0.0` |
| `DB_HOST` | PostgreSQL hostname (`localhost` locally, `postgres` in Compose) | `postgres` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_USER` | PostgreSQL username (required) | `gotask` |
| `DB_PASSWORD` | PostgreSQL password (required, never hardcoded) | `change_me` |
| `DB_NAME` | PostgreSQL database name (required) | `gotask_db` |
| `DB_SSLMODE` | PostgreSQL SSL mode | `disable` |

---

## 8. PostgreSQL Setup

### Option A: Automatic via Docker Compose (Recommended)

`docker-compose.yml` starts PostgreSQL 16 and automatically executes `migrations/001_create_tasks.sql` on initial volume creation. The Go service also ensures the `tasks` table exists at startup.

### Option B: Manual Local PostgreSQL

Create the user and database, then apply the migration:

```sql
CREATE USER gotask WITH PASSWORD 'change_me';
CREATE DATABASE gotask_db OWNER gotask;
```

```bash
psql -h localhost -U gotask -d gotask_db -f migrations/001_create_tasks.sql
```

Export environment variables (setting `DB_HOST=localhost`) and run the API:

```bash
export APP_NAME=gotask-api
export APP_PORT=8080
export APP_ENV=development
export APP_VERSION=1.0.0
export DB_HOST=localhost
export DB_PORT=5432
export DB_USER=gotask
export DB_PASSWORD=change_me
export DB_NAME=gotask_db
export DB_SSLMODE=disable

go run ./cmd/api
```

---

## 9. API Endpoint Documentation

Full OpenAPI specification: `docs/openapi.yaml`.

Allowed task `status` values: `pending`, `in_progress`, `completed`.

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service health and version metadata |
| `POST` | `/api/v1/tasks` | Create a new task |
| `GET` | `/api/v1/tasks` | List all tasks |
| `GET` | `/api/v1/tasks/{id}` | Retrieve a single task by ID |
| `PUT` | `/api/v1/tasks/{id}` | Update `title`, `description`, and/or `status` |
| `DELETE` | `/api/v1/tasks/{id}` | Delete a task by ID |

### Example `curl` Commands

**Health check:**

```bash
curl -s http://localhost:8080/health
```

**Create a task:**

```bash
curl -s -X POST http://localhost:8080/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Verify Agentix Build","description":"Run GitLab single-stage build"}'
```

**List all tasks:**

```bash
curl -s http://localhost:8080/api/v1/tasks
```

**Get a task by ID:**

```bash
curl -s http://localhost:8080/api/v1/tasks/1
```

**Update a task:**

```bash
curl -s -X PUT http://localhost:8080/api/v1/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"title":"Verify Agentix Build","description":"Image digest recorded","status":"completed"}'
```

**Delete a task:**

```bash
curl -s -X DELETE http://localhost:8080/api/v1/tasks/1
```

---

## 10. Docker Image Build Instructions

Build the production multi-stage image locally with Docker BuildKit:

```bash
DOCKER_BUILDKIT=1 docker build --progress=plain -t gotask-api:local .
```

Inspect the resulting image digest:

```bash
docker image inspect --format '{{.Id}}' gotask-api:local
```

---

## 11. Docker Compose Execution

1. Create `.env` from `.env.example`:

   ```bash
   cp .env.example .env
   ```

2. Build and start PostgreSQL and GoTask API:

   ```bash
   docker compose up --build -d
   ```

3. Verify the API is running:

   ```bash
   curl -s http://localhost:8080/health
   ```

4. View logs or stop services:

   ```bash
   docker compose logs -f api
   docker compose down
   ```

---

## 12. GitLab Repository Setup

1. Create a new project in GitLab (for example `gotask-api`).
2. Initialize Git locally (if not already initialized) and push the source code:

   ```bash
   git init
   git add .
   git commit -m "Initial GoTask API for Agentix CI build"
   git branch -M main
   git remote add origin <your-gitlab-repo-url>
   git push -u origin main
   ```

3. Confirm `.gitlab-ci.yml` is present in the root of the default branch.

---

## 13. GitLab Runner Requirements

The `.gitlab-ci.yml` pipeline uses an isolated Docker-in-Docker (`docker:27.3.1-dind`) service so builds never require mounting the host `/var/run/docker.sock`.

Your GitLab Runner (`docker` executor) requires:

- `privileged = true` in the runner's `config.toml` (to run the isolated `docker:dind` service container with TLS enabled)
- Network access to pull `docker:27.3.1`, `docker:27.3.1-dind`, `golang:1.23-alpine`, `alpine:3.24`, and Go module dependencies (`github.com/lib/pq`)

Example `/etc/gitlab-runner/config.toml` snippet:

```toml
[[runners]]
  name = "agentix-docker-runner"
  executor = "docker"
  [runners.docker]
    image = "docker:27.3.1"
    privileged = true
    volumes = ["/certs/client", "/cache"]
```

---

## 14. Multi-Stage DevSecOps Pipeline

Both [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (GitHub Actions) and [`.gitlab-ci.yml`](.gitlab-ci.yml) (GitLab CI/CD) cover the same 9-stage DevSecOps process. GitHub Actions now runs stages sequentially with stage-specific agents; GitLab remains unchanged:

1. **Validate Project & Config** — Checks required repository files, Git state, `go mod verify`, and `docker compose config -q` (in GitHub Actions).
2. **Lint & Static Checks** — Runs `gofmt -l cmd internal`, `go vet ./...`, and includes a planned **SonarQube** placeholder step.
3. **Run Tests** — Runs unit tests and PostgreSQL integration tests sequentially within one stage agent.
4. **Build Go Binary** — Compiles an optimized static Linux binary (`CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o bin/gotask-api ./cmd/api`) and uploads the artifact.
5. **Security Scanning** — Runs **Trivy** (filesystem/dependencies), **Gitleaks** (secrets), and **Semgrep** (SAST) concurrently inside one stage job; that stage's agent reviews all three JSON reports.
6. **Package Docker Image** — Builds the multi-stage Docker image locally with **no registry push** (Docker BuildKit on GitHub Actions; unprivileged Kaniko `--no-push` on GitLab CI), scans the packaged image with **Trivy**, and records `build/build-metadata.json`.
7. **Deploy to Staging** — Starts an ephemeral PostgreSQL + `gotask-api` staging stack and checks `/health` on GitHub Actions; acts as a configurable staging placeholder (`STAGING_URL`) on unprivileged GitLab runners.
8. **DAST Security Testing (OWASP ZAP)** — Runs `zap-baseline.py` (web) and `zap-api-scan.py` (OpenAPI via `docs/openapi.yaml`) against the staging container on GitHub Actions (or `$STAGING_URL` when set on GitLab) and uploads HTML/JSON vulnerability reports.
9. **Final Deployment (Production Placeholder)** — Disabled/manual by default (`workflow_dispatch` with `deploy_production=true` on GitHub; `when: manual` + `allow_failure: true` on `main` in GitLab) with zero real cloud deployments.

### How to Run the Pipeline

- **GitHub Actions:** Stage agents run in order on pushes/PRs to `main`; a failed stage stops later stages and invokes remediation. Use **Actions -> DevSecOps CI/CD Pipeline -> Run workflow** with `deploy_production=true` to run the production placeholder stage.
- **GitLab CI/CD:** Stages 1–8 run automatically via **Build -> Pipelines -> New pipeline**. Set `STAGING_URL` in CI/CD variables to point Stage 8 (OWASP ZAP) at a live staging endpoint, and click the manual play button on `deploy_production` (`main`) for Stage 9.

### Current Tooling Limitations

- No `*_test.go` test files exist yet in the repository; `go test` currently validates package compilation until unit/integration tests are added.
- **SonarQube** (Stage 2) and **Production Deployment** (Stage 9) are placeholders requiring external credentials/infrastructure when enabled.
- On unprivileged GitLab runners without a Docker daemon, Stage 7 (`deploy_staging`) does not start local containers inside the job, and Stage 8 (`dast_zap`) requires `STAGING_URL` to run live OWASP ZAP scans.

### GitHub Actions Stage and Remediation Agents

Each GitHub Actions stage calls its own Pydantic AI entrypoint: `validate_agent.py`, `lint_agent.py`, `tests_agent.py`, `build_agent.py`, `security_agent.py`, `package_agent.py`, `staging_agent.py`, `dast_agent.py`, and `production_agent.py`. Each entrypoint runs only its stage's fixed checks/tools and has its own review instructions; shared model/report handling lives in `agent/stage_runtime.py`. The next stage depends on the current stage succeeding. When a stage fails or its reviewer finds an actionable issue, the workflow stops advancing and calls the shared remediation agent in `.github/workflows/remediation.yml`.

To enable it in GitHub:

1. Add the repository Actions secret `OPENROUTER_API_KEY` using your OpenRouter key.
2. Optionally add the repository Actions variable `PYDANTIC_AI_MODEL` (defaults to `openai/gpt-4.1-mini`; use an OpenRouter model slug such as `anthropic/claude-sonnet-4.6` if preferred).
3. To let the agent open draft remediation PRs, ask the repository owner to create a fine-grained token restricted to this repository with **Contents: Read and write** and **Pull requests: Read and write**, then save it as the repository Actions secret `AGENT_REMEDIATION_TOKEN`. If that secret is absent, the agent still publishes its report and patch artifact for you to apply manually.

For an internal pull request, a generated patch opens as a **draft remediation pull request** targeting the PR's source branch. For a manual or push run, it targets the branch selected for that run. Review and merge it to apply the fix; the target branch's workflow starts a new run from Stage 1. The agent never merges its own patch. Fork pull requests are excluded because their code must not receive the model or write token.

The developer interface is the Actions run summary/artifact plus the draft PR review; no Actions Environment configuration is needed. It does not provide a separate conversational web dashboard. Trivy and ZAP still return reports without failing their commands; actionable findings identified by the stage agent stop the chain and invoke remediation.

---

## 15. Connecting the Repository to Agentix

1. Ensure the GitLab project has a registered runner matching the requirements above and a GitLab API token with `api` / `read_repository` scope configured in Agentix.
2. In Agentix, register the GoTask GitLab repository URL and target branch (e.g., `main`).
3. Trigger a build from Agentix (or push a new commit / merge request to GitLab).
4. Agentix's LangGraph orchestrator invokes the Build Agent, which tracks the GitLab `build` pipeline job rather than compiling locally inside Agentix.
5. Once the job finishes, Agentix fetches the job status, build logs, commit SHA, image tag (`gotask-api:<commit-sha>`), and SHA256 image digest (`build/build-metadata.json`).

---

## 16. Troubleshooting Common Build Failures

- **`docker info` times out in CI (`Docker daemon did not become ready in time`)**
  - Ensure the GitLab Runner has `privileged = true` and `/certs/client` mounted in `config.toml` so `docker:27.3.1-dind` can start with TLS.
- **`go mod download` fails in CI or Docker build**
  - Verify the runner/container has outbound HTTPS access to `proxy.golang.org` and `sum.golang.org`, or configure `GOPROXY` in GitLab CI variables.
- **`missing required environment variable: DB_PASSWORD` when running locally**
  - Export `DB_USER`, `DB_PASSWORD`, and `DB_NAME` (or copy `.env.example` to `.env` when using Docker Compose).
- **Port `8080` already in use locally**
  - Set `APP_PORT=8081` (or another free port) in `.env` or your shell environment.

