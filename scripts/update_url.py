#!/usr/bin/env python3
"""Update the public URL in index.html and regenerate assets/qr-code.png.

This script intentionally has no third-party dependencies. It generates a
Version 5, error-correction level L QR code, which is enough for typical
GitHub Pages, Netlify, Vercel, or university URLs up to 106 UTF-8 bytes.
"""

from __future__ import annotations

import html
import re
import struct
import sys
import zlib
from pathlib import Path


PLACEHOLDER_URL = "https://example.com/strasbourg-s3-presentation/"
VERSION = 5
SIZE = 17 + VERSION * 4
DATA_CODEWORDS = 108
ECC_CODEWORDS = 26
ECC_FORMAT_BITS_LOW = 1


def append_bits(bits: list[int], value: int, length: int) -> None:
    for i in range(length - 1, -1, -1):
        bits.append((value >> i) & 1)


def make_data_codewords(text: str) -> list[int]:
    data = text.encode("utf-8")
    if len(data) > 106:
        raise ValueError(
            "This QR generator supports URLs up to 106 UTF-8 bytes. "
            "Use a shorter public URL or a short-link service."
        )

    bits: list[int] = []
    append_bits(bits, 0b0100, 4)  # Byte mode.
    append_bits(bits, len(data), 8)
    for byte in data:
        append_bits(bits, byte, 8)

    capacity = DATA_CODEWORDS * 8
    append_bits(bits, 0, min(4, capacity - len(bits)))
    while len(bits) % 8:
        bits.append(0)

    codewords = []
    for i in range(0, len(bits), 8):
        value = 0
        for bit in bits[i : i + 8]:
            value = (value << 1) | bit
        codewords.append(value)

    pad = [0xEC, 0x11]
    while len(codewords) < DATA_CODEWORDS:
        codewords.append(pad[len(codewords) % 2])
    return codewords


