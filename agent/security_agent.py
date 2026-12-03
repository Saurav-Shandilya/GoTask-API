from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    Path("reports").mkdir(exist_ok=True)
    scripts = {
        "trivy": r"""
          docker run --rm -v "${PWD}:/src" -w /src ghcr.io/aquasecurity/trivy:latest \
            fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 0 \
            --format json --output /src/reports/trivy-fs.json /src
        """,
        "gitleaks": r"""
          docker run --rm --user "$(id -u):$(id -g)" -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory \
            -e GIT_CONFIG_VALUE_0=/repo -v "${PWD}:/repo" ghcr.io/zricethezav/gitleaks:latest \
            detect --source /repo --redact --report-format json --report-path /repo/reports/gitleaks.json
        """,
        "semgrep": r"""
          docker run --rm -v "${PWD}:/src" -w /src semgrep/semgrep:latest \
            semgrep scan --config p/golang --metrics=off --json --output /src/reports/semgrep.json .
        """,
    }
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(command, scripts.values()))
    log = ""
    failed = False
    for name, (code, output) in zip(scripts, results):
        log += f"\n=== {name} (exit {code}) ===\n{output}"
        failed = failed or code != 0
    return (1 if failed else 0), log


if __name__ == "__main__":
    run_stage_agent(
        "Security Scans",
        "Review Trivy HIGH/CRITICAL findings, any Gitleaks secret finding, and Semgrep findings. Treat confirmed vulnerabilities or secrets as actionable; do not invent findings absent from reports.",
        run_checks,
    )
