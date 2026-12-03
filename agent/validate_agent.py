from pathlib import Path

from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    required = (
        "go.mod", "go.sum", "cmd/api/main.go", "Dockerfile", "docker-compose.yml",
        "migrations/001_create_tasks.sql", "docs/openapi.yaml", ".env.example",
    )
    missing = [path for path in required if not Path(path).is_file()]
    if missing:
        return 1, "Missing required files:\n" + "\n".join(missing)
    return command("""
      echo "Commit=${GITHUB_SHA} Ref=${GITHUB_REF_NAME}"
      git status --short
      go version
      go mod download
      go mod verify
      docker compose config -q
    """, env={"DB_PASSWORD": "ci-validation-placeholder"})


if __name__ == "__main__":
    run_stage_agent("Validate Project & Config", "Review required files, Go module verification, and Docker Compose validation; failures are actionable.", run_checks)
