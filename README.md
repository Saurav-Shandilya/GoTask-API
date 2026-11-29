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
- Network access to pull `docker:27.3.1`, `docker:27.3.1-dind`, `golang:1.23-alpine`, `alpine:3.20`, and Go module dependencies (`github.com/lib/pq`)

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

## 14. Multi-Stage CI/CD Pipeline Skeleton

Both [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (GitHub Actions) and [`.gitlab-ci.yml`](.gitlab-ci.yml) (GitLab CI/CD) implement an equivalent 7-stage CI/CD pipeline skeleton:

1. **Validate** — Checks required repository files (`go.mod`, `go.sum`, `cmd/api/main.go`, `Dockerfile`, `docker-compose.yml`, `migrations/001_create_tasks.sql`, `docs/openapi.yaml`, `.env.example`), verifies Go module checksums (`go mod verify`), and validates `docker-compose.yml` syntax in GitHub Actions.
2. **Lint** — Enforces formatting (`gofmt -l cmd internal`) and runs static checks (`go vet ./...`).
3. **Test** — Runs `go test -v ./...` (currently no `*_test.go` files exist, so `go test` verifies package compilation and is ready for unit/integration tests).
4. **Build** — Compiles a static Linux binary (`bin/gotask-api`) and uploads it as a job artifact.
5. **Security Scan** — Runs two modular jobs: dependency integrity (`go mod verify` + `govulncheck`/`trivy` placeholder) and secret/SAST checks (verifies `.env` is not tracked and scans for hardcoded `postgres://user:pass@` URIs + `gosec`/`gitleaks` placeholder).
6. **Package** — Builds the multi-stage Docker image locally **without pushing to any registry** (Docker BuildKit in GitHub Actions; unprivileged Kaniko `--no-push --tar-path build/gotask-api.tar` in GitLab CI) and records `build/build-metadata.json`.
7. **Deploy** — Disabled/manual placeholder only (`when: manual` in GitLab CI; `workflow_dispatch` with `deploy_enabled=true` in GitHub Actions) configured via environment variables (`DEPLOY_ENV`, `DEPLOY_TARGET`), performing no real cloud or infrastructure operations.

### How to Run the Pipeline

- **GitHub Actions:** Automatically runs stages 1–6 on pushes or pull requests to `main`. Use **Actions -> CI/CD Pipeline -> Run workflow** to trigger manually (toggle `deploy_enabled` to `true` to exercise the deployment placeholder).
- **GitLab CI/CD:** Automatically runs stages 1–6 on branch pushes or via **Build -> Pipelines -> New pipeline**. Click the manual play button on `deploy_staging` or `deploy_production` (on `main`) to run the deployment placeholder.

### Current Tooling Limitations

- No `*_test.go` test files exist yet in the repository; `go test -v ./...` currently acts as a compilation check until tests are added.
- External scanners (`golangci-lint`, `govulncheck`, `gosec`, `gitleaks`, `trivy`) are represented as documented skeleton placeholders rather than auto-installed dependencies.
- `docker compose config -q` runs in GitHub Actions (`ubuntu-latest`) but is omitted in GitLab's `golang:1.23-alpine` validation job because the Docker Compose CLI is not included in that base image.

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

