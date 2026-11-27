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

import subprocess
import json
import numpy as np
import struct
import time

"""Ask ffprobe for the video's width, height, frame rate &frame count"""
def get_video_info(video_path):
   command= [ "ffprobe", 
             "-v","error", 
             "-select_streams", "v:0",
             "-show_entries","stream=width,height,r_frame_rate,nb_frames",
             "-of", "json",
             video_path, ]
   result = subprocess.run(command,
                          capture_output = True,
                          text = True,
                          check = True)
   data = json.loads(result.stdout)
   info = data["streams"][0]

   width = int(info["width"])
   height = int(info["height"])
   frame_rate = info["r_frame_rate"]
   # MKV (and some other containers) do not store the frame count,
   # so ffprobe returns no nb_frames. In that case count the frames.
   frame_count = info.get("nb_frames")
   if frame_count in (None, "", "N/A"):
       frame_count = count_frames(video_path)
   frame_count = int(frame_count)

   return width, height, frame_rate, frame_count


"""Count the frames by decoding the video (used when the container has no frame count)"""
def count_frames(video_path):
   command = ["ffprobe",
              "-v", "error",
              "-select_streams", "v:0",
              "-count_frames",
              "-show_entries", "stream=nb_read_frames",
              "-of", "json",
              video_path, ]
   result = subprocess.run(command,
                           capture_output = True,
                           text = True,
                           check = True)
   return int(json.loads(result.stdout)["streams"][0]["nb_read_frames"])



"""Give the video's frames one by one , each as an RGB array (height, width,3)"""
def read_frames(video_path, width, height):
    frame_size = width * height * 3
    command = ["ffmpeg",
               "-v", "error",
               "-i", video_path,
               "-f", "rawvideo",
               "-pix_fmt","rgb24",
               "-", ]

    process = subprocess.Popen( command,
                                stdout=subprocess.PIPE, )

    while True:
        raw = process.stdout.read(frame_size)
        if len(raw) < frame_size:
           break
        frame = np.frombuffer(raw, dtype=np.uint8)
        frame =frame.reshape((height, width,3))
        yield frame.copy()

    process.stdout.close()
    process.wait()


""" Build header + Payload and turn into a row of bits (MSB first) """
def build_bits(algorithm_id, payload):
    if algorithm_id not in (1,2,3):
        raise ValueError("algorithm_id must be 1, 2, or 3")
    header = bytes([algorithm_id])
    header += struct.pack (">I", len(payload))

    data = header + payload

    data_array = np.frombuffer(data, dtype=np.uint8)
    bits = np.unpackbits(data_array)

    return bits


"""Stops with an error if the video doesn't have room for all the bits"""
def check_capacity(width, height, frame_count, number_of_bits):
    capacity_bits = width * height * 3 * frame_count 
     
    if number_of_bits > capacity_bits:
        raise ValueError(f"Payload too large: needs {number_of_bits} bits, "
                         f"but the video only has room for {capacity_bits} bits")

    return capacity_bits


"""Write bits[position:...] into the LSBs of this frame, return the new position"""
def embed_bits_in_frame(frame, bits, position):
    flat = frame.reshape(-1)

    remaining = len(bits) - position
    n = min(len(flat), remaining)

    if n > 0: 
        chunk = bits[position:position + n]
        flat[:n] = (flat[:n] & 0xFE) | chunk

    return position + n


"""Start an FFmpeg process that saves the frames we send it as FFV1 (bgr0), no audio."""
def open_writer(output_path, width, height, frame_rate):
    command =["ffmpeg", 
              "-v", "error",
              "-y",
              "-f", "rawvideo",
              "-pix_fmt", "rgb24",
              "-s", f"{width}x{height}",
              "-r", frame_rate,
              "-i", "-",
              "-c:v", "ffv1",
              "-pix_fmt","bgr0",
              "-an", output_path ]
    return subprocess.Popen(command, stdin=subprocess.PIPE)


"""Hide payload (with its 5-byte header) in cover_path and save the result to output_path."""
def embed(cover_path,algorithm_id, payload, output_path):
    width, height, frame_rate, frame_count = get_video_info(cover_path)
    bits = build_bits(algorithm_id, payload)
    check_capacity(width, height, frame_count, len(bits))

    writer = open_writer(output_path, width, height, frame_rate)
    position = 0

    for frame in read_frames(cover_path, width, height):
        position = embed_bits_in_frame(frame, bits, position)
        writer.stdin.write(frame.tobytes())
    writer.stdin.close()
    if writer.wait() !=0:
        raise RuntimeError("FFmpeg failed while saving the stego video")

    if position < len(bits):
        raise  RuntimeError("Not all bits were embedded")

    return output_path


if __name__ == "__main__":
    with open("Test_Files/small_secr.enc", "rb") as f: payload = f.read()

    start = time.time()
    embed("videos/lossless.avi", 3, payload, "videos/stego.avi")
    seconds= time.time() - start

    print("Done! Sved videos/stego.avi")
    print("Payload: ", len(payload), "bytes, algorithm ID 3")
    print(f"Embedding time: {seconds: .1f} seconds")