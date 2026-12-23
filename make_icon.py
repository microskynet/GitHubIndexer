"""生成纯 Python 绘制的 64x64 应用图标 icon.ico（无需第三方图像库）。"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

SIZE = 64


def _rounded_rect(x: float, y: float, r: float = 12) -> bool:
    if x < 0 or y < 0 or x >= SIZE or y >= SIZE:
        return False
    cx = min(max(x, r), SIZE - 1 - r)
    cy = min(max(y, r), SIZE - 1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _star(x: float, y: float, cx: float, cy: float, outer: float, inner: float) -> bool:
    dx, dy = x - cx, y - cy
    dist = math.hypot(dx, dy)
    if dist > outer:
        return False
    if dist < inner:
        return True
    angle = (math.atan2(dy, dx) + math.pi / 2) % (2 * math.pi)
    sector = 2 * math.pi / 10
    k = int(angle / sector)
    local = angle - k * sector
    # 相邻外顶点与内顶点连线，按扇区内角度插值判断
    radius_at = outer if k % 2 == 0 else inner
    next_radius = inner if k % 2 == 0 else outer
    t = local / sector
    edge = radius_at + (next_radius - radius_at) * t
    return dist <= edge


def _png_bytes() -> bytes:
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # filter type 0
        for x in range(SIZE):
            if not _rounded_rect(x + 0.5, y + 0.5):
                raw.extend((0, 0, 0, 0))
                continue
            t = (x + y) / (2 * SIZE)
            r = int(37 + 20 * t)
            g = int(99 + 45 * t)
            b = int(235 + 10 * t)
            if _star(x + 0.5, y + 0.5, 32, 30, 19, 8.2):
                r, g, b = 255, 255, 255
            raw.extend((r, g, b, 255))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def main() -> None:
    png = _png_bytes()
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", SIZE, SIZE, 0, 0, 1, 32, len(png), 22)
    out = Path(__file__).with_name("icon.ico")
    out.write_bytes(header + entry + png)
    print("wrote", out)


if __name__ == "__main__":
    main()
