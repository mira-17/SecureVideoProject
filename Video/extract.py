import argparse
from pathlib import Path
import hashlib                      
import cv2

HEADER_SIZE = 5
DEFAULT_MAX_PAYLOAD_BYTES = 512 * 1024 * 1024 


class ExtractionError(Exception):
    """Raised when hidden data cannot be extracted from the video."""
    pass
def iter_channel_lsb_bits(video_path):
    """Yield channel LSBs in frame, row, pixel, R-G-B order."""
    video = cv2.VideoCapture(str(video_path))

    if not video.isOpened():
        raise ExtractionError(f"Could not open video: {video_path}")

    frame_number = 0

    try:
        while True:
            success, frame = video.read()
            if not success:
                break

            if frame is None or len(frame.shape) != 3 or frame.shape[2] != 3:
                raise ExtractionError(
                    f"Frame {frame_number} is not a valid 3-channel colour frame."
                )

            height, width, _ = frame.shape

            # OpenCV stores each pixel as B, G, R. Read R, G, B as agreed.
            for row in range(height):
                for column in range(width):
                    blue, green, red = frame[row, column]
                    yield int(red) & 1
                    yield int(green) & 1
                    yield int(blue) & 1

            frame_number += 1

    finally:
        video.release()

    if frame_number == 0:
        raise ExtractionError("The video contains no readable frames.")


def read_exact_bytes(bit_iterator, number_of_bytes, description):
    """Rebuild bytes from bits, reading each byte MSB first."""
    result = bytearray()

    for _ in range(number_of_bytes):
        byte_value = 0
        for _ in range(8):
            try:
                bit = next(bit_iterator)
            except StopIteration:
                raise ExtractionError(
                    f"Video ended before the {description} was fully extracted."
                )
            byte_value = (byte_value << 1) | bit
        result.append(byte_value)

    return bytes(result)


def extract_data(video_path, output_path=None,
                 max_payload_bytes=DEFAULT_MAX_PAYLOAD_BYTES):
    """Return (algorithm_id, payload_bytes), and optionally save the payload."""
    if max_payload_bytes < 0:
        raise ValueError("max_payload_bytes must be zero or greater")

    bits = iter_channel_lsb_bits(video_path)

    # Header: 1 byte algorithm ID + 4 bytes payload length (big-endian).
    header = read_exact_bytes(bits, HEADER_SIZE, "5-byte header")
    algorithm_id = header[0]
    payload_length = int.from_bytes(header[1:5], byteorder="big")

    if payload_length > max_payload_bytes:
        raise ExtractionError(
            f"Payload length ({payload_length} bytes) exceeds the safety limit "
            f"({max_payload_bytes} bytes). Check the video and header format."
        )

    payload = read_exact_bytes(bits, payload_length, "payload")

    if output_path is not None:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_bytes(payload)

    return algorithm_id, payload


def main():
    parser = argparse.ArgumentParser(
        description="Extract hidden encrypted bytes from an LSB-encoded video."
    )
    parser.add_argument("video", help="Path to the video containing hidden data")
    parser.add_argument(
        "-o", "--output",
        default="test_files/extracted_payload.bin",
        help="Output file for the extracted payload"
    )
    args = parser.parse_args()

    try:
        algorithm_id, payload = extract_data(args.video, args.output)
    except (ExtractionError, OSError, ValueError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    digest = hashlib.sha256(payload).hexdigest()
    print("Extraction successful!")
    print(f"Algorithm ID: {algorithm_id}")
    print(f"Extracted payload size: {len(payload)} bytes")
    print(f"Saved to: {args.output}")


if __name__ == "__main__":
    main()