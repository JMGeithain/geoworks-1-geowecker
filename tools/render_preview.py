#!/usr/bin/env python3
"""Layout-Simulation der GeoWecker-Anzeige (kein GEOS-Screenshot).

Zeichnet mit denselben Maßformeln wie geowecker.nasm eine Vorschau für
eine kleine und eine große Fenstergröße. Texte erscheinen in einer
Serifenschrift als Ersatz für die GeoWorks-Systemschrift Berkeley
(Font-ID 0202h), die die App zur Laufzeit benutzt; die Segmente sind
abgeschrägt mit Geister-8 und Glanzkante wie in draw_digit.
Erfordert Pillow; Ausgabe: preview-320.png und preview-640.png.
"""
from PIL import Image, ImageDraw, ImageFont

SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F]
BLACK = (0, 0, 0)
GHOST = (85, 85, 85)       # Geister-8, dunkelgrau
DIM = (0, 170, 0)          # inaktiver Text / Rahmen, gruen
LED = (85, 255, 85)        # hellgruen
WHITE = (255, 255, 255)    # Glanzkante
BTN = (85, 85, 85)         # Schaltflaechen-Fuellung
HILITE = (170, 170, 170)   # Lichtkante

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def font(fsize):
    try:
        return ImageFont.truetype(SERIF, fsize)
    except OSError:
        return ImageFont.load_default()


