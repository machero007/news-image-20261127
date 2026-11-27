#!/usr/bin/env python3
"""Build entry.png for make.fun news-image-20261127.

Draws a single 1024x1024 newspaper-style image summing up the world news
of Friday, 27 November 2026. Everything is drawn with Pillow primitives;
no external images, no network access, no randomness -- running this script
twice produces byte-identical output.
"""

import hashlib
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231, 255)
INK = (20, 20, 20, 255)
MUTED = (90, 86, 76, 255)
CARD = (255, 255, 255, 255)
CARD_EDGE = (216, 210, 196, 255)
NAVY = (16, 28, 51, 255)
NAVY_SOFT = (28, 44, 74, 255)
GOLD = (232, 184, 84, 255)
RED = (179, 38, 30, 255)
RULE = (200, 192, 176, 255)

ACCENTS = {
    "middle_east": (179, 38, 30, 255),
    "europe": (29, 78, 216, 255),
    "asia_pacific": (15, 118, 110, 255),
    "economy": (180, 83, 9, 255),
}
TINTS = {
    "middle_east": (253, 236, 235, 255),
    "europe": (232, 238, 252, 255),
    "asia_pacific": (230, 244, 241, 255),
    "economy": (253, 243, 227, 255),
}

# ------------------------------------------------------------------- fonts
FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_TITLE = font("DejaVuSans-Bold.ttf", 46)
F_DATE = font("DejaVuSans-Bold.ttf", 24)
F_KICKER = font("DejaVuSans-Bold.ttf", 13)
F_TAG = font("DejaVuSans-Bold.ttf", 11)
F_HEAD = font("DejaVuSans-Bold.ttf", 22)
F_SUB = font("DejaVuSans.ttf", 15)
F_MORE_TITLE = font("DejaVuSans-Bold.ttf", 15)
F_MORE = font("DejaVuSans.ttf", 13)
F_MORE_B = font("DejaVuSans-Bold.ttf", 13)
F_WIRE_LABEL = font("DejaVuSans-Bold.ttf", 12)
F_WIRE = font("DejaVuSans.ttf", 11)
F_WIRE_B = font("DejaVuSans-Bold.ttf", 11)
F_TICKER = font("DejaVuSans.ttf", 13)
F_TICKER_B = font("DejaVuSans-Bold.ttf", 13)
F_DATECHECK = font("DejaVuSans-Bold.ttf", 17)
F_SOURCES = font("DejaVuSans.ttf", 11)

# ------------------------------------------------------------------ content
PANELS = [
    {
        "key": "middle_east",
        "tag": "MIDDLE EAST",
        "headline": "Iraq cracks down on militias as Trump backs Baghdad",
        "sub": "Baghdad closes two Kurdish border crossings and asserts state "
               "control, challenging Iran-backed armed groups.",
    },
    {
        "key": "europe",
        "tag": "EUROPE",
        "headline": "EU leaders split over $49bn loan for Ukraine",
        "sub": "An emergency Brussels summit deadlocks over the long-term "
               "budget and funding for Kyiv.",
    },
    {
        "key": "asia_pacific",
        "tag": "ASIA-PACIFIC",
        "headline": "New Zealand election ends in deadlock",
        "sub": "The ruling coalition falls one seat short of a majority; a "
               "centrist newcomer holds the balance of power.",
    },
    {
        "key": "economy",
        "tag": "ECONOMY",
        "headline": "Brands shift $254m of orders out of Bangladesh",
        "sub": "Zara and H&M move work to India as unrest hits a garment "
               "sector worth over 80% of exports.",
    },
]

