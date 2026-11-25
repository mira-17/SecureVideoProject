"""
Shared setup for the Phase 5 tests (COM0430 Secure Video Project).

Run from the project folder:
    pytest Tests -s            full run (all combinations, whole video) - slow, for the report
    pytest Tests -s --quick    demo run (first 1 second of the video, fewer slow cases) - a few minutes
Results (CSV tables + PNG graphs) are saved in Report/results/.

Needs: numpy, opencv-python, pytest, matplotlib, and FFmpeg/ffprobe on the PATH.
The cover video must be at Videos/lossless.avi.
"""

import csv
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from main import encrypt_package, decrypt_package       # noqa: E402
from Keys.keys import generate_key                       # noqa: E402
from Video.embed import embed, get_video_info              # noqa: E402
from Video.extract import extract_data                   # noqa: E402

COVER = ROOT / "Videos" / "lossless.avi"
RESULTS_DIR = ROOT / "Report" / "results"
TEST_FILES = {
    "small": ROOT / "Test_Files" / "small.txt",
    "medium": ROOT / "Test_Files" / "medium.txt",
    "large": ROOT / "Test_Files" / "large.bin",
}
ALGORITHMS = ["rc4", "des", "chacha20"]


# ---------------------------------------------------------------- helpers

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_file(name):
    return TEST_FILES[name].read_bytes()


