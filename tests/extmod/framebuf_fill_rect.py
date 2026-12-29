# Test FrameBuffer.fill_rect and fill across all bit/page alignments and formats.

try:
    import framebuf
except ImportError:
    print("SKIP")
    raise SystemExit


def make_bg(n, seed):
    b = bytearray(n)
    v = seed & 0xFF
    for i in range(n):
        v = (v * 73 + 19 + i) & 0xFF
        b[i] = v
    return b


def ref_fill_rect(buf, width, height, fmt, stride, x, y, w, h, col):
    if h < 1 or w < 1 or x + w <= 0 or y + h <= 0 or y >= height or x >= width:
        return
    xend = min(width, x + w)
    yend = min(height, y + h)
    x0 = max(x, 0)
    y0 = max(y, 0)
    if fmt == framebuf.MONO_HLSB or fmt == framebuf.MONO_HMSB:
        s = (stride + 7) & ~7
        c = 1 if col != 0 else 0
        rev = fmt == framebuf.MONO_HMSB
        for yy in range(y0, yend):
            for xx in range(x0, xend):
                idx = (xx + yy * s) >> 3
                off = (xx & 7) if rev else (7 - (xx & 7))
                buf[idx] = (buf[idx] & ~(1 << off)) | (c << off)
    elif fmt == framebuf.MONO_VLSB:
        c = 1 if col != 0 else 0
        for yy in range(y0, yend):
            off = yy & 7
            row = (yy >> 3) * stride
            for xx in range(x0, xend):
                idx = row + xx
                buf[idx] = (buf[idx] & ~(1 << off)) | (c << off)
    elif fmt == framebuf.GS2_HMSB:
        s = (stride + 3) & ~3
        c = col & 3
        for yy in range(y0, yend):
            for xx in range(x0, xend):
                idx = (xx + yy * s) >> 2
                sh = (xx & 3) << 1
                buf[idx] = (buf[idx] & ~(3 << sh)) | (c << sh)


def min_buf_len(width, height, fmt, stride):
    if fmt == framebuf.MONO_VLSB:
        h_req = (height + 7) & ~7
        return ((h_req - 8) * stride + 8 * width) // 8
    elif fmt == framebuf.MONO_HLSB or fmt == framebuf.MONO_HMSB:
        s = (stride + 7) & ~7
        w_req = (width + 7) & ~7
        return ((height - 1) * s + w_req) // 8
    elif fmt == framebuf.GS2_HMSB:
        s = (stride + 3) & ~3
        w_req = (width + 3) & ~3
        return ((height - 1) * s + w_req) * 2 // 8


def check_case(name, fmt, width, height, stride, rect, col, seed):
    blen = min_buf_len(width, height, fmt, stride)
    bg = make_bg(blen, seed)
    got = bytearray(bg)
    exp = bytearray(bg)
    fb = framebuf.FrameBuffer(got, width, height, fmt, stride)
    if rect is None:
        fb.fill(col)
        ref_fill_rect(exp, width, height, fmt, stride, 0, 0, width, height, col)
    else:
        x, y, w, h = rect
        fb.fill_rect(x, y, w, h, col)
        ref_fill_rect(exp, width, height, fmt, stride, x, y, w, h, col)
    if got != exp:
        print("FAIL", name, width, height, stride, rect, col)
        return False
    return True


formats = (
    ("MONO_HLSB", framebuf.MONO_HLSB, (0, 1, 2, 0x100, 0xFFFFFFFF)),
    ("MONO_HMSB", framebuf.MONO_HMSB, (0, 1, 2, 0x100, 0xFFFFFFFF)),
    ("MONO_VLSB", framebuf.MONO_VLSB, (0, 1, 2, 0x100, 0xFFFFFFFF)),
    ("GS2_HMSB", framebuf.GS2_HMSB, (0, 1, 2, 3, 4, 0x102, 0xFFFFFFFF)),
)

# Includes tight cropped-stride buffers (stride > width with minimal bytearray size).
geometries = (
    (1, 1, 1),
    (5, 5, 5),
    (8, 8, 8),
    (8, 10, 16),
    (1, 9, 10),
    (7, 2, 9),
    (16, 24, 16),
    (25, 25, 25),
    (32, 24, 32),
    (24, 24, 32),
)

rects = (
    None,
    (0, 0, 0, 4),
    (0, 0, 4, 0),
    (-2, -2, 6, 6),
    (0, 0, 1, 1),
    (1, 1, 3, 3),
    (0, 0, 8, 8),
    (0, 0, 16, 16),
    (0, 0, 16, 8),
    (0, 3, 16, 5),
    (0, 3, 16, 10),
    (0, 3, 16, 13),
    (0, 3, 16, 18),
    (0, 0, 16, 19),
    (3, 0, 13, 16),
    (3, 2, 5, 11),
    (3, 2, 6, 11),
    (3, 2, 14, 17),
    (8, 8, 8, 8),
    (8, 8, 12, 13),
    (1, 0, 2, 4),
    (1, 0, 3, 4),
    (1, 0, 7, 4),
    (2, 1, 6, 9),
)

seed = 1
for name, fmt, cols in formats:
    ok = True
    count = 0
    for width, height, stride in geometries:
        for col in cols:
            for rect in rects:
                seed += 1
                if not check_case(name, fmt, width, height, stride, rect, col, seed):
                    ok = False
                count += 1
    print(name, count, ok)
