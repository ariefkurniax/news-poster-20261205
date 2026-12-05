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

def main():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)

    # Masthead
    d.rectangle([0, 0, W, 150], fill=NAVY)
    d.rectangle([0, 150, W, 158], fill=RED)
    centered(d, W/2, 10, "THE WORLD IN ONE PAGE", font(F_SERIFB, 44), WHITE)
    centered(d, W/2, 62, "SATURDAY  ·  5 DECEMBER 2026", font(F_BOLD, 52), YELLOW)
    centered(d, W/2, 120, "FRONT PAGE  —  WHAT HAPPENED TODAY", font(F_BOLD, 19), (200, 215, 240))

    # Hero panel (fixed internal slots so nothing can collide)
    rrect(d, [22, 170, 1002, 414], 16, fill=LIGHT, outline=NAVY, width=3)
    d.rectangle([22, 170, 34, 414], fill=RED)
    d.text((52, 182), "★  TOP STORY  ·  MONEY & TECH", font=font(F_BOLD, 20), fill=RED)
    d.text((52, 208), "BITCOIN BREAKS", font=font(F_BOLD, 54), fill=NAVY)
    d.text((52, 264), "$50,000", font=font(F_BOLD, 54), fill=RED)
    d.text((52, 326), "$49,752 · down 7.4% · first since Aug 2024", font=font(F_BOLD, 23), fill=NAVY)
    d.text((52, 354), "Quantum warning shakes crypto · Fear 3/100", font=font(F_REG, 22), fill=INK)
    # big stat chips
    chips = [("−19% / week", ""), (">60% off peak", ""), ("PQ plan: Jan 2027", "")]
    cx = 52
    for big, _small in chips:
        fch = font(F_BOLD, 19)
        wch = int(d.textlength(big, font=fch)) + 26
        rrect(d, [cx, 384, cx+wch, 406], 8, fill=NAVY)
        centered(d, cx+wch/2, 387, big, fch, YELLOW)
        cx += wch + 10
    draw_hero_art(d, 632, 184, 988, 400)

    # Story cards 3 cols x 2 rows
    cards = [
        ("AFRICA · VOTE TODAY", "GAMBIA VOTES", "1.15M voters · 1,773 stations. Marble ballots.", "Barrow seeks 3rd term", icon_ballot, ORANGE),
        ("ASIA-PACIFIC", "PAPUA TOLL: 62", "62 dead, 69 hurt, 11,000+ displaced.", "Wamena: 39 deaths", icon_pin_flame, RED),
        ("MIDDLE EAST", "GAZA FLOODS", "20,000+ tents flooded. 5-year-old drowned.", "Near Khan Younis", icon_tent_rain, TEAL),
        ("AMERICAS", "HAVANA PLANE", "Leaflets over capital; jet scrambles.", "Cuba: “provocation”", icon_plane, NAVY2),
        ("CLIMATE", "RECORD EL NIÑO", "Strongest since 1950. Pacific +3.6°C.", "49M face food risk", icon_thermo, RED),
        ("EUROPE · WAR", "KYIV BRACES", "Embassy quarter hit. More IRIS-T pledged.", "Ambassador summoned", icon_shield, NAVY2),
    ]
    gx, gy = 22, 424
    cw, ch, gap = 320, 178, 10
    for i, (kick, head, body, detail, icon, accent) in enumerate(cards):
        col, row = i % 3, i // 3
        x = gx + col * (cw + gap)
        yy = gy + row * (ch + gap)
        rrect(d, [x, yy, x+cw, yy+ch], 12, fill=WHITE, outline=(200, 195, 180), width=2)
        d.rectangle([x, yy, x+cw, yy+8], fill=accent)
        icon(d, x+14, yy+16, 52)
        d.text((x+74, yy+18), kick, font=font(F_BOLD, 16), fill=accent)
        draw_wrapped(d, x+74, yy+38, head, font(F_BOLD, 30), NAVY, cw-86, 33)
        draw_wrapped(d, x+16, yy+102, body, font(F_REG, 21), INK, cw-32, 24)
        d.text((x+16, yy+150), detail, font=font(F_BOLD, 19), fill=accent)

    # Sport strip
    sy = 798
    rrect(d, [22, sy, 1002, sy+76], 12, fill=NAVY)
    d.text((40, sy+6), "SPORT TODAY", font=font(F_BOLD, 20), fill=YELLOW)
    d.text((40, sy+28), "F1: QUALIFYING TODAY — Yas Marina  ·  Race Sunday", font=font(F_BOLD, 23), fill=WHITE)
    d.text((40, sy+52), "Chess: Sindarov 5.5–3.5 Gukesh · Rest day", font=font(F_REG, 20), fill=(210, 225, 250))

    # Also today strip
    ay = 882
    rrect(d, [22, ay, 1002, ay+54], 12, fill=(255, 243, 214), outline=ORANGE, width=2)
    centered(d, W/2, ay+5, "ALSO TODAY", font(F_BOLD, 17), RED)
    centered(d, W/2, ay+26, "Soil Day · Volunteer Day · Boxing congress, Istanbul · Kim wraps China visit", font(F_BOLD, 20), NAVY)

    # Footer
    fy = 944
    d.rectangle([0, fy, W, H], fill=NAVY)
    centered(d, W/2, fy+12, "Saturday 5 December 2026  ·  One page, one day", font(F_BOLD, 22), WHITE)
    centered(d, W/2, fy+42, "Bitcoin · Gambia · Papua · Gaza · Havana · El Niño · Kyiv · F1 · Chess", font(F_REG, 18), (180, 200, 230))

    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} {os.path.getsize(OUT)} bytes")

if __name__ == "__main__":
    main()
