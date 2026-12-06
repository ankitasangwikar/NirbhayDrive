"""Criterion: Annotated output video saved.

outputs/highway_720p_annotated.mp4 opens in cv2.VideoCapture with same
width/height (1280x720) and frame count equal to frames_processed; sampled
frames contain drawn colored boxes/labels (differ from input frames).
"""
import re

import cv2
import numpy as np

from tests.conftest import run_cli, SAMPLES


def test_annotated_video_dimensions_and_frame_count(out_dir):
    proc = run_cli([
        str(SAMPLES / "highway_720p.mp4"),
        "--max-frames", "150",
        "--out-dir", str(out_dir),
    ])
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"

    m = re.search(r"frames=(\d+)", proc.stdout)
    assert m, f"could not parse frames_processed from stdout: {proc.stdout}"
    frames_processed = int(m.group(1))
    assert frames_processed == 150

    out_video = out_dir / "highway_720p_annotated.mp4"
    assert out_video.is_file()

    cap_out = cv2.VideoCapture(str(out_video))
    assert cap_out.isOpened(), "annotated video did not open in cv2.VideoCapture"
    width = int(cap_out.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap_out.get(cv2.CAP_PROP_FRAME_HEIGHT))
    assert (width, height) == (1280, 720), f"got {(width, height)}"

    out_frame_count = int(cap_out.get(cv2.CAP_PROP_FRAME_COUNT))
    assert out_frame_count == frames_processed, f"out video has {out_frame_count} frames, expected {frames_processed}"

    # sample a frame from the annotated output and compare to same-index input frame:
    # drawn boxes/labels should make them differ.
    cap_in = cv2.VideoCapture(str(SAMPLES / "highway_720p.mp4"))
    sample_idx = min(50, frames_processed - 1)
    cap_out.set(cv2.CAP_PROP_POS_FRAMES, sample_idx)
    cap_in.set(cv2.CAP_PROP_POS_FRAMES, sample_idx)
    ok_out, frame_out = cap_out.read()
    ok_in, frame_in = cap_in.read()
    cap_out.release()
    cap_in.release()
    assert ok_out and ok_in, "failed to read sampled frames"
    assert frame_out.shape == frame_in.shape
    diff = np.abs(frame_out.astype(int) - frame_in.astype(int))
    assert diff.sum() > 0, "annotated frame identical to input frame - no boxes drawn?"