def gf_multiply(x: int, y: int) -> int:
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def reed_solomon_divisor(degree: int) -> list[int]:
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = gf_multiply(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = gf_multiply(root, 0x02)
    return result


def reed_solomon_remainder(data: list[int], divisor: list[int]) -> list[int]:
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for i, value in enumerate(divisor):
            result[i] ^= gf_multiply(value, factor)
    return result


def format_bits(mask: int) -> int:
    data = (ECC_FORMAT_BITS_LOW << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def empty_matrix() -> tuple[list[list[bool]], list[list[bool]]]:
    return [[False] * SIZE for _ in range(SIZE)], [[False] * SIZE for _ in range(SIZE)]


def draw_function(module: list[list[bool]], function: list[list[bool]], x: int, y: int, value: bool) -> None:
    module[y][x] = value
    function[y][x] = True


def draw_finder(module: list[list[bool]], function: list[list[bool]], cx: int, cy: int) -> None:
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            x = cx + dx
            y = cy + dy
            if 0 <= x < SIZE and 0 <= y < SIZE:
                dist = max(abs(dx), abs(dy))
                draw_function(module, function, x, y, dist != 2 and dist != 4)


def draw_alignment(module: list[list[bool]], function: list[list[bool]], cx: int, cy: int) -> None:
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            draw_function(module, function, cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)


def draw_format(module: list[list[bool]], function: list[list[bool]], mask: int) -> None:
    bits = format_bits(mask)
    for i in range(0, 6):
        draw_function(module, function, 8, i, ((bits >> i) & 1) != 0)
    draw_function(module, function, 8, 7, ((bits >> 6) & 1) != 0)
    draw_function(module, function, 8, 8, ((bits >> 7) & 1) != 0)
    draw_function(module, function, 7, 8, ((bits >> 8) & 1) != 0)
    for i in range(9, 15):
        draw_function(module, function, 14 - i, 8, ((bits >> i) & 1) != 0)

    for i in range(0, 8):
        draw_function(module, function, SIZE - 1 - i, 8, ((bits >> i) & 1) != 0)
    for i in range(8, 15):
        draw_function(module, function, 8, SIZE - 15 + i, ((bits >> i) & 1) != 0)
    draw_function(module, function, 8, SIZE - 8, True)


def draw_function_patterns(module: list[list[bool]], function: list[list[bool]]) -> None:
    draw_finder(module, function, 3, 3)
    draw_finder(module, function, SIZE - 4, 3)
    draw_finder(module, function, 3, SIZE - 4)

    for i in range(8, SIZE - 8):
        value = i % 2 == 0
        draw_function(module, function, 6, i, value)
        draw_function(module, function, i, 6, value)

    draw_alignment(module, function, 30, 30)
    draw_format(module, function, 0)


def mask_condition(mask: int, x: int, y: int) -> bool:
    if mask == 0:
        return (x + y) % 2 == 0
    if mask == 1:
        return y % 2 == 0
    if mask == 2:
        return x % 3 == 0
    if mask == 3:
        return (x + y) % 3 == 0
    if mask == 4:
        return (x // 3 + y // 2) % 2 == 0
    if mask == 5:
        return (x * y) % 2 + (x * y) % 3 == 0
    if mask == 6:
        return ((x * y) % 2 + (x * y) % 3) % 2 == 0
    return ((x + y) % 2 + (x * y) % 3) % 2 == 0


def place_data(base_module: list[list[bool]], function: list[list[bool]], codewords: list[int], mask: int) -> list[list[bool]]:
    module = [row[:] for row in base_module]
    bits = [((byte >> i) & 1) != 0 for byte in codewords for i in range(7, -1, -1)]
    bit_index = 0
    right = SIZE - 1
    upward = True

    while right >= 1:
        if right == 6:
            right -= 1
        for vert in range(SIZE):
            y = SIZE - 1 - vert if upward else vert
            for x in (right, right - 1):
                if not function[y][x]:
                    value = bits[bit_index] if bit_index < len(bits) else False
                    if mask_condition(mask, x, y):
                        value = not value
                    module[y][x] = value
                    bit_index += 1
        upward = not upward
        right -= 2

    draw_format(module, function, mask)
    return module


def penalty_score(module: list[list[bool]]) -> int:
    penalty = 0

    for rows in (module, [list(col) for col in zip(*module)]):
        for row in rows:
            run_color = row[0]
            run_len = 1
            for color in row[1:] + [not row[-1]]:
                if color == run_color:
                    run_len += 1
                else:
                    if run_len >= 5:
                        penalty += run_len - 2
                    run_color = color
                    run_len = 1

    for y in range(SIZE - 1):
        for x in range(SIZE - 1):
            color = module[y][x]
            if module[y][x + 1] == color and module[y + 1][x] == color and module[y + 1][x + 1] == color:
                penalty += 3

    finder = [True, False, True, True, True, False, True]
    for rows in (module, [list(col) for col in zip(*module)]):
        for row in rows:
            for i in range(SIZE - 6):
                if row[i : i + 7] == finder:
                    before = i >= 4 and not any(row[i - 4 : i])
                    after = i + 11 <= SIZE and not any(row[i + 7 : i + 11])
                    if before or after:
                        penalty += 40

    dark = sum(1 for row in module for value in row if value)
    total = SIZE * SIZE
    penalty += (abs(dark * 20 - total * 10) // total) * 10
    return penalty


def make_qr_matrix(text: str) -> list[list[bool]]:
    data = make_data_codewords(text)
    codewords = data + reed_solomon_remainder(data, reed_solomon_divisor(ECC_CODEWORDS))

    base_module, function = empty_matrix()
    draw_function_patterns(base_module, function)

    best_mask = 0
    best_matrix = None
    best_penalty = 10**9
    for mask in range(8):
        trial_function = [row[:] for row in function]
        matrix = place_data(base_module, trial_function, codewords, mask)
        score = penalty_score(matrix)
        if score < best_penalty:
            best_mask = mask
            best_matrix = matrix
            best_penalty = score

    final_function = [row[:] for row in function]
    return place_data(base_module, final_function, codewords, best_mask)


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path: Path, matrix: list[list[bool]], scale: int = 10, border: int = 4) -> None:
    module_count = len(matrix)
    pixel_count = (module_count + border * 2) * scale
    raw = bytearray()

    for y in range(pixel_count):
        raw.append(0)
        my = y // scale - border
        for x in range(pixel_count):
            mx = x // scale - border
            dark = 0 <= mx < module_count and 0 <= my < module_count and matrix[my][mx]
            raw.extend((23, 32, 38) if dark else (255, 255, 255))

    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", struct.pack(">IIBBBBB", pixel_count, pixel_count, 8, 2, 0, 0, 0))
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += png_chunk(b"IEND", b"")

    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_bytes(png)
    tmp_path.replace(path)


def update_index(root: Path, url: str) -> None:
    index_path = root / "index.html"
    text = index_path.read_text(encoding="utf-8")
    escaped = html.escape(url, quote=True)

    text = re.sub(
        r'(<a class="qr-image" href=")[^"]*(" id="deck-url">)',
        rf"\g<1>{escaped}\2",
        text,
    )
    text = re.sub(
        r'(<a class="qr-url" href=")[^"]*(">).*?(</a>)',
        rf"\g<1>{escaped}\2{escaped}\3",
        text,
        flags=re.DOTALL,
    )
    index_path.write_text(text, encoding="utf-8", newline="\n")
    (root / "assets" / "site-url.txt").write_text(url + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    url = argv[1] if len(argv) > 1 else PLACEHOLDER_URL

    matrix = make_qr_matrix(url)
    write_png(root / "assets" / "qr-code.png", matrix)
    update_index(root, url)
    print(f"Updated presentation URL and QR code: {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
