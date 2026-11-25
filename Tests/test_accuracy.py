"""
(a) Accuracy Test
End-to-end encrypt -> embed -> extract -> decrypt with small, medium and large data,
for all 3 algorithms, using MP4, MKV and AVI cover videos.
Pass = SHA-256 of the recovered file equals SHA-256 of the original.
The stego video is always saved losslessly (FFV1 .avi), whatever the cover format.
"""

import pytest

from Tests.conftest import ALGORITHMS, TEST_FILES, ffmpeg, read_file, run_pipeline, sha256

FORMATS = ["avi", "mp4", "mkv"]


@pytest.fixture(scope="module")
def covers(cover, workdir):
    """Make an MP4 (H.264) and an MKV (FFV1) copy of the cover so all 3 formats are tested."""
    mp4 = workdir / "cover.mp4"
    mkv = workdir / "cover.mkv"
    ffmpeg("-i", cover, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-an", mp4)
    ffmpeg("-i", cover, "-c:v", "copy", "-an", mkv)
    return {"avi": cover, "mp4": mp4, "mkv": mkv}


@pytest.mark.parametrize("video_format", FORMATS)
@pytest.mark.parametrize("file_name", list(TEST_FILES))
@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_accuracy(algorithm, file_name, video_format, covers, workdir, results):
    data = read_file(file_name)
    stego = workdir / f"stego_acc_{algorithm}_{file_name}_{video_format}.avi"

    recovered, times, payload, _ = run_pipeline(algorithm, data, covers[video_format], stego)

    match = sha256(recovered) == sha256(data)
    results.add("accuracy",
                algorithm=algorithm, file=file_name, cover_format=video_format,
                size_bytes=len(data), payload_bytes=len(payload),
                sha256_original=sha256(data), sha256_recovered=sha256(recovered),
                result="PASS" if match else "FAIL", **times)
    stego.unlink(missing_ok=True)  # stego videos are big; don't keep 27 of them

    assert match, f"{algorithm} + {file_name} + {video_format}: hash mismatch"
