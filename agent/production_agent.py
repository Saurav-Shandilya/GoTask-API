import os
from pathlib import Path

from stage_runtime import run_stage_agent


def run_checks() -> tuple[int, str]:
    metadata = Path("pkg/build/build-metadata.json").read_text()
    return 0, (
        "[PLACEHOLDER] Production deployment is disabled for real infrastructure.\n"
        f"DEPLOY_ENV={os.environ.get('DEPLOY_ENV')}\n"
        f"DEPLOY_TARGET={os.environ.get('DEPLOY_TARGET')}\n"
        f"DEPLOY_IMAGE_TAG={os.environ.get('DEPLOY_IMAGE_TAG')}\n{metadata}"
    )


if __name__ == "__main__":
    run_stage_agent(
        "Production Placeholder",
        "Review the existing production placeholder output. It performs no real deployment; do not claim otherwise.",
        run_checks,
    )
