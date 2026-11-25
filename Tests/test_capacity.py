"""
(f) Capacity and Boundary Test
1. Boundary: a payload that exactly fills the video is accepted and recovered;
   one byte more is rejected with a clear error (checked on a tiny generated video,
   then the capacity formula is checked on the real cover).
2. Payload analysis: the real cover is filled to several levels and PSNR/SSIM are
   measured, to show how much data fits before quality drops.
Saves Report/results/capacity.csv and capacity.png.

By default it fills up to 25 %. Set FULL_CAPACITY=1 to also test 50 % and 100 %
(needs several GB of RAM and a long time).
"""

import os
import secrets

import pytest

from Tests.conftest import (RESULTS_DIR, compare_videos, ffmpeg, frames_used)
from Video.embed import check_capacity, embed, get_video_info
from Video.extract import extract_data

HEADER_BYTES = 5
LEVELS = [0.001, 0.01, 0.05, 0.10, 0.25]
if os.environ.get("FULL_CAPACITY") == "1":
    LEVELS += [0.50, 1.00]
VERIFY_UP_TO = 0.10   # extraction is checked for these levels (higher levels take very long)


def capacity_bytes(width, height, frame_count):
    return width * height * 3 * frame_count // 8 - HEADER_BYTES


# ---------------------------------------------------------------- boundary

@pytest.fixture(scope="module")
def tiny_cover(workdir):
    """A 64x36, 2-frame lossless video, so 'completely full' can be tested quickly."""
    path = workdir / "tiny.avi"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=64x36:rate=2", "-frames:v", "2",
           "-c:v", "ffv1", "-pix_fmt", "bgr0", path)
    return path


def test_exactly_full_is_accepted(tiny_cover, workdir, results):
    width, height, _, frames = get_video_info(str(tiny_cover))
    cap = capacity_bytes(width, height, frames)
    payload = secrets.token_bytes(cap)
    stego = workdir / "tiny_full.avi"

    embed(str(tiny_cover), 3, payload, str(stego))
    algorithm_id, got = extract_data(str(stego))

    results.add("capacity_boundary", video="64x36 x 2 frames", capacity_bytes=cap,
                payload_bytes=cap, result="accepted and recovered" if got == payload else "FAIL")
    assert algorithm_id == 3 and got == payload


def test_one_byte_over_is_rejected(tiny_cover, workdir, results):
    width, height, _, frames = get_video_info(str(tiny_cover))
    cap = capacity_bytes(width, height, frames)
    stego = workdir / "tiny_over.avi"

    with pytest.raises(ValueError, match="Payload too large"):
        embed(str(tiny_cover), 3, secrets.token_bytes(cap + 1), str(stego))

    results.add("capacity_boundary", video="64x36 x 2 frames", capacity_bytes=cap,
                payload_bytes=cap + 1, result="rejected (Payload too large)")
    assert not stego.exists(), "a stego video was written although the payload did not fit"


def test_real_cover_capacity(cover_info, results):
    """Capacity formula from team_decisions.md section 10, checked against embed.py."""
    width, height, _, frames = cover_info
    cap = capacity_bytes(width, height, frames)
    bits_full = (cap + HEADER_BYTES) * 8

    check_capacity(width, height, frames, bits_full)          # exactly full: OK
    with pytest.raises(ValueError):
        check_capacity(width, height, frames, bits_full + 8)  # one byte more: rejected

    results.add("capacity_boundary", video=f"cover {width}x{height} x {frames} frames",
                capacity_bytes=cap, payload_bytes=cap,
                result=f"max payload = {cap:,} bytes ({cap / 1024 / 1024:.1f} MB)")


def test_bad_algorithm_id_is_rejected(tiny_cover, workdir):
    with pytest.raises(ValueError):
        embed(str(tiny_cover), 9, b"data", str(workdir / "bad.avi"))


# ---------------------------------------------------------------- payload analysis

@pytest.mark.parametrize("level", LEVELS)
def test_quality_vs_payload(level, cover, cover_info, workdir, results):
    width, height, _, frames = cover_info
    size = max(1, int(capacity_bytes(width, height, frames) * level))
    payload = secrets.token_bytes(size)   # random bytes look exactly like ciphertext
    stego = workdir / f"stego_cap_{level}.avi"

    embed(str(cover), 3, payload, str(stego))
    used = frames_used((size + HEADER_BYTES) * 8, width, height)
    metrics = compare_videos(cover, stego, ssim_frames=used)

    recovered = "not checked"
    if level <= VERIFY_UP_TO:
        _, got = extract_data(str(stego))
        recovered = "yes" if got == payload else "NO"
    stego.unlink(missing_ok=True)

    results.add("capacity", fill_percent=level * 100, payload_bytes=size,
                frames_with_data=used, **metrics, recovered=recovered)
    assert recovered != "NO"
    assert metrics["psnr_data_frames_db"] > 40


def test_capacity_graph(results, plt):
    rows = results.tables.get("capacity", [])
    if not rows:
        pytest.skip("no capacity data")
    x = [r["fill_percent"] for r in rows]
    fig, ax1 = plt.subplots(figsize=(7, 4))
    ax1.plot(x, [r["psnr_whole_video_db"] for r in rows], "o-", label="PSNR whole video")
    ax1.plot(x, [r["psnr_data_frames_db"] for r in rows], "s--", label="PSNR frames with data")
    ax1.set_xscale("log")
    ax1.set_xlabel("payload (% of capacity, log scale)")
    ax1.set_ylabel("PSNR (dB)")
    ax2 = ax1.twinx()
    ax2.plot(x, [r["ssim_data_frames"] for r in rows], "^:", color="tab:green", label="SSIM")
    ax2.set_ylabel("SSIM (frames with data)")
    lines = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    labels = ax1.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
    ax1.legend(lines, labels, loc="lower left")
    ax1.set_title("Visual quality vs. payload size")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "capacity.png", dpi=150)
    plt.close(fig)
