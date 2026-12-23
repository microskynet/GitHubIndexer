"""生成纯 Python 绘制的应用图标（无需第三方图像库）：
- icon.ico  : Windows (64x64 PNG-in-ICO)
- icon.icns : macOS 标准图标（含 16/32/64/128/256/512/1024 像素条目）
- icon.png  : Linux / 桌面环境通用图标 (512x512)
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

BASE = 64


def _rounded_rect(x: float, y: float, size: int, r: float | None = None) -> bool:
    r = (12 * size / BASE) if r is None else r
    if x < 0 or y < 0 or x >= size or y >= size:
        return False
    cx = min(max(x, r), size - 1 - r)
    cy = min(max(y, r), size - 1 - r)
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


def _png_bytes(size: int) -> bytes:
    scale = size / BASE
    r = 12 * scale
    cx, cy = 32 * scale, 30 * scale
    outer, inner = 19 * scale, 8.2 * scale
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # filter type 0
        for x in range(size):
            px, py = x + 0.5, y + 0.5
            if not _rounded_rect(px, py, size, r):
                raw.extend((0, 0, 0, 0))
                continue
            t = (x + y) / (2 * size)
            red = int(37 + 20 * t)
            green = int(99 + 45 * t)
            blue = int(235 + 10 * t)
            if _star(px, py, cx, cy, outer, inner):
                red, green, blue = 255, 255, 255
            raw.extend((red, green, blue, 255))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def _ico_bytes(png: bytes, size: int) -> bytes:
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png), 22)
    return header + entry + png


def _icns_bytes() -> bytes:
    """Apple Icon Image 格式：PNG 编码的多分辨率条目（macOS 10.7+）。"""
    entries: list[tuple[bytes, int]] = [
        (b"icp4", 16),    # 16x16
        (b"icp5", 32),    # 32x32
        (b"icp6", 64),    # 64x64
        (b"ic07", 128),   # 128x128
        (b"ic08", 256),   # 256x256
        (b"ic09", 512),   # 512x512
        (b"ic10", 1024),  # 512x512 @2x (Retina)
        (b"ic11", 64),    # 32x32 @2x
        (b"ic12", 32),    # 32x32 (Retina)
        (b"ic13", 16),    # 16x16 (Retina)
        (b"ic14", 32),    # 16x16 @2x
    ]
    body = bytearray()
    cache: dict[int, bytes] = {}
    for tag, size in entries:
        if size not in cache:
            cache[size] = _png_bytes(size)
        png = cache[size]
        body.extend(tag)
        body.extend(struct.pack(">I", len(png) + 8))
        body.extend(png)
    return b"icns" + struct.pack(">I", len(body) + 8) + bytes(body)


def main() -> None:
    here = Path(__file__).resolve().parent
    ico = here / "icon.ico"
    icns = here / "icon.icns"
    png = here / "icon.png"
    ico.write_bytes(_ico_bytes(_png_bytes(64), 64))
    icns.write_bytes(_icns_bytes())
    png.write_bytes(_png_bytes(512))
    print("wrote", ico, icns, png, sep="\n")


if __name__ == "__main__":
    main()
