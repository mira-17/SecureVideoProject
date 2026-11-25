"""
(b) Degradation Test
Can the hidden data still be recovered after the stego video is compressed or
damaged in transmission?

1. Lossless re-save (FFV1 in MKV)       -> should survive (control case).
2. Lossy compression (H.264 MP4)        -> LSB data is destroyed; expected (team_decisions 12).
3. Lost first frame (packet loss)       -> header is lost; must fail cleanly.
4. Bit errors in the extracted payload  -> shows whether each cipher detects damage.
5. Damaged bytes inside the video file  -> must fail cleanly or report corruption.

"Fail cleanly" = an ExtractionError / ValueError with a message, never an unhandled crash.
Cases 4 and 5 are recorded, not asserted: the agreed format only checks "SECR" in the
first 4 bytes, so damage further in can give wrong data with no error (a finding for the report).
Saves Report/results/degradation.csv.
"""

import random

import pytest

from Tests.conftest import (ALGORITHMS, bit_error_rate, expected_bits, ffmpeg,
                            lsb_bits, read_file)
from Keys.keys import generate_key
from main import decrypt_package, encrypt_package
from Video.embed import embed
from Video.extract import ExtractionError, extract_data

CLEAN_ERRORS = (ExtractionError, ValueError)


@pytest.fixture(scope="module")
def stego(cover, workdir):
    """medium.txt + ChaCha20 hidden in the cover; returns (path, key, alg_id, payload, data)."""
    data = read_file("medium")
    key = generate_key("chacha20")
    algorithm_id, payload = encrypt_package("chacha20", data, key)
    path = workdir / "stego_degradation.avi"
    embed(str(cover), algorithm_id, payload, str(path))
    yield path, key, algorithm_id, payload, data
    path.unlink(missing_ok=True)


def try_recover(video, key):
    """Run extract + decrypt; return (outcome, recovered bytes or None, error text)."""
    try:
        algorithm_id, payload = extract_data(str(video))
        recovered = decrypt_package(algorithm_id, payload, key)
        return "recovered", recovered, ""
    except CLEAN_ERRORS as e:
        return "clean error", None, f"{type(e).__name__}: {e}"


def check_and_record(results, case, video, stego_info):
    _, key, algorithm_id, payload, data = stego_info
    sent = expected_bits(algorithm_id, payload)
    ber = bit_error_rate(sent, lsb_bits(video, len(sent)))
    outcome, recovered, error = try_recover(video, key)
    if outcome == "recovered" and recovered != data:
        outcome = "WRONG DATA ACCEPTED"
    results.add("degradation", case=case, ber=ber, outcome=outcome, error=error)
    return outcome, ber


def test_lossless_resave_survives(stego, workdir, results):
    out = workdir / "deg_lossless.mkv"
    ffmpeg("-i", stego[0], "-c:v", "ffv1", "-pix_fmt", "bgr0", out)
    outcome, ber = check_and_record(results, "lossless re-save (FFV1 .mkv)", out, stego)
    assert outcome == "recovered" and ber == 0


@pytest.mark.parametrize("crf", [0, 18, 28])
def test_lossy_compression(crf, stego, workdir, results):
    """H.264 MP4, like sharing on social media. crf 0 = best quality, 28 = typical web quality."""
    out = workdir / f"deg_h264_crf{crf}.mp4"
    ffmpeg("-i", stego[0], "-c:v", "libx264", "-crf", crf, "-pix_fmt", "yuv420p", out)
    outcome, ber = check_and_record(results, f"H.264 MP4 compression, crf {crf}", out, stego)
    assert outcome != "WRONG DATA ACCEPTED"
    assert outcome == "clean error"   # lossy compression destroys LSB data (expected)


def test_first_frame_lost(stego, workdir, results):
    """Packet loss that drops the first frame: the header and start of the data are gone."""
    out = workdir / "deg_drop_first.avi"
    ffmpeg("-i", stego[0], "-vf", "select=gte(n\\,1)", "-fps_mode", "passthrough",
           "-c:v", "ffv1", "-pix_fmt", "bgr0", out)
    outcome, _ = check_and_record(results, "first frame lost", out, stego)
    assert outcome == "clean error"


def test_damaged_file_bytes(stego, workdir, results):
    """Overwrite 4 KB in the middle of the stego file with random bytes (transmission damage)."""
    raw = bytearray(stego[0].read_bytes())
    rng = random.Random(1)
    # damage the start of the frame data (just after the AVI header), where the hidden data is
    start = 8192
    raw[start:start + 4096] = bytes(rng.getrandbits(8) for _ in range(4096))
    out = workdir / "deg_damaged.avi"
    out.write_bytes(bytes(raw))
    try:
        outcome, _ = check_and_record(results, "4 KB of file bytes damaged", out, stego)
    except Exception as e:  # e.g. the decoder itself refuses the file
        results.add("degradation", case="4 KB of file bytes damaged", ber=float("nan"),
                    outcome="decoder error", error=f"{type(e).__name__}: {e}")
        outcome = "decoder error"
    # Recorded, not asserted: the format has no integrity check (only "SECR" on the first
    # 4 bytes), so damage after the start can give wrong data with no error. See the CSV.
    assert outcome in ("recovered", "clean error", "decoder error", "WRONG DATA ACCEPTED")


@pytest.mark.parametrize("flips", [1, 10, 100])
@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_bit_errors_in_payload(algorithm, flips, results):
    """Flip random bits AFTER the first 32 bytes of the extracted payload.

    The SECR check only covers the first 4 plaintext bytes, so this shows whether
    damage elsewhere is detected (it is not, for stream ciphers: there is no MAC).
    Recorded for the report; the test only fails on an unhandled crash.
    """
    data = read_file("medium")
    key = generate_key(algorithm)
    algorithm_id, payload = encrypt_package(algorithm, data, key)
    damaged = bytearray(payload)
    rng = random.Random(flips)
    for position in rng.sample(range(32 * 8, len(payload) * 8), flips):
        damaged[position // 8] ^= 1 << (7 - position % 8)

    try:
        recovered = decrypt_package(algorithm_id, bytes(damaged), key)
        wrong = sum(a != b for a, b in zip(recovered, data)) + abs(len(recovered) - len(data))
        outcome = "undetected: data corrupted" if wrong else "no effect"
        bytes_wrong = wrong
    except ValueError as e:
        outcome, bytes_wrong = f"detected ({e})", None

    results.add("degradation_bitflips", algorithm=algorithm, bits_flipped=flips,
                outcome=outcome, plaintext_bytes_wrong=bytes_wrong)
