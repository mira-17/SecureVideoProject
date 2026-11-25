"""
(g) Histogram Analysis (steganalysis resistance)
Compares the R, G, B colour histograms of the cover and the stego video in the
frames that carry hidden data, and runs the chi-square (Westfeld-Pfitzmann) attack,
the classic statistical test for sequential LSB embedding.

- Histogram correlation close to 1 and a small chi-square distance mean the colour
  distribution barely changed (no visible "suspicious deviation"). Videos with very
  "spiky" histograms (few distinct colours) show lower correlation than natural footage.
- The test asserts that only the LSB changed: the histogram of value // 2 is identical.
- Chi-square attack p-value: close to 1 means the LSB pairs look "evened out",
  which is the statistical fingerprint of LSB embedding; close to 0 means it looks
  like a normal image. This is reported honestly for the report, not asserted.
Saves Report/results/histogram.csv and histogram.png.
"""

import math

import numpy as np
import pytest

from Tests.conftest import RESULTS_DIR, frames_used, read_file, rgb_frames
from Keys.keys import generate_key
from main import encrypt_package
from Video.embed import embed

CHANNELS = ["R", "G", "B"]


def histograms(frames):
    h = np.zeros((3, 256), dtype=np.int64)
    for frame in frames:
        for c in range(3):
            h[c] += np.bincount(frame[:, :, c].reshape(-1), minlength=256)
    return h


def chi_square_distance(h1, h2):
    """Symmetric chi-square distance between two histograms, normalised to sum 1 (0 = identical)."""
    p, q = h1 / h1.sum(), h2 / h2.sum()
    mask = (p + q) > 0
    return float(0.5 * np.sum((p[mask] - q[mask]) ** 2 / (p[mask] + q[mask])))


def chi2_survival(x, dof):
    """P(X > x) for a chi-square distribution (regularised upper incomplete gamma), no SciPy needed."""
    a, x = dof / 2.0, x / 2.0
    if x <= 0:
        return 1.0
    if x < a + 1:  # series
        term = total = 1.0 / a
        n = a
        for _ in range(1000):
            n += 1
            term *= x / n
            total += term
            if term < total * 1e-12:
                break
        return 1.0 - total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b, c, d = x + 1 - a, 1e300, 1 / (x + 1 - a)  # continued fraction
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c
        c = c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        if abs(d * c - 1) < 1e-12:
            break
    return h * math.exp(-x + a * math.log(x) - math.lgamma(a))


def chi_square_attack(hist):
    """Westfeld-Pfitzmann attack on one channel histogram. Returns the p-value of 'LSB-embedded'."""
    even, odd = hist[0::2].astype(float), hist[1::2].astype(float)
    expected = (even + odd) / 2
    mask = expected > 4  # only pairs with enough samples
    if mask.sum() < 2:
        return float("nan")
    stat = float(np.sum((even[mask] - expected[mask]) ** 2 / expected[mask]))
    return chi2_survival(stat, int(mask.sum()) - 1)


@pytest.fixture(scope="module")
def stego_large(cover, cover_info, workdir):
    """large.bin encrypted with ChaCha20 and hidden in the cover."""
    width, height, _, _ = cover_info
    key = generate_key("chacha20")
    algorithm_id, payload = encrypt_package("chacha20", read_file("large"), key)
    stego = workdir / "stego_histogram.avi"
    embed(str(cover), algorithm_id, payload, str(stego))
    used = frames_used((len(payload) + 5) * 8, width, height)
    yield stego, used
    stego.unlink(missing_ok=True)


def first_frames(path, n):
    out = []
    for i, frame in enumerate(rgb_frames(path)):
        if i >= n:
            break
        out.append(frame.copy())
    return out


def test_histogram_analysis(cover, stego_large, results, request):
    stego, used = stego_large
    # Frame 0 is completely full of hidden data: the worst case for detection.
    cover_frames = first_frames(cover, used + 1)
    stego_frames = first_frames(stego, used + 1)

    sections = {"frame 0 (fully embedded)": (cover_frames[:1], stego_frames[:1]),
                f"frame {used} (no data)": (cover_frames[used:used + 1], stego_frames[used:used + 1])}
    stored = {}
    for name, (cf, sf) in sections.items():
        hc, hs = histograms(cf), histograms(sf)
        stored[name] = (hc, hs)
        for c, channel in enumerate(CHANNELS):
            corr = float(np.corrcoef(hc[c], hs[c])[0, 1])
            results.add("histogram", frames=name, channel=channel,
                        correlation=corr,
                        chi_square_distance=chi_square_distance(hc[c], hs[c]),
                        max_bin_change_percent=float(np.max(np.abs(hc[c] - hs[c])) / hc[c].sum() * 100),
                        chi_attack_p_cover=chi_square_attack(hc[c]),
                        chi_attack_p_stego=chi_square_attack(hs[c]))
            # LSB embedding may only move a value to its neighbour (2k <-> 2k+1), so the
            # histogram of value // 2 (the 7 upper bits) must be exactly the same.
            assert np.array_equal(hc[c].reshape(128, 2).sum(1), hs[c].reshape(128, 2).sum(1)), \
                f"{channel}: pixel values changed by more than the LSB"
    request.config._histograms = stored  # for the graph below


def test_histogram_graph(request, plt):
    stored = getattr(request.config, "_histograms", None)
    if not stored:
        pytest.skip("no histogram data")
    hc, hs = stored["frame 0 (fully embedded)"]
    colours = ["tab:red", "tab:green", "tab:blue"]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6))
    for c, channel in enumerate(CHANNELS):
        axes[0, c].plot(hc[c], color="black", lw=1, label="cover")
        axes[0, c].plot(hs[c], color=colours[c], lw=1, ls="--", label="stego")
        axes[0, c].set_title(f"{channel} histogram, frame 0")
        axes[0, c].legend()
        axes[1, c].bar(range(256), hs[c] - hc[c], color=colours[c], width=1)
        axes[1, c].set_title(f"{channel}: stego minus cover (pixel count)")
        axes[1, c].set_xlabel("pixel value")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "histogram.png", dpi=150)
    plt.close(fig)
