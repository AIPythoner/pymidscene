"""Midscene Connect multipart JPEG framing."""

from collections.abc import AsyncIterator
from email.message import Message

BOUNDARY = "midscene-frame"
CONTENT_TYPE = f"multipart/x-mixed-replace; boundary={BOUNDARY}"
MAX_FRAME_BYTES = 16 * 1024 * 1024


def validate_jpeg(frame: bytes) -> None:
    if (
        not isinstance(frame, bytes)
        or not 4 <= len(frame) <= MAX_FRAME_BYTES
        or not frame.startswith(b"\xff\xd8")
        or not frame.endswith(b"\xff\xd9")
    ):
        raise ValueError("Expected a JPEG preview frame of at most 16 MiB")


def encode_frame(frame: bytes) -> bytes:
    validate_jpeg(frame)
    header = f"--{BOUNDARY}\r\nContent-Type: image/jpeg\r\nContent-Length: {len(frame)}\r\n\r\n"
    return header.encode("ascii") + frame + b"\r\n"


async def read_frames(content_type: str, chunks: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    message = Message()
    message["Content-Type"] = content_type
    boundary = message.get_boundary()
    if message.get_content_type() != "multipart/x-mixed-replace" or not boundary:
        raise ValueError("Expected a Connect MJPEG response")
    marker = b"--" + boundary.encode("ascii")
    buffer = bytearray()
    length = None
    async for chunk in chunks:
        buffer.extend(chunk)
        while buffer:
            if length is None:
                if buffer.startswith(marker + b"--"):
                    return
                header_end = buffer.find(b"\r\n\r\n")
                if header_end == -1:
                    if len(buffer) > 8192:
                        raise ValueError("Connect preview headers exceed 8192 bytes")
                    break
                marker_line, *fields = bytes(buffer[:header_end]).split(b"\r\n")
                headers = dict(
                    (key.lower(), value.strip())
                    for key, sep, value in (field.partition(b":") for field in fields)
                    if sep
                )
                size = headers.get(b"content-length", b"")
                if (
                    marker_line != marker
                    or headers.get(b"content-type", b"").lower() != b"image/jpeg"
                    or not size.isdigit()
                ):
                    raise ValueError("Invalid Connect preview frame headers")
                length = int(size)
                if not 4 <= length <= MAX_FRAME_BYTES:
                    raise ValueError("Invalid Connect preview frame length")
                del buffer[: header_end + 4]
            if len(buffer) < length + 2:
                break
            frame = bytes(buffer[:length])
            validate_jpeg(frame)
            if buffer[length : length + 2] != b"\r\n":
                raise ValueError("Invalid Connect preview frame delimiter")
            del buffer[: length + 2]
            length = None
            yield frame
    raise ValueError("Connect preview ended without a closing boundary")
