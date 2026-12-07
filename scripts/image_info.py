"""Read image dimensions from file headers using only the standard library."""

from __future__ import annotations

from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Start-of-frame markers: C0-CF except DHT (C4), JPG (C8) and DAC (CC).
JPEG_FRAME_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
EXIF_ORIENTATION_TAG = 0x0112
SWAPPED_ORIENTATIONS = {5, 6, 7, 8}


def image_size(path: Path) -> tuple[int, int]:
    """Return the displayed (width, height) of a JPEG, PNG or WebP file.

    JPEG EXIF orientations 5-8 swap the two values. Raises ValueError when the
    file is not one of these formats or its header is damaged.
    """
    with Path(path).open("rb") as image:
        start = image.read(12)
        if start.startswith(b"\xff\xd8"):
            image.seek(2)
            width, height = _jpeg_size(image)
        elif start.startswith(PNG_SIGNATURE):
            width, height = _png_size(start + image.read(12))
        elif start[:4] == b"RIFF" and start[8:] == b"WEBP":
            width, height = _webp_size(image.read(30))
        else:
            raise ValueError(f"{path}: not a JPEG, PNG or WebP file")
    if width <= 0 or height <= 0:
        raise ValueError(f"{path}: image has no size")
    return width, height


def _read_exactly(image, count: int) -> bytes:
    data = image.read(count)
    if len(data) != count:
        raise ValueError("file ends inside the image header")
    return data


def _jpeg_size(image) -> tuple[int, int]:
    orientation = 1
    while True:
        if _read_exactly(image, 1) != b"\xff":
            raise ValueError("broken JPEG segment")
        marker = _read_exactly(image, 1)[0]
        while marker == 0xFF:  # Fill bytes.
            marker = _read_exactly(image, 1)[0]
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:  # Standalone markers.
            continue
        if marker in {0x00, 0xD8, 0xD9, 0xDA}:
            raise ValueError("JPEG has no frame header before its image data")
        length = int.from_bytes(_read_exactly(image, 2), "big")
        if length < 2:
            raise ValueError("broken JPEG segment length")
        payload = _read_exactly(image, length - 2)
        if marker in JPEG_FRAME_MARKERS:
            if len(payload) < 5:
                raise ValueError("short JPEG frame header")
            height = int.from_bytes(payload[1:3], "big")
            width = int.from_bytes(payload[3:5], "big")
            if orientation in SWAPPED_ORIENTATIONS:
                return height, width
            return width, height
        if marker == 0xE1 and payload.startswith(b"Exif\x00\x00"):
            orientation = _exif_orientation(payload[6:])


def _exif_orientation(tiff: bytes) -> int:
    """Return the IFD0 orientation tag of a TIFF block, or 1 if it is absent or unreadable."""
    if tiff[:4] == b"II*\x00":
        order = "little"
    elif tiff[:4] == b"MM\x00*":
        order = "big"
    else:
        return 1
    offset = int.from_bytes(tiff[4:8], order)
    if offset + 2 > len(tiff):
        return 1
    count = int.from_bytes(tiff[offset:offset + 2], order)
    for entry in range(offset + 2, min(offset + 2 + count * 12, len(tiff) - 11), 12):
        tag = int.from_bytes(tiff[entry:entry + 2], order)
        kind = int.from_bytes(tiff[entry + 2:entry + 4], order)
        if tag == EXIF_ORIENTATION_TAG and kind == 3:  # SHORT
            return int.from_bytes(tiff[entry + 8:entry + 10], order)
    return 1


def _png_size(header: bytes) -> tuple[int, int]:
    # Signature, IHDR length (13) and type, then width and height.
    if len(header) < 24 or header[8:16] != b"\x00\x00\x00\x0dIHDR":
        raise ValueError("PNG does not start with an IHDR chunk")
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def _webp_size(chunk: bytes) -> tuple[int, int]:
    kind, payload = chunk[:4], chunk[8:]
    if kind == b"VP8X" and len(payload) >= 10:
        # 24-bit canvas width and height, each stored minus one.
        return int.from_bytes(payload[4:7], "little") + 1, int.from_bytes(payload[7:10], "little") + 1
    if kind == b"VP8 " and len(payload) >= 10 and payload[3:6] == b"\x9d\x01\x2a":
        # 14-bit width and height after the key frame start code; the top bits are scaling.
        return (
            int.from_bytes(payload[6:8], "little") & 0x3FFF,
            int.from_bytes(payload[8:10], "little") & 0x3FFF,
        )
    if kind == b"VP8L" and len(payload) >= 5 and payload[0] == 0x2F:
        # 14-bit width and height, each stored minus one, packed little-endian.
        bits = int.from_bytes(payload[1:5], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    raise ValueError("WebP has no readable VP8, VP8L or VP8X header")