def ffmpeg(*args):
    """Run an FFmpeg command and stop the test if it fails."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def rgb_frames(video_path):
    """Yield every frame of a video as an RGB uint8 array (height, width, 3)."""
    width, height, _, _ = get_video_info(str(video_path))
    size = width * height * 3
    process = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(video_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE)
    try:
        while True:
            raw = process.stdout.read(size)
            if len(raw) < size:
                break
            yield np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))
    finally:  # also runs when the caller stops early, so FFmpeg never hangs
        process.kill()
        process.stdout.close()
        process.wait()


def lsb_bits(video_path, number_of_bits):
    """Read the first number_of_bits LSBs in the agreed order (frame, row, column, R->G->B)."""
    out = []
    have = 0
    for frame in rgb_frames(video_path):
        flat = frame.reshape(-1) & 1
        take = min(len(flat), number_of_bits - have)
        out.append(flat[:take])
        have += take
        if have >= number_of_bits:
            break
    bits = np.concatenate(out) if out else np.zeros(0, dtype=np.uint8)
    if len(bits) < number_of_bits:  # video too short: count missing bits as errors
        bits = np.concatenate([bits, np.full(number_of_bits - len(bits), 2, dtype=np.uint8)])
    return bits


def expected_bits(algorithm_id, payload):
    """The exact bit stream embed.py writes: 1-byte ID + 4-byte length + payload, MSB first."""
    data = bytes([algorithm_id]) + len(payload).to_bytes(4, "big") + payload
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def bit_error_rate(sent_bits, received_bits):
    return float(np.count_nonzero(sent_bits != received_bits)) / len(sent_bits)


def frames_used(number_of_bits, width, height):
    per_frame = width * height * 3
    return -(-number_of_bits // per_frame)  # ceiling division


def run_pipeline(algorithm, data, cover, stego):
    """encrypt -> embed -> extract -> decrypt. Returns (recovered, timings dict, payload, alg_id)."""
    key = generate_key(algorithm)
    t = {}
    start = time.perf_counter()
    algorithm_id, payload = encrypt_package(algorithm, data, key)
    t["encrypt_s"] = time.perf_counter() - start

    start = time.perf_counter()
    embed(str(cover), algorithm_id, payload, str(stego))
    t["embed_s"] = time.perf_counter() - start

    start = time.perf_counter()
    got_id, got_payload = extract_data(str(stego))
    t["extract_s"] = time.perf_counter() - start

    start = time.perf_counter()
    recovered = decrypt_package(got_id, got_payload, key)
    t["decrypt_s"] = time.perf_counter() - start
    return recovered, t, payload, algorithm_id


# ---- image quality metrics

def psnr_from_mse(mse):
    return float("inf") if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def ssim(img1, img2):
    """SSIM (Wang et al. 2004): 11x11 Gaussian window, sigma 1.5, averaged over R, G, B."""
    import cv2
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    values = []
    for ch in range(3):
        a = img1[:, :, ch].astype(np.float64)
        b = img2[:, :, ch].astype(np.float64)
        blur = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5)  # noqa: E731
        mu_a, mu_b = blur(a), blur(b)
        var_a = blur(a * a) - mu_a ** 2
        var_b = blur(b * b) - mu_b ** 2
        cov = blur(a * b) - mu_a * mu_b
        num = (2 * mu_a * mu_b + c1) * (2 * cov + c2)
        den = (mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2)
        values.append(float(np.mean(num / den)))
    return float(np.mean(values))


def compare_videos(cover, stego, ssim_frames):
    """Compare cover (converted to RGB, as embed.py does) with stego, frame by frame.

    Returns PSNR over the whole video, PSNR over the first ssim_frames frames
    (the ones carrying data) and mean SSIM over those frames.
    """
    total_sq, total_n = 0.0, 0
    used_sq, used_n = 0.0, 0
    ssims = []
    for i, (a, b) in enumerate(zip(rgb_frames(cover), rgb_frames(stego))):
        diff = a.astype(np.int16) - b.astype(np.int16)
        sq = float(np.sum(diff.astype(np.int64) ** 2))
        total_sq += sq
        total_n += diff.size
        if i < ssim_frames:
            used_sq += sq
            used_n += diff.size
            ssims.append(ssim(a, b))
    return {
        "psnr_whole_video_db": psnr_from_mse(total_sq / total_n),
        "psnr_data_frames_db": psnr_from_mse(used_sq / used_n) if used_n else float("inf"),
        "ssim_data_frames": float(np.mean(ssims)) if ssims else 1.0,
    }


# ---------------------------------------------------------------- quick (demo) mode

def pytest_addoption(parser):
    parser.addoption("--quick", action="store_true",
                     help="demo mode: 1-second cover clip and only the fast test cases")


def is_slow_case(params):
    """Cases left out in --quick mode (they add minutes but show nothing new)."""
    if params.get("algorithm") == "des" and params.get("file_name") == "large":
        return True                      # pure-Python DES on 500 KB takes ~20 s each way
    if params.get("level", 0) > 0.01:
        return True                      # big capacity fills
    if params.get("crf") in (0, 28):
        return True                      # one compression level (crf 18) is enough to show it
    if params.get("flips") == 10:
        return True
    return False


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--quick"):
        return
    keep, drop = [], []
    for item in items:
        params = getattr(getattr(item, "callspec", None), "params", {})
        (drop if is_slow_case(params) else keep).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep


# ---------------------------------------------------------------- fixtures

QUICK_SECONDS = 1


@pytest.fixture(scope="session")
def cover(request, tmp_path_factory):
    if not COVER.exists():
        pytest.skip(f"Cover video not found: {COVER} (download lossless.avi from the Drive)")
    if not request.config.getoption("--quick"):
        return COVER
    # Demo mode: same video, but only the first second, so every embed is ~10x faster.
    clip = tmp_path_factory.mktemp("quick") / "lossless_1s.avi"
    ffmpeg("-i", COVER, "-t", QUICK_SECONDS, "-c:v", "ffv1", "-an", clip)
    return clip


@pytest.fixture(scope="session")
def cover_info(cover):
    return get_video_info(str(cover))


@pytest.fixture(scope="session")
def workdir(tmp_path_factory):
    return tmp_path_factory.mktemp("svp")


class Results:
    """Collects rows per table and writes Report/results/<table>.csv at the end of the run."""

    def __init__(self):
        self.tables = {}

    def add(self, table, **row):
        self.tables.setdefault(table, []).append(row)

    def save(self):
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        for table, rows in self.tables.items():
            fields = []
            for row in rows:
                fields += [k for k in row if k not in fields]
            with open(RESULTS_DIR / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for row in rows:
                    writer.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v)
                                     for k, v in row.items()})
            print(f"\n[results] saved {RESULTS_DIR / (table + '.csv')}")


@pytest.fixture(scope="session")
def results():
    r = Results()
    yield r
    r.save()


@pytest.fixture(scope="session")
def plt():
    """matplotlib.pyplot, or skip the graph if matplotlib is not installed."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as pyplot
    except ImportError:
        pytest.skip("matplotlib not installed: pip install matplotlib")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return pyplot
