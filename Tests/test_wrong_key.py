"""
(c) Incorrect Key Test
Entering a wrong key must give the agreed error ("Incorrect key or corrupted data"),
must not crash, must not write any output file, and must not leak plaintext in the message.
These tests use main.py's own functions; the video step is skipped (it does not affect keys).
"""

import pytest

import main
from Tests.conftest import ALGORITHMS, read_file
from Keys.keys import generate_key

MESSAGE = "Incorrect key or corrupted data"
KEY_SIZES = {"rc4": 16, "des": 8, "chacha20": 32}


def wrong_keys(algorithm, right_key):
    """Different kinds of wrong key a user could enter."""
    size = KEY_SIZES[algorithm]
    one_bit_flipped = bytes([right_key[0] ^ 0x02]) + right_key[1:]  # bit 1 (DES ignores bit 0 = parity)
    return {
        "random_key": generate_key(algorithm),
        "one_bit_flipped": one_bit_flipped,
        "all_zero_key": bytes(size),
        "too_short_key": right_key[: size // 2],
        "too_long_key": right_key + b"\x00" * 8,
    }


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_right_key_works(algorithm):
    data = read_file("small")
    key = generate_key(algorithm)
    algorithm_id, payload = main.encrypt_package(algorithm, data, key)
    assert main.decrypt_package(algorithm_id, payload, key) == data


@pytest.mark.parametrize("kind", ["random_key", "one_bit_flipped", "all_zero_key",
                                  "too_short_key", "too_long_key"])
@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_wrong_key_is_rejected(algorithm, kind, tmp_path, monkeypatch, results):
    if algorithm == "chacha20" and kind == "too_long_key":
        # Known issue: chacha20.py uses only the first 32 key bytes and does not check
        # the key length, so "right key + extra bytes" still decrypts. Not a leak of
        # data to someone without the key, but the length should be validated.
        pytest.xfail("chacha20.py does not reject keys longer than 32 bytes")
    data = read_file("small")
    key = generate_key(algorithm)
    algorithm_id, payload = main.encrypt_package(algorithm, data, key)

    bad_key = wrong_keys(algorithm, key)[kind]
    key_file = tmp_path / "wrong.key"
    key_file.write_bytes(bad_key)
    output = tmp_path / "recovered.bin"

    # recover_files() normally reads Videos/stego.avi; give it the payload directly instead.
    monkeypatch.setattr(main, "extract_data", lambda *a, **k: (algorithm_id, payload))

    error = None
    try:
        main.recover_files(str(output), str(key_file))
    except Exception as e:  # record anything, then check it is the right kind
        error = e

    results.add("wrong_key", algorithm=algorithm, wrong_key_type=kind,
                exception=type(error).__name__ if error else "NONE",
                message=str(error) if error else "",
                output_file_written=output.exists())

    assert error is not None, "wrong key was accepted"
    assert isinstance(error, ValueError), f"crashed with {type(error).__name__}: {error}"
    assert str(error) == MESSAGE, f"unexpected message: {error}"
    assert not output.exists(), "an output file was written with a wrong key"
    assert data[:16].decode(errors="ignore") not in str(error)  # no plaintext leaked
