Team Decisions (Locked Nov 14)
DO NOT CHANGE THESE WITHOUT TEAM AGREEMENT.

## 1. Data Format (5-byte header)
- Byte 1: Algorithm ID (1 = RC4, 2 = DES, 3 = ChaCha20)
- Bytes 2-5: Payload length (big-endian unsigned 32-bit, use struct.pack('>I', n))
- Then: nonce/IV (0 bytes RC4, 8 bytes DES, 12 bytes ChaCha20)
- Then: ciphertext

## 2. Wrong-Key Detection
- Prepend the 4 bytes "SECR" to the plaintext before encryption.
- After decryption, verify the first 4 bytes are "SECR".
- If not: raise ValueError("Incorrect key or corrupted data")

## 3. Key sizes
- RC4: 16 bytes (128-bit)
- DES: 8 bytes (56-bit + parity)
- ChaCha20: 32 bytes (256-bit)

## 4. Pixel traversal order
- Frame by frame, row by row, left to right.
- In each pixel: R -> G -> B, one bit each.
- When a frame runs out, move to the next frame.

## 5. Shared test files
- test_files/small.txt (1 KB)
- test_files/medium.txt (50 KB)
- test_files/large.bin (500 KB)
- *Yomna will add the SHA-256 hashes here after creating them.*

## 6. Ownership
- main.py writer: Mira
- Report merger: Yomna
- Video conversion + lossless AVI owner: Mira


hashes-phase1-yomna

small.txt.txt: 2FB0355C02D601B9E549106A0A49D230F58CEB97F980A88B4819992F384A34D0

medium.txt.txt: C1BBCAF0B50773A2A0CC7C88E68CC0B417744B33EC459C83F9AAE20A68B78DA7

large.bin: A5611C3D9B730A594E59A4106B75CD35EADA6C24C97D21F51127C8D495F5795C
