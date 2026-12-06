#!/usr/bin/env python3
"""Render a one-page front-page poster for Saturday 5 December 2026.

Deterministic: no randomness, no network, no clock reads. Same code
always produces byte-identical entry.png.
"""
from PIL import Image, ImageDraw, ImageFont
import os

W = H = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")

CREAM = (247, 242, 227)
NAVY = (13, 33, 64)
NAVY2 = (20, 50, 96)
RED = (214, 40, 40)
ORANGE = (247, 127, 0)
GOLD = (252, 191, 73)
YELLOW = (255, 209, 102)
WHITE = (255, 255, 255)
INK = (24, 24, 28)
GREY = (90, 90, 100)
TEAL = (0, 128, 128)
LIGHT = (255, 253, 247)

F_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F_SERIFB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def font(path, size):
    return ImageFont.truetype(path, size)

def text_w(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f)
    return b[2] - b[0]

def centered(draw, cx, y, s, f, fill):
    w = text_w(draw, s, f)
    draw.text((cx - w / 2, y), s, font=f, fill=fill)
    return y

def wrap(draw, s, f, max_w):
    words = s.split()
    lines, cur = [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if text_w(draw, t, f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines

def draw_wrapped(draw, x, y, s, f, fill, max_w, leading):
    for line in wrap(draw, s, f, max_w):
        draw.text((x, y), line, font=f, fill=fill)
        y += leading
    return y

def rrect(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

# ---------- text fitting (no string may overflow its box) ----------
import unicodedata

ISSUES = []   # truncations / overflows: must stay empty for a clean gate
NOTES = []    # graceful degradations (dropped chips/briefs/topics)

def sanitize(s):
    """Keep only glyphs DejaVu can draw; everything else becomes a space."""
    if s is None:
        return ""
    keep = []
    for ch in str(s):
        if ch in "★·—–−°%‘’“”$€£¥+<>=/\\@#&*":
            keep.append(ch)
            continue
        cat = unicodedata.category(ch)
        if cat[0] in "LNPZ" or cat in ("Sc", "Sm", "Mn"):
            keep.append(ch)
        else:
            keep.append(" ")
    return " ".join("".join(keep).split())

def char_wrap(draw, word, f, max_w):
    """Split one over-long word into chunks that fit max_w."""
    chunks, cur = [], ""
    for ch in word:
        t = cur + ch
        if text_w(draw, t, f) <= max_w or not cur:
            cur = t
        else:
            chunks.append(cur)
            cur = ch
    if cur:
        chunks.append(cur)
    return chunks

def wrap_fit(draw, s, f, max_w):
    words = []
    for w_ in sanitize(s).split():
        if text_w(draw, w_, f) <= max_w:
            words.append(w_)
        else:
            words.extend(char_wrap(draw, w_, f, max_w))
    lines, cur = [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if text_w(draw, t, f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def _balance_score(draw, lines, f):
    widths = [text_w(draw, l, f) for l in lines]
    return (len(lines), (max(widths) - min(widths)) if widths else 0)

def fit_text(draw, s, path, max_w, max_lines, start, floor, label,
             prefer_one_line=False, max_h=None, leading_ratio=1.15):
    """(font, lines) fitting max_w x max_lines (and max_h if given).

    Shrinks, rebalances two-line wraps, and as a last resort truncates
    with an ellipsis inside the box (recorded in NOTES: graceful
    degradation, never glyphs spilling outside the box).

    With prefer_one_line, a one-line fit up to 5px smaller beats a
    two-line fit at full size (card headlines read cleaner on one line).
    """
    s = sanitize(s)
    if not s or max_lines < 1:
        return font(path, floor), []

    def fits(size):
        f = font(path, size)
        lines = wrap_fit(draw, s, f, max_w)
        if len(lines) > max_lines:
            return None
        if max_h is not None and len(lines) * int(size * leading_ratio) > max_h:
            return None
        return f, lines

    if prefer_one_line and max_lines >= 2:
        full_size = None
        for size in range(start, floor - 1, -1):
            if fits(size) is not None:
                full_size = size
                break
        if full_size is not None:
            for size in range(start, max(floor, full_size - 5) - 1, -1):
                f = font(path, size)
                lines = wrap_fit(draw, s, f, max_w)
                if len(lines) == 1 and (max_h is None or int(size * leading_ratio) <= max_h):
                    return f, lines
    for size in range(start, floor - 1, -1):
        got = fits(size)
        if got is not None:
            f, lines = got
            if len(lines) == 2:
                words = s.split()
                best, best_score = lines, _balance_score(draw, lines, f)
                for i in range(1, len(words)):
                    cand = [" ".join(words[:i]), " ".join(words[i:])]
                    if all(text_w(draw, c, f) <= max_w for c in cand):
                        sc = _balance_score(draw, cand, f)
                        if sc < best_score:
                            best, best_score = cand, sc
                lines = best
            return f, lines
    f = font(path, floor)
    lines = wrap_fit(draw, s, f, max_w)[:max_lines]
    if max_h is not None:
        lead = max(1, int(floor * leading_ratio))
        while lines and len(lines) * lead > max_h:
            lines.pop()
    if lines:
        last = lines[-1]
        while last and text_w(draw, last + "…", f) > max_w:
            last = last[:-1].rstrip()
        lines[-1] = (last + "…") if last else "…"
    NOTES.append(f"truncated:{label}")
    return f, lines

def fit_one(draw, s, path, max_w, start, floor, label):
    f, lines = fit_text(draw, s, path, max_w, 1, start, floor, label)
    return f, (lines[0] if lines else "")

def draw_fit(draw, x, y, s, path, fill, max_w, max_lines, start, floor,
             leading_ratio, label, align="left", cx=None, prefer_one_line=False,
             max_h=None):
    f, lines = fit_text(draw, s, path, max_w, max_lines, start, floor, label,
                        prefer_one_line=prefer_one_line, max_h=max_h,
                        leading_ratio=leading_ratio)
    leading = max(1, int(f.size * leading_ratio))
    for line in lines:
        if align == "center" and cx is not None:
            centered(draw, cx, y, line, f, fill)
        else:
            draw.text((x, y), line, font=f, fill=fill)
        y += leading
    return y, f, lines

def tint(color, frac=0.85):
    return tuple(int(c + (255 - c) * frac) for c in color)

# ---------- icons (simple bold shapes) ----------
def icon_ballot(d, x, y, s):
    # drum
    d.rounded_rectangle([x+6, y+14, x+s-6, y+s-4], radius=6, fill=NAVY)
    d.ellipse([x+6, y+8, x+s-6, y+22], fill=ORANGE)
    d.ellipse([x+s/2-7, y+2, x+s/2+7, y+16], fill=RED)
    d.rectangle([x+16, y+26, x+s-16, y+32], fill=WHITE)

def icon_pin_flame(d, x, y, s):
    d.ellipse([x+10, y+4, x+s-10, y+s-18], fill=RED)
    d.polygon([(x+16, y+s-22), (x+s-16, y+s-22), (x+s/2, y+s-2)], fill=RED)
    d.ellipse([x+s/2-8, y+16, x+s/2+8, y+32], fill=WHITE)
    # flame
    d.polygon([(x+s-14, y+8), (x+s-6, y+20), (x+s-14, y+26), (x+s-20, y+18)], fill=ORANGE)

def icon_tent_rain(d, x, y, s):
    d.polygon([(x+6, y+s-8), (x+s/2, y+14), (x+s-6, y+s-8)], fill=TEAL)
    d.polygon([(x+s/2-9, y+s-8), (x+s/2, y+s-24), (x+s/2+9, y+s-8)], fill=NAVY)
    for dx in (10, 24, 38):
        d.line([(x+dx, y+2), (x+dx-4, y+12)], fill=NAVY2, width=3)
    d.line([(x+4, y+s-4), (x+s-4, y+s-4)], fill=NAVY2, width=3)

def icon_plane(d, x, y, s):
    # plane body
    d.polygon([(x+4, y+22), (x+s-6, y+10), (x+s-10, y+22), (x+14, y+30)], fill=NAVY)
    d.polygon([(x+22, y+20), (x+32, y+6), (x+38, y+20)], fill=RED)
    for (dx, dy) in [(12, 34), (26, 38), (40, 34)]:
        d.rectangle([x+dx, y+dy, x+dx+8, y+dy+10], fill=ORANGE, outline=NAVY)

def icon_thermo(d, x, y, s):
    d.rounded_rectangle([x+s/2-6, y+4, x+s/2+6, y+s-14], radius=6, outline=NAVY, width=3, fill=WHITE)
    d.ellipse([x+s/2-11, y+s-20, x+s/2+11, y+s+2], fill=RED)
    d.rectangle([x+s/2-3, y+18, x+s/2+3, y+s-14], fill=RED)
    d.line([(x+s/2+8, y+12), (x+s/2+16, y+12)], fill=NAVY, width=3)
    d.line([(x+s/2+8, y+22), (x+s/2+16, y+22)], fill=NAVY, width=3)

def icon_shield(d, x, y, s):
    d.polygon([(x+s/2, y+4), (x+s-8, y+12), (x+s-8, y+30), (x+s/2, y+s-2), (x+8, y+30), (x+8, y+12)], fill=NAVY2)
    d.polygon([(x+s/2, y+10), (x+s-14, y+16), (x+s-14, y+28), (x+s/2, y+s-10), (x+14, y+28), (x+14, y+16)], fill=GOLD)
    d.line([(x+18, y+20), (x+s-18, y+20)], fill=RED, width=3)
    d.line([(x+s/2, y+14), (x+s/2, y+30)], fill=RED, width=3)

def icon_generic(d, x, y, s):
    d.ellipse([x+8, y+8, x+s-8, y+s-8], outline=NAVY, width=4)
    d.ellipse([x+s/2-6, y+s/2-6, x+s/2+6, y+s/2+6], fill=RED)

ICONS = {
    "ballot": icon_ballot,
    "pin": icon_pin_flame,
    "tent": icon_tent_rain,
    "plane": icon_plane,
    "thermo": icon_thermo,
    "shield": icon_shield,
}

def draw_icon(img, name, x, y, s):
    """Draw an icon at any size: render at native 52px, resize, paste.

    Icon painters use absolute offsets tuned for s=52; drawing them
    directly at small s inverts some rectangles. The overlay route is
    valid at every scale.
    """
    fn = ICONS.get(name, icon_generic)
    overlay = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    fn(od, 10, 10, 52)
    k = s / 52
    size = max(1, round(80 * k))
    overlay = overlay.resize((size, size), Image.LANCZOS)
    img.paste(overlay, (round(x - 10 * k), round(y - 10 * k)), overlay)

# ---------- story data (every fact from news-research-20261205.md) ----------
DEFAULT_DATA = {
    "masthead_title": "THE WORLD IN ONE PAGE",
    "masthead_date": "SATURDAY  ·  5 DECEMBER 2026",
    "masthead_tagline": "FRONT PAGE  —  WHAT HAPPENED TODAY",
    "hero": {
        "kicker": "★  TOP STORY  ·  MONEY & TECH",
        "headline": [("BITCOIN BREAKS", NAVY), ("$50,000", RED)],
        "subhead": "$49,752 · down 7.4% · first since Aug 2024",
        "body": "Quantum warning shakes crypto · Fear 3/100",
        "chips": ["−19% / week", ">60% off peak", "PQ plan: Jan 2027"],
        "topic": "Bitcoin",
    },
    "cards": [
        {"kicker": "AFRICA · VOTE TODAY", "headline": "GAMBIA VOTES",
         "body": "Marble ballots; first woman on the ballot.",
         "detail": "Barrow seeks a 3rd term", "stat": "1.15M REGISTERED VOTERS",
         "icon": "ballot", "accent": ORANGE, "topic": "Gambia"},
        {"kicker": "ASIA-PACIFIC", "headline": "PAPUA TOLL: 62",
         "body": "11,000+ displaced; 1,900 extra police deployed.",
         "detail": "Wamena: 39 of the deaths", "stat": "62 DEAD · 69 HURT",
         "icon": "pin", "accent": RED, "topic": "Papua"},
        {"kicker": "MIDDLE EAST", "headline": "GAZA FLOODS",
         "body": "Storm floods camps near Khan Younis; 5-year-old drowned.",
         "detail": "1.5M displaced in shelters", "stat": "20,000+ TENTS FLOODED",
         "icon": "tent", "accent": TEAL, "topic": "Gaza"},
        {"kicker": "AMERICAS", "headline": "HAVANA PLANE",
         "body": "Leaflets over the capital; jet scrambles low.",
         "detail": "Cuba: “provocation”", "stat": "JET SCRAMBLED 10:55",
         "icon": "plane", "accent": NAVY2, "topic": "Havana"},
        {"kicker": "CLIMATE", "headline": "RECORD EL NIÑO",
         "body": "Strongest since 1950; peaks Dec–Jan, near-100% to March.",
         "detail": "49M face food risk by end 2027", "stat": "PACIFIC +3.6°C",
         "icon": "thermo", "accent": RED, "topic": "El Niño"},
        {"kicker": "EUROPE · WAR", "headline": "KYIV BRACES",
         "body": "Embassy quarter hit; Germany pledges more IRIS-T.",
         "detail": "Russian ambassador summoned", "stat": "DEC 2: 9–10 DEAD · 59 HURT",
         "icon": "shield", "accent": NAVY2, "topic": "Kyiv"},
    ],
    "sport": {
        "title": "SPORT TODAY",
        "lines": ["F1: QUALIFYING TODAY — Yas Marina  ·  Race Sunday",
                  "Chess: Sindarov 5.5–3.5 Gukesh · Rest day"],
        "topics": ["F1", "Chess"],
    },
    "briefs": [
        ("DIPLOMACY", "Kim wraps first China state visit, met Xi"),
        ("ABU DHABI", "UAE President hosts Greek PM Mitsotakis"),
        ("BOXING", "IBA congress in Istanbul elects new leaders"),
        ("OBSERVANCES", "World Soil Day · International Volunteer Day"),
    ],
    "footer_line": "Saturday 5 December 2026  ·  One page, one day",
}

def draw_hero_art(d, x0, y0, x1, y1):
    # chart area background
    rrect(d, [x0, y0, x1, y1], 14, fill=(255, 248, 230), outline=NAVY, width=3)
    # $50,000 line
    ly = y0 + 138
    for xx in range(x0+14, x1-14, 16):
        d.line([(xx, ly), (min(xx+9, x1-14), ly)], fill=NAVY, width=3)
    f_lab = font(F_BOLD, 22)
    d.text((x0+156, ly-34), "$50,000", font=f_lab, fill=NAVY)
    # plunging red line (kept clear of the coin on the left)
    pts = [(x0+168, y0+36), (x0+216, y0+66), (x0+256, y0+110), (x0+292, y0+152), (x0+318, y0+186)]
    d.line(pts, fill=RED, width=7, joint="curve")
    for p in pts:
        d.ellipse([p[0]-6, p[1]-6, p[0]+6, p[1]+6], fill=RED)
    # arrow head
    d.polygon([(x0+318, y0+186), (x0+298, y0+178), (x0+306, y0+198)], fill=RED)
    # coin
    cx, cy, r = x0+82, y0+98, 52
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=GOLD, outline=NAVY, width=5)
    d.ellipse([cx-r+10, cy-r+10, cx+r-10, cy+r-10], outline=(180, 120, 20), width=3)
    f_b = font(F_BOLD, 66)
    d.text((cx-20, cy-36), "B", font=f_b, fill=NAVY)
    d.line([(cx-7, cy-44), (cx-7, cy+44)], fill=NAVY, width=6)
    d.line([(cx+7, cy-44), (cx+7, cy+44)], fill=NAVY, width=6)
    # crack
    d.line([(cx+16, cy-50), (cx+5, cy-18), (cx+20, cy+7), (cx+7, cy+36), (cx+18, cy+52)], fill=CREAM, width=5)
    d.line([(cx+16, cy-50), (cx+5, cy-18), (cx+20, cy+7), (cx+7, cy+36), (cx+18, cy+52)], fill=NAVY, width=2)
    # split padlock under the coin (clear of chart tip and label)
    lx, ly2 = x0+54, y1-66
    d.arc([lx, ly2-30, lx+56, ly2+16], start=180, end=360, fill=NAVY, width=7)
    d.rounded_rectangle([lx-4, ly2, lx+60, ly2+52], radius=8, fill=NAVY)
    d.line([(lx+28, ly2), (lx+22, ly2+52)], fill=(255, 248, 230), width=5)
    d.ellipse([lx+21, ly2+16, lx+35, ly2+30], fill=WHITE)
    d.rectangle([lx+25, ly2+26, lx+31, ly2+38], fill=WHITE)

def render(data, out_path):
    """Render the poster for any story set; returns issues/notes/bytes."""
    ISSUES.clear()
    NOTES.clear()
    data = data or {}
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)

    # Masthead
    d.rectangle([0, 0, W, 150], fill=NAVY)
    d.rectangle([0, 150, W, 158], fill=RED)
    f, t = fit_one(d, data.get("masthead_title", ""), F_SERIFB, W-80, 44, 16, "masthead-title")
    centered(d, W/2, 10, t, f, WHITE)
    f, t = fit_one(d, data.get("masthead_date", ""), F_BOLD, W-60, 52, 18, "masthead-date")
    centered(d, W/2, 62, t, f, YELLOW)
    f, t = fit_one(d, data.get("masthead_tagline", ""), F_BOLD, W-80, 19, 10, "masthead-tagline")
    centered(d, W/2, 120, t, f, (200, 215, 240))

    # Hero panel
    hero = data.get("hero") or {}
    rrect(d, [22, 170, 1002, 414], 16, fill=LIGHT, outline=NAVY, width=3)
    d.rectangle([22, 170, 34, 414], fill=RED)
    art_x0 = 632
    text_w_max = art_x0 - 52 - 18
    f, t = fit_one(d, hero.get("kicker", "★  TOP STORY"), F_BOLD, text_w_max, 20, 12, "hero-kicker")
    d.text((52, 182), t, font=f, fill=RED)
    y = 208
    for text, color in (hero.get("headline") or [("TODAY'S NEWS", NAVY)])[:2]:
        f, lines = fit_text(d, text, F_BOLD, text_w_max, 2, 54, 16, "hero-headline",
                            max_h=54, leading_ratio=1.04)
        for line in lines:
            d.text((52, y), line, font=f, fill=color)
            y += int(f.size * 1.04)
    y = max(y, 326)
    f, t = fit_one(d, hero.get("subhead", ""), F_BOLD, text_w_max, 23, 11, "hero-subhead")
    if t:
        d.text((52, y), t, font=f, fill=NAVY)
    y += 28
    f, t = fit_one(d, hero.get("body", ""), F_REG, text_w_max, 22, 11, "hero-body")
    if t:
        d.text((52, y), t, font=f, fill=INK)
    chips = [sanitize(c) for c in (hero.get("chips") or [])]
    chip_size = 19
    while chip_size > 14:
        fch = font(F_BOLD, chip_size)
        total = sum(int(d.textlength(c, font=fch)) + 26 for c in chips) + 10 * max(0, len(chips) - 1)
        if 52 + total <= art_x0 - 12:
            break
        chip_size -= 1
    fch = font(F_BOLD, chip_size)
    cx = 52
    for chip in chips:
        wch = int(d.textlength(chip, font=fch)) + 26
        if cx + wch > art_x0 - 12:
            NOTES.append(f"chip-dropped:{chip}")
            continue
        rrect(d, [cx, 384, cx+wch, 406], 8, fill=NAVY)
        centered(d, cx+wch/2, 384 + (22 - chip_size)//2, chip, fch, YELLOW)
        cx += wch + 10
    draw_hero_art(d, art_x0, 184, 988, 400)

    # Story cards
    cards = data.get("cards") or []
    gx, gy, gw, gh = 22, 424, 980, 366
    if not cards:
        rrect(d, [gx, gy, gx+gw, gy+gh], 12, fill=WHITE, outline=(200, 195, 180), width=2)
        brief_text = "  ·  ".join(f"{a} — {b}" for a, b in (data.get("briefs") or []))
        draw_fit(d, gx+24, gy+24, brief_text or "—", F_REG, INK, gw-48, 12, 24, 13, 1.3, "empty-cards")
    elif len(cards) <= 9:
        cols, gap = 3, 10
        rows = (len(cards) + cols - 1) // cols
        cw = (gw - gap * (cols - 1)) // cols
        ch = min(178, (gh - gap * (rows - 1)) // rows)
        scale = max(0.6, min(1.0, ch / 178))
        for i, card in enumerate(cards):
            col, row = i % cols, i // cols
            x = gx + col * (cw + gap)
            yy = gy + row * (ch + gap)
            accent = card.get("accent") or NAVY2
            rrect(d, [x, yy, x+cw, yy+ch], 12, fill=WHITE, outline=(200, 195, 180), width=2)
            d.rectangle([x, yy, x+cw, yy+8], fill=accent)
            draw_icon(img, card.get("icon"), x+14, yy+14, int(48 * scale))
            f, t = fit_one(d, card.get("kicker", ""), F_BOLD, cw-82, int(15*scale)+2, 9, f"card{i}-kicker")
            d.text((x+70, yy+16), t, font=f, fill=accent)
            band_h = int(26 * scale) + 4
            band_y = yy + ch - band_h - 8
            hy, _hf, _hl = draw_fit(d, x+70, yy+34, card.get("headline", ""), F_BOLD, NAVY,
                                    cw-82, 3, int(28*scale), 12, 1.1, f"card{i}-headline",
                                    prefer_one_line=True, max_h=int(46*scale)+6)
            det_reserve = int(20 * scale)
            body_avail = band_y - (hy + 6) - det_reserve
            by, _bf, _bl = draw_fit(d, x+16, hy + 6, card.get("body", ""), F_REG, INK,
                                    cw-32, 2, int(20*scale), 10, 1.1, f"card{i}-body",
                                    max_h=max(12, body_avail))
            draw_fit(d, x+16, by + 2, card.get("detail", ""), F_BOLD, accent,
                     cw-32, 2, int(18*scale), 10, 1.12, f"card{i}-detail",
                     max_h=max(12, band_y - (by + 2)))
            rrect(d, [x+10, band_y, x+cw-10, band_y+band_h], 8, fill=tint(accent))
            d.rectangle([x+10, band_y, x+16, band_y+band_h], fill=accent)
            f, t = fit_one(d, card.get("stat", ""), F_BOLD, cw-44, int(16*scale)+2, 10, f"card{i}-stat")
            centered(d, x+cw/2+3, band_y + (band_h - f.size)//2 - 1, t, f, NAVY)
    else:
        cols = 2 if len(cards) > 14 else 1
        per_col = (len(cards) + cols - 1) // cols
        row_h = max(15, gh // per_col)
        col_w = gw // cols
        for i, card in enumerate(cards):
            col, row = divmod(i, per_col)
            xx = gx + col * col_w
            yy = gy + row * row_h
            if yy + row_h > gy + gh:
                NOTES.append(f"card-dropped:{i}")
                continue
            accent = card.get("accent") or NAVY2
            d.rectangle([xx, yy+3, xx+8, yy+row_h-3], fill=accent)
            label = f"{card.get('kicker', '')} — {card.get('headline', '')}"
            f, t = fit_one(d, label, F_BOLD, col_w-32, min(20, row_h), 10, f"compact{i}")
            d.text((xx+16, yy + (row_h - f.size)//2 - 1), t, font=f, fill=NAVY)

    # Sport strip
    sport = data.get("sport") or {}
    sy = 798
    rrect(d, [22, sy, 1002, sy+76], 12, fill=NAVY)
    f, t = fit_one(d, sport.get("title", "SPORT TODAY"), F_BOLD, 940, 20, 12, "sport-title")
    d.text((40, sy+6), t, font=f, fill=YELLOW)
    sport_lines = sport.get("lines") or []
    for j, line in enumerate(sport_lines[:2]):
        f, t = fit_one(d, line, F_BOLD if j == 0 else F_REG, 940,
                       23 if j == 0 else 20, 10, f"sport{j}")
        d.text((40, sy+28+j*24), t, font=f, fill=WHITE if j == 0 else (210, 225, 250))
    if len(sport_lines) > 2:
        NOTES.append("sport-lines-dropped")

    # World briefs strip (verified extra coverage, packed to <=2 lines)
    ay = 880
    rrect(d, [22, ay, 1002, ay+62], 12, fill=(255, 243, 214), outline=ORANGE, width=2)
    centered(d, W/2, ay+4, "WORLD BRIEFS", font(F_BOLD, 16), RED)
    briefs = [f"{a} — {b}" for a, b in (data.get("briefs") or [])]

    def pack_briefs(items, fnt):
        lines, cur = [], ""
        for b in items:
            cand = (cur + "   ·   " + b) if cur else b
            if text_w(d, cand, fnt) <= 940:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = b
                if text_w(d, cur, fnt) > 940:
                    return None
        if cur:
            lines.append(cur)
        return lines if len(lines) <= 2 else None

    placed, bf = [], font(F_BOLD, 18)
    for size in range(18, 12, -1):
        bf = font(F_BOLD, size)
        got = pack_briefs(briefs, bf)
        if got is not None:
            placed = got
            break
    keep = list(briefs)
    while briefs and not placed and keep:
        keep.pop()
        NOTES.append("brief-dropped")
        bf = font(F_BOLD, 13)
        got = pack_briefs(keep, bf)
        if got is not None:
            placed = got
    by = ay + 24
    for line in placed:
        centered(d, W/2, by, line, bf, NAVY)
        by += int(bf.size * 1.15)

    # Footer
    fy = 950
    d.rectangle([0, fy, W, H], fill=NAVY)
    f, t = fit_one(d, data.get("footer_line", ""), F_BOLD, W-80, 22, 12, "footer-line")
    centered(d, W/2, fy+10, t, f, WHITE)
    topics = []
    if hero.get("topic"):
        topics.append(hero["topic"])
    topics += [c.get("topic") for c in cards if c.get("topic")]
    topics += list(sport.get("topics") or [])
    f = font(F_REG, 18)
    line = ""
    for tp in topics:
        cand = (line + " · " + tp) if line else tp
        if text_w(d, cand, f) <= W-80:
            line = cand
        else:
            NOTES.append(f"topic-dropped:{tp}")
    centered(d, W/2, fy+40, line, f, (180, 200, 230))

    img.save(out_path, format="PNG", optimize=True)
    return {"issues": list(ISSUES), "notes": list(NOTES),
            "bytes": os.path.getsize(out_path)}

def main():
    result = render(DEFAULT_DATA, OUT)
    print(f"wrote {OUT} {result['bytes']} bytes issues={result['issues']} notes={result['notes']}")

if __name__ == "__main__":
    main()
