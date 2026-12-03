import json
import os
from datetime import datetime, timezone
from pathlib import Path

from stage_runtime import command, run_stage_agent


def run_checks() -> tuple[int, str]:
    rc, output = command("""
      set -o pipefail
      mkdir -p build reports
      IMAGE_TAG="${IMAGE_NAME}:${GITHUB_SHA}"
      docker build --progress=plain --iidfile build/image.iid -t "${IMAGE_TAG}" . 2>&1 | tee build/build.log
      docker save "${IMAGE_TAG}" -o build/gotask-api.tar
      docker run --rm -v "${PWD}:/src" ghcr.io/aquasecurity/trivy:latest \
        image --input /src/build/gotask-api.tar --severity HIGH,CRITICAL --exit-code 0 \
        --format json --output /src/reports/trivy-image.json
    """)
    if rc:
        return rc, output
    image_tag = f"{os.environ['IMAGE_NAME']}:{os.environ['GITHUB_SHA']}"
    image_id = Path("build/image.iid").read_text().strip()
    inspect_rc, inspect_log = command(f'docker image inspect --format "{{{{.Id}}}}" "{image_tag}"')
    if inspect_rc:
        return inspect_rc, output + inspect_log
    metadata = {
        "application": os.environ["APP_NAME"],
        "commit_sha": os.environ["GITHUB_SHA"],
        "branch": os.environ.get("GITHUB_REF_NAME", ""),
        "run_id": os.environ["GITHUB_RUN_ID"],
        "image_name": os.environ["IMAGE_NAME"],
        "image_tag": image_tag,
        "image_digest": image_id,
        "inspected_image_id": inspect_log.strip(),
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "success",
    }
    Path("build/build-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return 0, output + json.dumps(metadata, indent=2) + "\n"


if __name__ == "__main__":
    run_stage_agent(
        "Package Docker Image",
        "Review Docker build and packaged-image Trivy output. Build errors or confirmed HIGH/CRITICAL image vulnerabilities are actionable.",
        run_checks,
    )