# (bold lead, rest) -- lead is drawn bold, rest regular.
MORE = [
    ("Kuwait attack:", "Two Italians killed in a drone strike blamed on Iran; Tehran denies any role."),
    ("Gaza:", "Nine killed in overnight Israeli strikes, including a Hamas deputy minister, medics say."),
    ("Congo Ebola:", "Cases pass 12,000 as responders struggle to contain the outbreak."),
    ("Thanksgiving storm:", "Nearly 1m lose power on the US East Coast; Macy's parade postponed."),
    ("SpaceX:", "FCC clears 1m satellites for AI data centres in orbit; scientists are sceptical."),
    ("ECB:", "Spain's Pablo Hernandez de Cos chosen as next central bank president."),
    ("Zelensky:", "Ukraine leader calls the Trump-Putin friendship 'strange' in a BBC interview."),
    ("Guinea-Bissau:", "Military rulers delay return to civilian rule until 2028."),
    ("UK:", "Benefits services go offline after a 'cyber incident' at the DWP."),
    ("UK migration:", "Net migration falls to its lowest since 1997."),
    ("Trump:", "President calls pre-election GDP figures 'fake' and demands an inquiry."),
    ("Tariffs:", "China and Japan hit back at Trump's new tariff plans."),
    ("Depardieu:", "French film star ordered to stand trial for rape and sexual assault."),
    ("Egypt:", "Tanker explosion kills 31; mourners demand accountability."),
    ("Canary Islands:", "Migrant arrivals break a single-day record."),
    ("Black Friday:", "Shoppers mix necessities with gifts as AI and costs steer spending."),
    ("Andy Taylor:", "Duran Duran guitarist dies at 65."),
    ("NFL:", "Steelers cut Aaron Rodgers after he criticised his coach on TV."),
]

WIRE = [
    ("08:17", "Russian sabotage attacks in Europe up 16%, says IISS"),
    ("06:09", "EU leaders split over budget and $49bn Ukraine loan"),
    ("05:04", "New Zealand vote deadlocked; centrist newcomer decides"),
    ("05:00", "Spain votes on Sunday; housing tops the agenda"),
]

TICKER = ("THE DAY IN ONE LINE: Baghdad asserts control, Brussels "
           "deadlocks, Wellington hangs in the balance, and Black Friday "
           "shoppers hit the malls.")

# ------------------------------------------------------------------ helpers
def text_w(fnt, s):
    return fnt.getlength(s)


