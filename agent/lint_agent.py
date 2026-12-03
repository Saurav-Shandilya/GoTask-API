from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    return command(r"""
      unformatted="$(gofmt -l cmd internal)"
      if [ -n "$unformatted" ]; then
        echo "Files need gofmt:" >&2
        echo "$unformatted" >&2
        exit 1
      fi
      echo "gofmt passed."
      go vet ./...
      echo "[PLANNED] SonarQube static quality & coverage scan placeholder."
      echo "Configure SONAR_HOST_URL and SONAR_TOKEN secrets when onboarding SonarQube."
    """)


if __name__ == "__main__":
    run_stage_agent("Lint & Static Checks", "Review gofmt and go vet output. Formatting and static-analysis errors are actionable; the SonarQube placeholder is informational.", run_checks)
