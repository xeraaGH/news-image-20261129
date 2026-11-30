#!/usr/bin/env python3
"""Sum up Sunday 29 November 2026's world news in one image.

Draws a newspaper front page (1024x1024 PNG) with a pure-stdlib PNG
encoder and an embedded 5x7 bitmap font. No network, no randomness:
every run writes identical bytes to /output/entry.png (or
$MAKEFUN_OUTPUT_DIR/entry.png).

Stories (all reported on 29 November 2026):
  1. Taiwan votes to scrap its nuclear-free homeland policy (referendum);
     DPP wins 10 of 22 cities/counties, KMT holds Taipei.
  2. Spain votes in a general election dominated by housing costs;
     polls point to the right ending eight years of Sanchez rule.
  3. Strait of Hormuz: Iran says a tanker struck a mine and caught fire,
     a second tanker was hit; US forces disable a ship breaching the
     blockade of Iranian ports.
  4. Magnitude 5.0 quake off Manhattan Beach rattles Los Angeles;
     90+ aftershocks, no major damage.
  5. Pakistan sends troops to help defend Saudi Arabia after Houthi
     attacks from Yemen.
  6. Ukraine: attacks kill at least 6; Russia says it downed 1,000+
     drones overnight.
  Also: Myanmar airstrikes kill 60+; Netanyahu and Eisenkot open unity
  talks; Kamchatka quake M6.7; Switzerland votes on arms exports.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 241, 222)
INK = (25, 25, 25)
RED = (179, 38, 30)
NAVY = (31, 56, 100)
GOLD = (176, 141, 26)
TEAL = (15, 118, 110)
GREY = (96, 90, 76)
WHITE = (255, 255, 255)
SEA = (46, 111, 138)

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 bits ("1" = ink). Uppercase, digits and
# punctuation only; the page is set entirely in capitals, broadsheet style.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}
BLANK = ("00000",) * 7

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)
for i in range(0, W * H * 3, 3):
    px[i], px[i + 1], px[i + 2] = PAPER


def set_pixel(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        px[o], px[o + 1], px[o + 2] = color


def fill_rect(x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        for xx in range(x0, x1):
            px[o], px[o + 1], px[o + 2] = color
            o += 3


def rect_border(x, y, w, h, color, t=1):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def hline(x, y, w, color, t=1):
    fill_rect(x, y, w, t, color)


def vline(x, y, h, color, t=1):
    fill_rect(x, y, t, h, color)


def line(x0, y0, x1, y1, color):
    """Bresenham line."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_pixel(x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                set_pixel(xx, yy, color)


def circle(cx, cy, r, color):
    steps = max(24, int(2 * math.pi * r))
    for i in range(steps):
        a = 2 * math.pi * i / steps
        set_pixel(cx + int(r * math.cos(a)), cy + int(r * math.sin(a)), color)


def ellipse(cx, cy, rx, ry, rot_deg, color):
    """Thin rotated ellipse outline (atom orbits, etc.)."""
    rot = math.radians(rot_deg)
    steps = 160
    for i in range(steps):
        a = 2 * math.pi * i / steps
        ex = rx * math.cos(a)
        ey = ry * math.sin(a)
        x = cx + int(ex * math.cos(rot) - ey * math.sin(rot))
        y = cy + int(ex * math.sin(rot) + ey * math.cos(rot))
        set_pixel(x, y, color)
        set_pixel(x + 1, y, color)


# ---------------------------------------------------------------- text
def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, color, align="left"):
    s = s.upper()
    if align == "center":
        x -= text_width(s, scale) // 2
    elif align == "right":
        x -= text_width(s, scale)
    cx = x
    for ch in s:
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return x


def wrap(s, max_w, scale):
    """Greedy word wrap; returns list of lines fitting max_w pixels."""
    words = s.upper().split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, scale, color, max_w, leading):
    for i, ln in enumerate(wrap(s, max_w, scale)):
        draw_text(x, y + i * leading, ln, scale, color)
    return y + len(wrap(s, max_w, scale)) * leading


def kicker(x, y, s, scale=2):
    draw_text(x, y, s, scale, RED)


