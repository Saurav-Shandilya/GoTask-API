from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    return command(r"""
      set -euo pipefail
      cleanup() { docker rm -f dast-api dast-postgres >/dev/null 2>&1 || true; docker network rm dast-net >/dev/null 2>&1 || true; }
      trap cleanup EXIT
      IMAGE_TAG="${IMAGE_NAME}:${GITHUB_SHA}"
      docker load -i pkg/build/gotask-api.tar
      docker network create dast-net
      docker run -d --name dast-postgres --network dast-net \
        -e POSTGRES_USER=gotask -e POSTGRES_PASSWORD=ci_dast_only -e POSTGRES_DB=gotask_db \
        -v "${PWD}/migrations:/docker-entrypoint-initdb.d:ro" postgres:16-alpine
      for i in $(seq 1 20); do
        docker exec dast-postgres pg_isready -U gotask -d gotask_db >/dev/null 2>&1 && break
        sleep 2
      done
      docker run -d --name dast-api --network dast-net -p 8080:8080 \
        -e APP_NAME=gotask-api -e APP_PORT=8080 -e APP_ENV=dast -e APP_VERSION=1.0.0 \
        -e DB_HOST=dast-postgres -e DB_PORT=5432 -e DB_USER=gotask \
        -e DB_PASSWORD=ci_dast_only -e DB_NAME=gotask_db -e DB_SSLMODE=disable "${IMAGE_TAG}"
      ready=false
      for i in $(seq 1 15); do
        if curl -sf http://localhost:8080/health >/dev/null; then ready=true; break; fi
        sleep 2
      done
      if [ "$ready" != true ]; then docker logs dast-api; exit 1; fi
      mkdir -p zap-wrk && cp docs/openapi.yaml zap-wrk/openapi.yaml && chmod -R 777 zap-wrk
      docker run --rm --network dast-net -v "${PWD}/zap-wrk:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
        zap-baseline.py -t http://dast-api:8080/health -r zap-web-report.html -J zap-web-report.json -I
      docker run --rm --network dast-net -v "${PWD}/zap-wrk:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
        zap-api-scan.py -t /zap/wrk/openapi.yaml -f openapi -O http://dast-api:8080 \
        -r zap-api-report.html -J zap-api-report.json -I
    """)


if __name__ == "__main__":
    run_stage_agent(
        "DAST Security Testing",
        "Review OWASP ZAP web and API reports. Confirmed security issues are actionable; informational observations alone are not.",
        run_checks,
    )