def wrap_plain(text, fnt, max_w):
    """Greedy wrap; returns list of lines, each within max_w."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(fnt, trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    for line in lines:
        assert text_w(fnt, line) <= max_w, "overflow: %r" % line
    return lines


def wrap_lead(lead, rest, max_w):
    """Wrap 'lead rest' where lead words use the bold font.

    Returns a list of (segments,) where each segment is (word, font).
    """
    words = [(w, F_MORE_B) for w in lead.split(" ")]
    words += [(w, F_MORE) for w in rest.split(" ")]
    lines, cur, cur_w = [], [], 0.0
    for word, fnt in words:
        ww = text_w(fnt, word)
        add = ww if not cur else ww + text_w(fnt, " ")
        if cur_w + add <= max_w:
            cur.append((word, fnt))
            cur_w += add
        else:
            lines.append(cur)
            cur = [(word, fnt)]
            cur_w = ww
    if cur:
        lines.append(cur)
    for line in lines:
        total = sum(text_w(f, w) for w, f in line)
        total += sum(text_w(f, " ") for _, f in line[1:])
        assert total <= max_w, "overflow in more item"
    return lines


def draw_segments(draw, x, y, segments):
    """Draw one wrapped line made of (word, font) segments."""
    cx = x
    for i, (word, fnt) in enumerate(segments):
        if i:
            cx += text_w(fnt, " ")
        draw.text((cx, y), word, font=fnt, fill=INK)
        cx += text_w(fnt, word)


def star(draw, cx, cy, r_out, r_in, fill):
    import math
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        ang = math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(ang), cy - r * math.sin(ang)))
    draw.polygon(pts, fill=fill)


# ------------------------------------------------------------- illustrations
def ill_checkpoint(draw, x0, y0, w, h, accent):
    """Border checkpoint: guard post, striped barrier arm, flag pole."""
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=TINTS["middle_east"])
    draw.ellipse([x0 + w - 52, y0 + 6, x0 + w - 28, y0 + 30], fill=(244, 196, 84, 255))
    # ground
    draw.rectangle([x0, y0 + h - 12, x0 + w, y0 + h], fill=(120, 110, 96, 255))
    # guard post
    draw.rectangle([x0 + 18, y0 + 22, x0 + 62, y0 + h - 12], fill=(245, 240, 228, 255),
                   outline=INK, width=1)
    draw.polygon([(x0 + 12, y0 + 22), (x0 + 40, y0 + 8), (x0 + 68, y0 + 22)],
                 fill=accent)
    draw.rectangle([x0 + 32, y0 + 34, x0 + 48, y0 + h - 12], fill=(60, 60, 60, 255))
    # barrier arm: alternating red/white segments, rising to the right
    bx, by = x0 + 78, y0 + 34
    seg = 26
    for i in range(6):
        col = accent if i % 2 == 0 else (255, 255, 255, 255)
        draw.polygon([(bx + i * seg, by - i * 3),
                      (bx + (i + 1) * seg, by - (i + 1) * 3),
                      (bx + (i + 1) * seg, by - (i + 1) * 3 + 8),
                      (bx + i * seg, by - i * 3 + 8)], fill=col, outline=INK)
    draw.rectangle([bx - 4, by - 2, bx + 2, y0 + h - 12], fill=INK)
    # flag pole + flag
    fx = x0 + w - 78
    draw.rectangle([fx, y0 + 8, fx + 3, y0 + h - 12], fill=INK)
    draw.polygon([(fx + 3, y0 + 8), (fx + 40, y0 + 15), (fx + 3, y0 + 24)],
                 fill=accent)


def ill_eu_stars(draw, x0, y0, w, h, accent):
    """Circle of EU stars split by a jagged crack."""
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=TINTS["europe"])
    cx, cy = x0 + w // 2 - 60, y0 + h // 2
    import math
    for i in range(12):
        ang = 2 * math.pi * i / 12 - math.pi / 2
        sx = cx + 18 * math.cos(ang)
        sy = cy + 18 * math.sin(ang)
        star(draw, sx, sy, 6, 2.5, accent)
    # crack: white zigzag band down the middle of the circle
    crack = [(cx + 14, y0 + 2), (cx + 6, y0 + 14), (cx + 13, y0 + 26),
             (cx + 5, y0 + 38), (cx + 11, y0 + 50)]
    draw.line(crack, fill=(255, 255, 255, 255), width=5)
    draw.line(crack, fill=INK, width=1)
    # two halves drifting apart: small arrows
    draw.polygon([(x0 + w - 96, cy - 4), (x0 + w - 78, cy), (x0 + w - 96, cy + 4)],
                 fill=accent)
    draw.line([x0 + w - 96, cy, x0 + w - 118, cy], fill=accent, width=3)
    draw.polygon([(x0 + w - 30, cy - 4), (x0 + w - 48, cy), (x0 + w - 30, cy + 4)],
                 fill=accent)
    draw.line([x0 + w - 30, cy, x0 + w - 8, cy], fill=accent, width=3)
    draw.text((x0 + w - 118, y0 + h - 14), "SPLIT", font=F_TAG, fill=accent)


def ill_ballot(draw, x0, y0, w, h, accent):
    """Ballot box with a paper going in, beside a level scale (a tie)."""
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=TINTS["asia_pacific"])
    # ballot box: paper, lid, body -- all inside the 52px strip
    bx = x0 + 26
    draw.polygon([(bx + 24, y0 + 2), (bx + 50, y0 + 2), (bx + 50, y0 + 18),
                  (bx + 24, y0 + 18)], fill=(255, 255, 255, 255), outline=INK)
    draw.line([bx + 30, y0 + 9, bx + 44, y0 + 9], fill=accent, width=2)
    draw.rectangle([bx, y0 + 18, bx + 74, y0 + 28], fill=accent)
    draw.rectangle([bx + 22, y0 + 20, bx + 52, y0 + 24], fill=(20, 20, 20, 255))
    draw.rectangle([bx - 4, y0 + 28, bx + 78, y0 + 50], fill=(245, 240, 228, 255),
                   outline=INK, width=1)
    # check mark on the box
    draw.line([bx + 24, y0 + 36, bx + 33, y0 + 45], fill=accent, width=3)
    draw.line([bx + 33, y0 + 45, bx + 54, y0 + 30], fill=accent, width=3)
    # level scale: equal pans = deadlock
    sx = x0 + w - 108
    draw.line([sx, y0 + 4, sx, y0 + 48], fill=INK, width=2)
    draw.line([sx - 42, y0 + 12, sx + 42, y0 + 12], fill=INK, width=2)
    for dx in (-42, 42):
        draw.line([sx + dx, y0 + 12, sx + dx - 14, y0 + 28], fill=INK, width=1)
        draw.line([sx + dx, y0 + 12, sx + dx + 14, y0 + 28], fill=INK, width=1)
        draw.polygon([(sx + dx - 15, y0 + 28), (sx + dx + 15, y0 + 28),
                      (sx + dx, y0 + 40)], fill=accent)


def ill_factory(draw, x0, y0, w, h, accent):
    """Garment factory, arrow, and a shipping crate moving away."""
    draw.rectangle([x0, y0, x0 + w, y0 + h], fill=TINTS["economy"])
    # factory with sawtooth roof
    fx, fy = x0 + 16, y0 + 28
    draw.polygon([(fx, fy), (fx + 18, fy - 12), (fx + 36, fy), (fx + 54, fy - 12),
                  (fx + 72, fy), (fx + 72, y0 + h - 4), (fx, y0 + h - 4)],
                 fill=(245, 240, 228, 255), outline=INK)
    draw.rectangle([fx + 78, y0 + 10, fx + 88, y0 + h - 4], fill=(90, 86, 76, 255))
    draw.ellipse([fx + 74, y0 + 4, fx + 84, y0 + 14], fill=(200, 192, 176, 255))
    draw.ellipse([fx + 80, y0, fx + 92, y0 + 12], fill=(220, 214, 202, 255))
    for wx in (fx + 10, fx + 34, fx + 58):
        draw.rectangle([wx, fy + 8, wx + 12, fy + 18], fill=accent)
    # arrow to the right
    ax, ay = fx + 104, y0 + h // 2
    draw.line([ax, ay, ax + 52, ay], fill=accent, width=4)
    draw.polygon([(ax + 52, ay - 7), (ax + 66, ay), (ax + 52, ay + 7)], fill=accent)
    # shipping crate
    cx0, cy0 = ax + 78, y0 + 6
    draw.rectangle([cx0, cy0, cx0 + 58, cy0 + 32], fill=(232, 184, 84, 255),
                   outline=INK, width=1)
    draw.line([cx0, cy0, cx0 + 58, cy0 + 32], fill=INK, width=1)
    draw.line([cx0 + 58, cy0, cx0, cy0 + 32], fill=INK, width=1)
    draw.text((cx0 + 2, cy0 + 36), "TO INDIA", font=F_TAG, fill=accent)


ILLUSTRATORS = {
    "middle_east": ill_checkpoint,
    "europe": ill_eu_stars,
    "asia_pacific": ill_ballot,
    "economy": ill_factory,
}

# --------------------------------------------------------------------- build
def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    MX = 28  # side margin

    # ---------------------------------------------------------- header band
    d.rectangle([0, 0, W, 116], fill=NAVY)
    d.rectangle([0, 116, W, 120], fill=GOLD)
    kicker = "MAKE.FUN  ·  DAILY NEWS IMAGE"
    d.text(((W - text_w(F_KICKER, kicker)) / 2, 14), kicker, font=F_KICKER,
           fill=GOLD)
    title = "THE WORLD IN ONE IMAGE"
    assert text_w(F_TITLE, title) <= W - 2 * MX
    d.text(((W - text_w(F_TITLE, title)) / 2, 34), title, font=F_TITLE,
           fill=(255, 255, 255, 255))
    date_line = "Friday, 27 November 2026"
    assert text_w(F_DATE, date_line) <= W - 2 * MX
    d.text(((W - text_w(F_DATE, date_line)) / 2, 84), date_line, font=F_DATE,
           fill=GOLD)

    # ------------------------------------------------------------- 4 panels
    pw, ph = 476, 210
    gap = 16
    origins = [(MX, 126), (MX + pw + gap, 126),
               (MX, 126 + ph + 10), (MX + pw + gap, 126 + ph + 10)]
    for panel, (px, py) in zip(PANELS, origins):
        accent = ACCENTS[panel["key"]]
        d.rectangle([px, py, px + pw, py + ph], fill=CARD, outline=CARD_EDGE,
                    width=1)
        d.rectangle([px, py, px + pw, py + 6], fill=accent)
        # tag pill
        tag = panel["tag"]
        tw = text_w(F_TAG, tag) + 18
        d.rounded_rectangle([px + 14, py + 16, px + 14 + tw, py + 36], radius=10,
                            fill=accent)
        d.text((px + 23, py + 20), tag, font=F_TAG, fill=(255, 255, 255, 255))
        # headline, max 2 lines across the full inner width
        head_lines = wrap_plain(panel["headline"], F_HEAD, pw - 28)
        assert len(head_lines) <= 2, "headline too long: %r" % panel["headline"]
        hy = py + 46
        for line in head_lines:
            d.text((px + 14, hy), line, font=F_HEAD, fill=INK)
            hy += 26
        # sub-caption, max 2 lines, <= 450 px wide
        sub_lines = wrap_plain(panel["sub"], F_SUB, 450)
        assert len(sub_lines) <= 2, "sub too long: %r" % panel["sub"]
        sy = hy + 6
        for line in sub_lines:
            d.text((px + 14, sy), line, font=F_SUB, fill=MUTED)
            sy += 19
        # illustration strip along the bottom of the panel
        ix0, iy0 = px + 14, py + ph - 66
        ILLUSTRATORS[panel["key"]](d, ix0, iy0, pw - 28, 52, accent)

    # ------------------------------------------------------- more from today
    my = 566
    d.text((MX, my), "MORE FROM 27 NOVEMBER", font=F_MORE_TITLE, fill=INK)
    d.line([MX, my + 24, W - MX, my + 24], fill=RULE, width=1)
    col_w = 472
    col_x = [MX, MX + col_w + 24]
    row_h = 27
    top = my + 34
    for i, (lead, rest) in enumerate(MORE):
        col = i // 9
        row = i % 9
        x = col_x[col]
        y = top + row * row_h
        lines = wrap_lead(lead, rest, col_w - 14)
        assert len(lines) <= 2, "more item too long: %r" % (lead,)
        d.text((x, y), "\u2022", font=F_MORE_B, fill=RED)
        ly = y
        for segments in lines:
            draw_segments(d, x + 14, ly, segments)
            ly += 13

    # ------------------------------------------------------------ utc wire
    wy = 856
    d.rectangle([0, wy, W, wy + 58], fill=NAVY)
    d.text((MX, wy + 8), "UTC WIRE", font=F_WIRE_LABEL, fill=GOLD)
    col_w = 216
    start_x = MX + 92
    for i, (t, txt) in enumerate(WIRE):
        x = start_x + i * (col_w + 8)
        full = t + "  " + txt
        lines = wrap_plain(full, F_WIRE, col_w)
        assert len(lines) <= 3, "wire item too long: %r" % full
        ly = wy + 8
        for line in lines:
            # draw the time bold when it opens the first line
            if line.startswith(t):
                d.text((x, ly), t, font=F_WIRE_B, fill=GOLD)
                rest = line[len(t):]
                d.text((x + text_w(F_WIRE_B, t), ly), rest, font=F_WIRE,
                       fill=(255, 255, 255, 255))
            else:
                d.text((x, ly), line, font=F_WIRE, fill=(255, 255, 255, 255))
            ly += 13

    # --------------------------------------------------------------- footer
    fy = 926
    check = "DATE CHECK: Friday, 27 November 2026"
    assert text_w(F_DATECHECK, check) <= W - 2 * MX
    d.text(((W - text_w(F_DATECHECK, check)) / 2, fy), check,
           font=F_DATECHECK, fill=RED)
    ticker_lines = wrap_plain(TICKER, F_TICKER, W - 2 * MX)
    assert len(ticker_lines) <= 3, "ticker too long"
    ty = fy + 28
    for line in ticker_lines:
        lead = "THE DAY IN ONE LINE:"
        if line.startswith(lead):
            d.text(((W - text_w(F_TICKER, line)) / 2, ty), lead,
                   font=F_TICKER_B, fill=INK)
            rest = line[len(lead):]
            lx = (W - text_w(F_TICKER, line)) / 2 + text_w(F_TICKER_B, lead)
            d.text((lx, ty), rest, font=F_TICKER, fill=INK)
        else:
            d.text(((W - text_w(F_TICKER, line)) / 2, ty), line,
                   font=F_TICKER, fill=INK)
        ty += 16
    sources = ("Sources: Reuters  ·  Associated Press  ·  BBC News  ·  27 November 2026.  "
               "All illustrations are original vector drawings.")
    assert text_w(F_SOURCES, sources) <= W - 2 * MX
    d.text(((W - text_w(F_SOURCES, sources)) / 2, ty + 6), sources,
           font=F_SOURCES, fill=MUTED)

    img.save(OUT, format="PNG", optimize=True)
    data = open(OUT, "rb").read()
    assert len(data) <= 1024 * 1024, "PNG over 1 MiB: %d bytes" % len(data)
    with Image.open(OUT) as probe:
        assert probe.size == (W, H), "PNG is not 1024x1024: %s" % (probe.size,)
    print("wrote %s (%d bytes, sha256 %s)"
          % (OUT, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    build()