# ---------------------------------------------------------------- pictures
def draw_atom(cx, cy, color):
    """Nuclear atom: nucleus + three orbits."""
    disc(cx, cy, 13, RED)
    disc(cx, cy, 6, WHITE)
    for rot in (0, 60, 120):
        ellipse(cx, cy, 74, 28, rot, color)
    for ang in (10, 130, 250):
        a = math.radians(ang)
        disc(cx + int(74 * math.cos(a)), cy + int(28 * math.sin(a)), 4, NAVY)


def draw_ballot_box(x, y, w, h):
    rect_border(x, y, w, h, NAVY, 3)
    fill_rect(x + 6, y + 6, w - 12, 8, NAVY)
    line(x + 12, y + h - 12, x + w // 2 - 4, y + h - 22, RED)
    line(x + w // 2 - 4, y + h - 22, x + w - 14, y + 12, RED)
    fill_rect(x + w // 2 - 14, y - 16, 28, 14, PAPER)
    rect_border(x + w // 2 - 14, y - 16, 28, 14, INK, 2)


def draw_mine(cx, cy, r, color):
    """Naval mine: spiked circle with a red core."""
    for i in range(8):
        a = math.pi * i / 4
        line(cx + int((r - 2) * math.cos(a)), cy + int((r - 2) * math.sin(a)),
             cx + int((r + 9) * math.cos(a)), cy + int((r + 9) * math.sin(a)), color)
    disc(cx, cy, r, color)
    disc(cx, cy, 5, RED)


def draw_quake(cx, y, w, color):
    """Seismograph zigzag."""
    pts = [(cx, y + 12), (cx + 30, y + 12), (cx + 45, y - 4), (cx + 60, y + 26),
           (cx + 78, y + 2), (cx + 95, y + 20), (cx + 112, y + 12),
           (cx + 150, y + 12), (cx + 165, y - 2), (cx + 180, y + 24),
           (cx + 196, y + 8), (cx + 214, y + 12), (cx + w, y + 12)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(x0, y0, x1, y1, color)
        line(x0, y0 + 1, x1, y1 + 1, color)


def draw_drone(cx, y):
    """Tiny quadcopter."""
    fill_rect(cx - 16, y - 6, 32, 12, INK)
    disc(cx - 24, y - 10, 7, INK)
    disc(cx + 24, y - 10, 7, INK)
    line(cx - 16, y - 8, cx - 24, y - 10, INK)
    line(cx + 16, y - 8, cx + 24, y - 10, INK)
    disc(cx, y, 4, RED)


# ---------------------------------------------------------------- page
def build_page():
    # Frame
    rect_border(8, 8, 1008, 1008, INK, 4)
    rect_border(18, 18, 988, 988, INK, 1)

    # ---- masthead
    draw_text(30, 32, "SUNDAY", 3, RED)
    draw_text(994, 32, "29 NOVEMBER 2026", 3, RED, align="right")
    draw_text(512, 62, "THE WORLD", 10, INK, align="center")
    draw_text(512, 142, "ONE DAY IN ONE PAGE", 2, GREY, align="center")
    hline(30, 168, 964, INK, 3)
    hline(30, 174, 964, INK, 1)

    # ---- lead story: Taiwan
    kicker(30, 192, "TAIWAN - REFERENDUM")
    draw_text(30, 216, "TAIWAN VOTES", 6, INK)
    draw_text(30, 266, "NUCLEAR BACK", 6, RED)
    draw_para(30, 326, "VOTERS SCRAP THE NUCLEAR-FREE HOMELAND POLICY AND "
             "REOPEN THE DOOR TO NUCLEAR POWER. THE RULING DPP WINS 10 OF "
             "22 CITIES AND COUNTIES, WHILE THE KMT HOLDS TAIPEI.",
             2, INK, 600, 20)
    # Atom art box
    rect_border(660, 192, 334, 210, NAVY, 2)
    fill_rect(660, 192, 334, 4, NAVY)
    draw_atom(827, 282, NAVY)
    draw_text(827, 352, "THE ATOM RETURNS", 2, INK, align="center")
    draw_text(827, 374, "TAIPEI STAYS KMT", 2, GREY, align="center")
    hline(30, 420, 964, INK, 2)

    # ---- row 2: Spain | Hormuz
    kicker(30, 436, "SPAIN - GENERAL ELECTION")
    draw_text(30, 460, "SPAIN VOTES", 4, INK)
    draw_ballot_box(400, 456, 84, 38)
    draw_para(30, 512, "SPANIARDS VOTE IN AN ELECTION DOMINATED BY HOUSING "
             "COSTS. POLLS POINT TO THE RIGHT ENDING EIGHT YEARS OF "
             "SANCHEZ RULE, WITH THE FAR RIGHT POISED TO ENTER GOVERNMENT.",
             2, INK, 470, 20)
    vline(512, 436, 200, INK, 1)
    kicker(528, 436, "STRAIT OF HORMUZ")
    draw_text(528, 460, "HORMUZ ON EDGE", 4, RED)
    draw_para(528, 512, "IRAN SAYS A TANKER STRUCK A MINE AND CAUGHT FIRE "
             "EAST OF THE STRAIT, AND A SECOND TANKER WAS HIT. US FORCES "
             "DISABLE A SHIP BREAKING THE BLOCKADE OF IRANIAN PORTS.",
             2, INK, 466, 20)
    draw_mine(940, 472, 16, NAVY)
    hline(30, 648, 964, INK, 2)

    # ---- row 3: California | Pakistan | Ukraine
    kicker(30, 664, "CALIFORNIA")
    draw_text(30, 688, "CALIFORNIA", 3, INK)
    draw_text(30, 712, "SHAKES M5.0", 3, RED)
    draw_quake(30, 748, 300, TEAL)
    draw_para(30, 776, "A MAGNITUDE 5.0 QUAKE OFF MANHATTAN BEACH RATTLES "
             "LOS ANGELES. MORE THAN 90 AFTERSHOCKS FOLLOW, WITH NO MAJOR "
             "DAMAGE.", 2, INK, 308, 19)
    vline(352, 664, 192, INK, 1)
    kicker(368, 664, "MIDDLE EAST")
    draw_text(368, 688, "PAKISTAN SENDS", 3, INK)
    draw_text(368, 712, "TROOPS TO SAUDI", 3, INK)
    hline(368, 742, 292, GOLD, 3)
    draw_para(368, 758, "ISLAMABAD SENDS TROOPS TO HELP DEFEND SAUDI "
             "ARABIA AFTER HOUTHI ATTACKS FROM YEMEN.", 2, INK, 292, 19)
    vline(676, 664, 192, INK, 1)
    kicker(692, 664, "UKRAINE - RUSSIA")
    draw_text(692, 688, "DRONE WAR", 3, INK)
    draw_text(692, 712, "RAGES ON", 3, RED)
    draw_drone(850, 756)
    draw_para(692, 776, "ATTACKS KILL AT LEAST 6 IN UKRAINE AND RUSSIA. "
             "MOSCOW SAYS IT DOWNED MORE THAN 1,000 DRONES OVERNIGHT.",
             2, INK, 302, 19)
    hline(30, 868, 964, INK, 2)

    # ---- also today
    draw_text(30, 884, "ALSO TODAY", 2, RED)
    draw_text(30, 908, "MYANMAR AIRSTRIKES KILL 60 OR MORE AT A WEDDING "
             "AND SCHOOLS", 2, INK)
    draw_text(30, 930, "NETANYAHU AND EISENKOT OPEN UNITY TALKS, NO DEAL "
             "YET", 2, INK)
    draw_text(30, 952, "KAMCHATKA QUAKE M6.7 - SWITZERLAND VOTES ON ARMS "
             "EXPORTS", 2, INK)

    # ---- footer
    hline(30, 976, 964, INK, 1)
    draw_text(512, 986, "SUNDAY 29 NOVEMBER 2026 - THE WORLD IN ONE PAGE",
             2, GREY, align="center")


# ---------------------------------------------------------------- PNG out
def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    build_page()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = png_bytes()
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
