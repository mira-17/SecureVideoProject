"""
(d) Performance Test
Compares the algorithms on encryption/decryption speed, CPU time and peak memory,
for small, medium and large data. Also times embedding and extraction for each size.
Saves Report/results/performance.csv and performance.png.
"""

import time
import tracemalloc

import pytest

from Tests.conftest import ALGORITHMS, TEST_FILES, read_file
from Keys.keys import generate_key
from main import decrypt_package, encrypt_package
from Video.embed import embed
from Video.extract import extract_data


def measure(function, *args, memory=True):
    """Return (result, wall seconds, CPU seconds, peak Python memory MB).

    Time is measured on a normal run. Memory is measured on a second run with
    tracemalloc, because tracemalloc slows Python down and would distort the times.
    """
    wall, cpu = time.perf_counter(), time.process_time()
    result = function(*args)
    wall, cpu = time.perf_counter() - wall, time.process_time() - cpu

    if not memory:
        return result, wall, cpu, float("nan")
    tracemalloc.start()
    function(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, wall, cpu, peak / (1024 * 1024)


@pytest.mark.parametrize("file_name", list(TEST_FILES))
@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_cipher_performance(algorithm, file_name, results):
    data = read_file(file_name)
    key = generate_key(algorithm)

    (algorithm_id, payload), enc_s, enc_cpu, enc_mb = measure(encrypt_package, algorithm, data, key)
    recovered, dec_s, dec_cpu, dec_mb = measure(decrypt_package, algorithm_id, payload, key)

    kb = len(data) / 1024
    results.add("performance",
                algorithm=algorithm, file=file_name, size_kb=kb,
                encrypt_s=enc_s, encrypt_cpu_s=enc_cpu, encrypt_peak_mb=enc_mb,
                encrypt_speed_kb_s=kb / enc_s if enc_s else float("inf"),
                decrypt_s=dec_s, decrypt_cpu_s=dec_cpu, decrypt_peak_mb=dec_mb,
                decrypt_speed_kb_s=kb / dec_s if dec_s else float("inf"),
                overhead_bytes=len(payload) - len(data))
    assert recovered == data


@pytest.mark.parametrize("file_name", list(TEST_FILES))
def test_embed_extract_performance(file_name, cover, workdir, results):
    """Embedding/extraction time does not depend on the cipher, only on the payload size."""
    data = read_file(file_name)
    key = generate_key("chacha20")
    algorithm_id, payload = encrypt_package("chacha20", data, key)
    stego = workdir / f"stego_perf_{file_name}.avi"

    _, emb_s, emb_cpu, _ = measure(embed, str(cover), algorithm_id, payload, str(stego), memory=False)
    (got_id, got_payload), ext_s, ext_cpu, ext_mb = measure(extract_data, str(stego))
    stego.unlink(missing_ok=True)

    results.add("performance_video", file=file_name, payload_bytes=len(payload),
                embed_s=emb_s, embed_cpu_s=emb_cpu,  # FFmpeg CPU time is not counted here
                extract_s=ext_s, extract_cpu_s=ext_cpu, extract_peak_mb=ext_mb)
    assert got_payload == payload


def test_performance_graph(results, plt):
    """Runs last in this file: bar chart of encryption/decryption time per algorithm and size."""
    rows = results.tables.get("performance", [])
    if not rows:
        pytest.skip("no performance data")
    import numpy as np
    files = list(TEST_FILES)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, what in zip(axes, ["encrypt_s", "decrypt_s"]):
        width = 0.8 / len(ALGORITHMS)
        for i, alg in enumerate(ALGORITHMS):
            values = [next((r[what] for r in rows if r["algorithm"] == alg and r["file"] == f), 0)
                      for f in files]
            ax.bar(np.arange(len(files)) + i * width, values, width, label=alg.upper())
        ax.set_xticks(np.arange(len(files)) + width)
        ax.set_xticklabels([f"{f}\n({TEST_FILES[f].stat().st_size // 1024} KB)" for f in files])
        ax.set_yscale("log")
        ax.set_ylabel("seconds (log scale)")
        ax.set_title(what.replace("_s", "").capitalize() + "ion time")
        ax.legend()
    fig.tight_layout()
    from Tests.conftest import RESULTS_DIR
    fig.savefig(RESULTS_DIR / "performance.png", dpi=150)
    plt.close(fig)
