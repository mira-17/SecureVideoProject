"""
video/embed.py - LSB embedding for the Secure Video Share System (COM0430)
Owner: Mira

Hides [algo_id (1 byte) + payload length (4 bytes) + payload] in the
LSBs of the video's R, G, B values, then saves the video losslessly.
"""

# ---- PLAN ----
# 1. Read the video's info (width, height, frame rate) with ffprobe
# 2. Read the frames from the video as RGB (FFmpeg, rgb24)
# 3. Build header = algo_id (1 byte) + struct.pack('>I', len(payload))
# 4. data = header + payload -> turn into bits, MSB first
# 5. Check capacity: width * height * 3 * frames >= number of bits
# 6. Put each bit in the LSB of R, G, B (frame by frame, row by row, left to right, R -> G -> B)
# 7. Save every frame (changed or not) as FFV1, pixel format bgr0, no audio