# Secure Video Share System

This tool hides a file inside a video. It first encrypts the file with RC4, DES or ChaCha20, then writes the encrypted bytes into the least significant bits of the video's pixels (LSB steganography). The result is a video that looks the same as the original, and only someone with the right key can get the file back out.

It is a team project for the COM0430 Cryptography course at Istanbul Kültür University, made by Mira Zahra, Yomna and Alla.

## How it works

1. The file is encrypted with the chosen algorithm. The three ciphers are written in Python in `Crypto/`, without a crypto library.
2. The program adds a 5-byte header: one byte for the algorithm and four bytes for the payload length. ChaCha20 and DES also store their nonce or IV.
3. Each bit goes into the lowest bit of one R, G or B value. The program moves through the video frame by frame, row by row, left to right.
4. The stego video is saved as a lossless FFV1 `.avi` file, so the hidden bits survive.

To check the key, the program adds the 4 bytes `SECR` to the plaintext before encrypting. If they are missing after decryption, it stops with "Incorrect key or corrupted data".

| Algorithm | Key size | Nonce / IV |
| --- | --- | --- |
| RC4 | 16 bytes | none |
| DES | 8 bytes | 8 bytes |
| ChaCha20 | 32 bytes | 12 bytes |

## Results

The tests in `Tests/` measure accuracy, capacity, speed, video quality, histogram changes, bit-flip damage and wrong-key handling. The numbers and charts are in `Report/results/`.

![Performance](Report/results/performance.png)

## Project structure

- `Crypto/` has the RC4, DES and ChaCha20 code
- `Keys/` makes and stores the keys
- `Video/` has `embed.py` and `extract.py`
- `Tests/` has the pytest tests that produce the report results
- `Test_Files/` has the small, medium and large sample files
- `main.py` has the menu program
- `team_decisions.md` has the data format the team agreed on

## Running it

You need Python 3, FFmpeg on your PATH and a lossless cover video at `Videos/lossless.avi`.

```
pip install -r requirement.txt
python main.py
```

The menu lets you hide one of the sample files with the algorithm you pick, or recover a file from `Videos/stego.avi`.

To run the tests:

```
pytest Tests
```

## My part

I wrote `main.py`, prepared the lossless cover video, defined how the stego video is stored, and wrote the ChaCha20 (RFC 8439), integration and end-to-end tests.