def hseg(d, x, y, w, t, color, highlight, rounded=False):
    if rounded and t >= 4 and w > t:
        q = max(1, t // 4)
        d.rectangle((x + t // 2, y, x + w - t // 2 - 1, y + q - 1), fill=color)
        d.rectangle((x + t // 8, y + q, x + w - t // 8 - 1,
                     y + q + max(1, t // 2) - 1), fill=color)
        d.rectangle((x + t // 2, y + t - q, x + w - t // 2 - 1,
                     y + t - 1), fill=color)
        return
    if t < 4 or w <= t:
        d.rectangle((x, y, x + w - 1, y + t - 1), fill=color)
        return
    d.rectangle((x + t // 2, y, x + w - t // 2 - 1, y + t - 1), fill=color)
    cap_h = t - t // 2
    d.rectangle((x, y + t // 4, x + t // 2 - 1, y + t // 4 + cap_h - 1),
                fill=color)
    d.rectangle((x + w - t // 2, y + t // 4, x + w - 1,
                 y + t // 4 + cap_h - 1), fill=color)
    if highlight and t >= 6:
        d.rectangle((x + t // 2, y, x + w - t // 2 - 1, y), fill=WHITE)


def vseg(d, x, y, t, length, color, highlight, rounded=False):
    if rounded and t >= 4 and length > t:
        q = max(1, t // 4)
        d.rectangle((x, y + t // 2, x + q - 1,
                     y + length - t // 2 - 1), fill=color)
        d.rectangle((x + q, y + t // 8, x + q + max(1, t // 2) - 1,
                     y + length - t // 8 - 1), fill=color)
        d.rectangle((x + t - q, y + t // 2, x + t - 1,
                     y + length - t // 2 - 1), fill=color)
        return
    if t < 4 or length <= t:
        d.rectangle((x, y, x + t - 1, y + length - 1), fill=color)
        return
    d.rectangle((x, y + t // 2, x + t - 1, y + length - t // 2 - 1),
                fill=color)
    cap_w = t - t // 2
    d.rectangle((x + t // 4, y, x + t // 4 + cap_w - 1, y + t // 2 - 1),
                fill=color)
    d.rectangle((x + t // 4, y + length - t // 2,
                 x + t // 4 + cap_w - 1, y + length - 1), fill=color)
    if highlight and t >= 6:
        d.rectangle((x, y + t // 2, x, y + length - t // 2 - 1),
                    fill=WHITE)


def digit(d, x, y, w, h, value, color=LED, rounded=False):
    t = max(2, w // 8) if rounded else max(2, w // 7)
    gap = max(2, t * 3 // 4) if rounded else t // 4
    hh = h // 2
    segs = {
        1: ("h", x + gap, y, w - 2 * gap),
        64: ("h", x + gap, y + hh - t // 2, w - 2 * gap),
        8: ("h", x + gap, y + h - t, w - 2 * gap),
        32: ("v", x, y + gap, hh - 2 * gap),
        2: ("v", x + w - t, y + gap, hh - 2 * gap),
        16: ("v", x, y + hh + gap, hh - 2 * gap),
        4: ("v", x + w - t, y + hh + gap, hh - 2 * gap),
    }
    for bit, (kind, sx, sy, length) in segs.items():
        lit = bool(SEG[value] & bit)
        col = color if lit else GHOST
        if kind == "h":
            hseg(d, sx, sy, length, t, col, lit, rounded)
        else:
            vseg(d, sx, sy, t, length, col, lit, rounded)


def two(d, x, y, w, h, value, rounded=False):
    gap = max(3, w // 4) if rounded else w // 6
    digit(d, x, y, w, h, value // 10, rounded=rounded)
    digit(d, x + w + gap, y, w, h, value % 10, rounded=rounded)
    return x + 2 * w + gap


def colon(d, x, y, w, h, color=LED):
    s = max(2, w // 2)
    for dy in (h // 4, h // 2 + h // 4 - s):
        cx, cy = x + w // 4, y + dy
        if s >= 5:  # Plusform wie colon_dot
            d.rectangle((cx + 1, cy, cx + s - 2, cy + s - 1), fill=color)
            d.rectangle((cx, cy + 1, cx + s - 1, cy + s - 2), fill=color)
        else:
            d.rectangle((cx, cy, cx + s - 1, cy + s - 1), fill=color)


WIDTH_CAPS = [67, 67, 72, 72, 61, 56, 72, 72, 33, 39, 67, 61, 89,
              72, 72, 56, 72, 67, 67, 61, 72, 67, 94, 67, 67, 61]


def text_width_est(s, fsize):
    total = sum(WIDTH_CAPS[ord(c) - 65] if "A" <= c <= "Z" else 50
                for c in s)
    return total * fsize // 100 * 105 // 100


def text(d, x, y, s, fnt, color):
    d.text((x, y), s, font=fnt, fill=color)
    return x + d.textlength(s, font=fnt)


def render(width, height, path):
    img = Image.new("RGB", (width, height), BLACK)
    d = ImageDraw.Draw(img)
    margin = max(6, width // 20)
    fsize = max(9, min(22, min(width // 40, height // 24)))
    fnt = font(fsize)
    dw = width // 9
    dh = min(height * 26 // 100, dw * 2)
    digit_y = height // 8
    # Doppelrahmen
    d.rectangle((margin // 2, margin // 2, width - margin // 2 - 1,
                 height - margin // 2 - 1), outline=DIM)
    d.rectangle((margin // 2 + 2, margin // 2 + 2,
                 width - margin // 2 - 3, height - margin // 2 - 3),
                outline=BTN)
    text(d, margin, height // 24, "KEIN WECKER", fnt, DIM)
    dw_s, dh_s = dw * 3 // 5, dh * 3 // 5
    colon_w, gap = dw // 3, dw // 6
    total = 4 * dw + 2 * dw_s + 2 * colon_w + 7 * gap
    x = (width - total) // 2
    x = two(d, x, digit_y, dw, dh, 21) + gap
    colon(d, x, digit_y, colon_w, dh)
    x += colon_w + gap
    x = two(d, x, digit_y, dw, dh, 16) + gap
    y_s = digit_y + dh - dh_s
    colon(d, x, y_s, colon_w, dh_s)
    x += colon_w + gap
    two(d, x, y_s, dw_s, dh_s, 3)
    wy = digit_y + dh + height // 60
    slot = (width - 2 * margin) // 7
    for i, name in enumerate(["MO.", "DI.", "MI.", "DO.", "FR.", "SA.",
                              "SO."]):
        tw = d.textlength(name, font=fnt)
        # SA. ist die vorletzte Position (Woche beginnt Montag)
        text(d, margin + i * slot + (slot - tw) / 2, wy, name, fnt,
             LED if i == 5 else DIM)
    dy = wy + fsize + height // 60
    text(d, margin, dy, "SA., 12. DEZ. 2026", fnt, LED)
    sy = dy + fsize + height // 30
    sdh = dh * 2 // 5
    # geom_module: Platz zwischen Beschriftung und Status ausnutzen
    label_w = text_width_est("STOPP", fsize)
    mod_x = margin + 16 + label_w + fsize // 2
    status_x = width * 9 // 16
    sdw = max(8, min((status_x - mod_x - fsize - 16) // 8, sdh * 3 // 4))
    radius = max(3, min(14, (sdh + 8) // 4))
    d.rounded_rectangle((margin - 2, sy - 4, width - margin + 1,
                         sy + sdh + 3), radius=radius, outline=DIM,
                        fill=BLACK, width=2)
    d.rounded_rectangle((margin + 1, sy - 1, width - margin - 2,
                         sy + sdh), radius=max(2, radius - 3),
                        outline=BTN, width=1)
    text(d, margin + 6, sy + max(0, (sdh - fsize) // 2), "STOPP", fnt, DIM)
    sx = mod_x
    sx = two(d, sx, sy, sdw, sdh, 0, rounded=True)
    colon(d, sx, sy, sdw // 2, sdh)
    sx += sdw // 2
    sx = two(d, sx, sy, sdw, sdh, 1, rounded=True)
    colon(d, sx, sy, sdw // 2, sdh)
    sx += sdw // 2
    sx = two(d, sx, sy, sdw, sdh, 23, rounded=True)
    text(d, sx + 3, sy + sdh - fsize, ".45", fnt, LED)
    text(d, width * 9 // 16, sy + max(0, (sdh - fsize) // 2),
         "RUNDE --:--:--", fnt, DIM)
    ty = sy + sdh + height // 60 + 8
    d.rounded_rectangle((margin - 2, ty - 4, width - margin + 1,
                         ty + sdh + 3), radius=radius, outline=DIM,
                        fill=BLACK, width=2)
    d.rounded_rectangle((margin + 1, ty - 1, width - margin - 2,
                         ty + sdh), radius=max(2, radius - 3),
                        outline=BTN, width=1)
    text(d, margin + 6, ty + max(0, (sdh - fsize) // 2), "TIMER", fnt, DIM)
    tx = mod_x
    tx = two(d, tx, ty, sdw, sdh, 0, rounded=True)
    colon(d, tx, ty, sdw // 2, sdh); tx += sdw // 2
    tx = two(d, tx, ty, sdw, sdh, 5, rounded=True)
    colon(d, tx, ty, sdw // 2, sdh); tx += sdw // 2
    two(d, tx, ty, sdw, sdh, 0, rounded=True)
    text(d, width * 9 // 16, ty + max(0, (sdh - fsize) // 2),
         "BEREIT", fnt, DIM)
    by = height - height // 6
    bh = height // 15
    bgap = height // 60
    bw = (width - 2 * margin) // 4
    labels = ["WECKER", "EIN/AUS", "TIMER", "T-START",
              "START", "RUNDE", "SW-NULL", "T-NULL"]
    for i, label in enumerate(labels):
        bx = margin + (i % 4) * bw + 2
        by = height - height // 6 + (i // 4) * (bh + bgap)
        d.rectangle((bx, by, bx + bw - 5, by + bh - 1), outline=DIM,
                    fill=BTN)
        d.line((bx + 1, by + 1, bx + bw - 6, by + 1), fill=HILITE)
        d.line((bx + 1, by + 1, bx + 1, by + bh - 2), fill=HILITE)
        d.line((bx + 1, by + bh - 2, bx + bw - 6, by + bh - 2),
               fill=BLACK)
        d.line((bx + bw - 6, by + 1, bx + bw - 6, by + bh - 2),
               fill=BLACK)
        tw = d.textlength(label, font=fnt)
        text(d, bx + (bw - 4 - tw) / 2, by + max(0, (bh - fsize) // 2),
             label, fnt, LED)
    img.save(path)
    print(path, img.size)


if __name__ == "__main__":
    render(320, 230, "preview-320.png")
    render(640, 460, "preview-640.png")
