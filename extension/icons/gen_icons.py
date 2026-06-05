"""產生像素番茄圖示(16/48/128)。純標準函式庫手寫 PNG,免裝 Pillow。

執行:python extension/icons/gen_icons.py
"""

import struct
import zlib
from pathlib import Path

# 配色(與擴充功能一致)
RED = (255, 95, 95)      # #ff5f5f 番茄身
DARK = (210, 70, 70)     # 邊緣陰影
GREEN = (135, 215, 135)  # #87d787 蒂頭


def write_png(path: Path, size: int, pixels: bytes) -> None:
    """pixels 為 size*size*4 的 RGBA bytes。"""
    def chunk(typ: bytes, data: bytes) -> bytes:
        body = typ + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # 每列前置 filter byte
        raw += pixels[y * size * 4 : (y + 1) * size * 4]
    idat = zlib.compress(bytes(raw), 9)

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def make(size: int) -> bytes:
    buf = bytearray(size * size * 4)  # 全 0 = 透明
    cx = size / 2
    cy = size * 0.60
    rx = size * 0.42
    ry = size * 0.38

    for y in range(size):
        for x in range(size):
            i = (y * size + x) * 4
            px = x + 0.5
            py = y + 0.5
            dx = (px - cx) / rx
            dy = (py - cy) / ry
            d = dx * dx + dy * dy

            # 番茄身(橢圓),邊緣一圈用深色當陰影
            if d <= 1.0:
                color = RED if d <= 0.78 else DARK
                buf[i : i + 4] = bytes((*color, 255))

            # 蒂頭:身體上方中央的小綠塊(菱形)
            stem_cy = cy - ry - size * 0.08
            sdx = abs(px - cx) / (size * 0.16)
            sdy = abs(py - stem_cy) / (size * 0.12)
            if sdx + sdy <= 1.0:
                buf[i : i + 4] = bytes((*GREEN, 255))

    return bytes(buf)


def main() -> None:
    out = Path(__file__).parent
    for size in (16, 48, 128):
        write_png(out / f"icon{size}.png", size, make(size))
        print(f"wrote icon{size}.png")


if __name__ == "__main__":
    main()
