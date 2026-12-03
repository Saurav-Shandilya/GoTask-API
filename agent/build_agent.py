from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    return command("""
      mkdir -p bin
      CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o bin/gotask-api ./cmd/api
      ls -lh bin/gotask-api
    """)


if __name__ == "__main__":
    run_stage_agent("Build Go Binary", "Review the optimized Linux Go build output. Compilation or artifact creation failures are actionable.", run_checks)
