"""Entrypoint for Cutest Kitten Picture Showdown."""

from pathlib import Path
import os
import struct

MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024


def inspect_image(data: bytes) -> tuple[str, int, int]:
    """Validate PNG or JPEG payload and return (format, width, height)."""
    if len(data) == 0 or len(data) > MAX_BYTES:
        raise ValueError(f"Image size {len(data)} bytes exceeds 1..{MAX_BYTES} limit")

    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24 and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        return "PNG", width, height

    if data.startswith(b"\xff\xd8"):
        idx = 2
        while idx + 4 <= len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            if marker in (0xD8, 0xD9, 0x00) or 0xD0 <= marker <= 0xD7:
                idx += 2
                continue
            seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2) and idx + 9 <= len(data):
                height, width = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return "JPEG", width, height
            idx += 2 + seg_len

    raise ValueError("Asset must be a valid PNG or JPEG image")


def main() -> None:
    os.umask(0o022)
    repo_root = Path(__file__).resolve().parent
    asset_path = repo_root / "assets" / "kitten.jpg"
    payload = asset_path.read_bytes()

    fmt, width, height = inspect_image(payload)
    if width <= 0 or height <= 0 or width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(f"Image dimensions {width}x{height} exceed {MAX_DIMENSION}x{MAX_DIMENSION}")

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(output_dir, 0o755)
    except PermissionError:
        pass

    output_path = output_dir / "entry.png"
    output_path.write_bytes(payload)
    os.chmod(output_path, 0o644)
    print(f"Wrote {fmt} {width}x{height} ({len(payload)} bytes) to {output_path}")


if __name__ == "__main__":
    main()
