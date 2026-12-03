from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    return command(r"""
      set -euo pipefail
      cleanup() { docker rm -f staging-api staging-postgres >/dev/null 2>&1 || true; docker network rm staging-net >/dev/null 2>&1 || true; }
      trap cleanup EXIT
      IMAGE_TAG="${IMAGE_NAME}:${GITHUB_SHA}"
      docker load -i pkg/build/gotask-api.tar
      docker network create staging-net
      docker run -d --name staging-postgres --network staging-net \
        -e POSTGRES_USER=gotask -e POSTGRES_PASSWORD=ci_staging_only -e POSTGRES_DB=gotask_db \
        -v "${PWD}/migrations:/docker-entrypoint-initdb.d:ro" postgres:16-alpine
      for i in $(seq 1 20); do
        docker exec staging-postgres pg_isready -U gotask -d gotask_db >/dev/null 2>&1 && break
        sleep 2
      done
      docker run -d --name staging-api --network staging-net -p 8080:8080 \
        -e APP_NAME=gotask-api -e APP_PORT=8080 -e APP_ENV=staging -e APP_VERSION=1.0.0 \
        -e DB_HOST=staging-postgres -e DB_PORT=5432 -e DB_USER=gotask \
        -e DB_PASSWORD=ci_staging_only -e DB_NAME=gotask_db -e DB_SSLMODE=disable "${IMAGE_TAG}"
      for i in $(seq 1 15); do
        if curl -sf http://localhost:8080/health; then echo; echo "Staging health check passed."; exit 0; fi
        sleep 2
      done
      docker logs staging-api
      exit 1
    """)


if __name__ == "__main__":
    run_stage_agent(
        "Deploy to Staging",
        "Review ephemeral PostgreSQL/API startup and the /health check. Startup, database, or health-check failures are actionable.",
        run_checks,
    )
