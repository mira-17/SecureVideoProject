"""
(e) Visual Quality Test
Measures the difference between the original (cover) video and the stego video:
PSNR, SSIM, Bit Error Rate (BER), and encryption/embedding/extraction times.

As agreed in team_decisions.md section 12, the cover is compared after the same
yuv420p -> RGB conversion embed.py does, so colour-conversion rounding is not
counted as embedding damage.
Saves Report/results/quality.csv.
"""

import pytest

from Tests.conftest import (ALGORITHMS, TEST_FILES, bit_error_rate, compare_videos,
                            expected_bits, frames_used, lsb_bits, read_file, run_pipeline)

MIN_PSNR_DB = 40.0   # above ~40 dB the change is invisible to the eye
MIN_SSIM = 0.95      # 1.0 = identical structure (LSB noise lowers SSIM a little in flat areas)


@pytest.mark.parametrize("file_name", list(TEST_FILES))
@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_visual_quality(algorithm, file_name, cover, cover_info, workdir, results):
    width, height, _, frame_count = cover_info
    data = read_file(file_name)
    stego = workdir / f"stego_quality_{algorithm}_{file_name}.avi"

    recovered, times, payload, algorithm_id = run_pipeline(algorithm, data, cover, stego)

    sent = expected_bits(algorithm_id, payload)
    received = lsb_bits(stego, len(sent))
    ber = bit_error_rate(sent, received)

    used = frames_used(len(sent), width, height)
    metrics = compare_videos(cover, stego, ssim_frames=used)
    stego.unlink(missing_ok=True)

    results.add("quality", algorithm=algorithm, file=file_name, payload_bytes=len(payload),
                frames_with_data=used, total_frames=frame_count,
                **metrics, ber=ber, **times)

    assert recovered == data
    assert ber == 0.0, f"BER should be 0 for a lossless stego video, got {ber}"
    assert metrics["psnr_data_frames_db"] > MIN_PSNR_DB
    assert metrics["ssim_data_frames"] > MIN_SSIM
