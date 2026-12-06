"""Criterion: Error handling.

missing file -> exit 1 with 'Input video not found'; .mov input -> exit 1
with 'Unsupported input'.
"""
from tests.conftest import run_cli, SAMPLES


def test_missing_file_exits_1_with_message(out_dir):
    proc = run_cli([
        str(SAMPLES / "does_not_exist_tscheck.mp4"),
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 1, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    combined = proc.stdout + proc.stderr
    assert "Input video not found" in combined, combined


def test_unsupported_extension_exits_1_with_message(out_dir):
    # .mov is not in SUPPORTED_INPUTS; file need not exist - extension check
    # or existence check could fire, but spec says 'Unsupported input' message.
    mov_path = SAMPLES / "highway_720p.mov"
    proc = run_cli([
        str(mov_path),
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 1, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    combined = proc.stdout + proc.stderr
    assert "Unsupported input" in combined, combined
