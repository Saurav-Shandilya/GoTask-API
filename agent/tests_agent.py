from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    return command("""
      echo "Running Go unit tests..."
      go test -v -race ./...
      echo "Running tagged integration tests..."
      DB_HOST=localhost DB_PORT=5432 DB_USER=gotask DB_PASSWORD=ci_integration_only \
        DB_NAME=gotask_db DB_SSLMODE=disable \
        go test -v -tags=integration ./...
    """)


if __name__ == "__main__":
    run_stage_agent("Unit & Integration Tests", "Review unit and PostgreSQL integration test output. Failing tests are actionable. This repository currently has no *_test.go files, so Go reporting no test files is expected and is not a finding.", run_checks)
