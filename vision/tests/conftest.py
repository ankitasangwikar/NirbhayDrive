import subprocess
import sys
from pathlib import Path

import pytest

VISION_DIR = Path(__file__).resolve().parent.parent
SAMPLES = VISION_DIR / "samples"


def run_cli(args, cwd=VISION_DIR, timeout=180):
    """Run run.py with args, return CompletedProcess."""
    cmd = [sys.executable, "run.py", *args]
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


@pytest.fixture(scope="session")
def out_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("tscheck_outputs")
    return d
