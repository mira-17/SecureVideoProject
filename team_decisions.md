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



## 7. Video Embedding & Stego Video Format (added Nov 22, Mira)
- Cover video: videos/lossless.avi (FFV1, 1280x720, 333 frames, 11.1 s, no audio).
  Stored as yuv420p, so embed.py converts each frame to RGB once before embedding.
- Embedding: 1 bit in the LSB of each R, G, B value, MSB first (see sections 1 and 4).
- Stego video is saved as: FFV1 codec, .avi container, pixel format bgr0 (RGB, lossless),
  same width/height and frame rate as the cover, no audio, ALL frames kept
  (frames after the payload are copied unchanged).
- The stego video is written with FFmpeg, NOT cv2.VideoWriter
  (OpenCV's writer can change the pixel format and destroy the hidden bits).
- Tested: OpenCV (cv2.VideoCapture) reads an FFV1 bgr0 video back with exact pixel values.

## 8. Reading Frames (embed + extract must match)
- OpenCV gives frames in B, G, R order -> red is index 2, not 0.
- Both embed.py and extract.py must handle the bits in R -> G -> B order.
- extract.py (Alla) uses cv2.VideoCapture and reads red, green, blue in that order.



## 9. Payload Length Rule
- The 4-byte length = everything after the 5-byte header = nonce/IV + ciphertext.
- Example: ChaCha20 + small.txt = 12 (nonce) + 4 (SECR) + 1024 (file) = 1040 bytes.

## 10. Capacity
- Capacity of lossless.avi = 1280 x 720 x 3 x 333 bits = 115,084,800 bytes,
  minus 5 header bytes = 115,084,795 bytes (~115 MB).
- embed.py checks capacity BEFORE writing and stops with an error if the data is too big.
- embed.py only accepts algorithm IDs 1, 2 or 3.
- extract.py has a safety limit of 512 MB on the payload length.
- Test files all fit easily (large.bin = 512,000 bytes, about 1.5 frames).

## 11. Phase 3 Pair Test Payload (Mira -> Alla)
- File: Test_Files/small_secr.enc (ChaCha20, algorithm ID 3, 1040 bytes   = nonce (12) + chacha20("SECR" + small.txt)
- SHA-256: 695c634163682d587a29da63623a118a271140de742beb2aa8e321a5259c05d5 (hash updates every time you run it)
- Key saved in Test_Files/small_secr.key (do not commit .key files to GitHub).
- Pass condition: SHA-256 of Alla's extracted payload == the hash above.

## 12. Notes for Testing (Phase 5)
- Visual Quality Test (PSNR/SSIM/BER): compare the RGB-converted cover with the stego
  video, not the original yuv420p file; otherwise, the colour conversion rounding
  is counted as embedding damage.
- Lossy compression (e.g. normal MP4) destroys LSB data. This is expected and is a
  result for the Degradation Test, not a bug.
- Accuracy Test with MP4/MKV/AVI: the cover can come in any format; it is converted,
  embedded, and the stego video is always saved losslessly (FFV1 .avi)

## 13. embed.py Interface & Output (Phase 3)
- Function: embed(cover_path, algorithm_id, payload, output_path)
 cover_path: videos/lossless.avi
algorithm_id: 1, 2, or 3
payload: bytes (nonce/IV + ciphertext); header is built inside embed.py
 output_path: videos/stego.avi
- extract.py (Alla): extract_data(video_path, output_path) -> (algorithm_id, payload)
- main.py (Phase 4) will call embed() after encrypting and extract_data() before decrypting.
- Stego videos are gitignored and shared through the Drive "videos" folder, like lossless.avi.


embeded data:  1. algorithm ID 3
               2. length 1040
               3. SHA-256 hash = 695c634163682d587a29da63623a118a271140de742beb2aa8e321a5259c05d5 
               4. stego.avi uploaded on drive