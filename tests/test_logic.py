#!/usr/bin/env python3
"""Host-Tests der Logik, die geowecker.nasm in 8086-Assembler umsetzt.

Dies ist ein Modell der Zustandslogik (Wecker, Stoppuhr, Timer, 7-Segment,
Layout-Skalierung), kein Lauf des GEOS-Programms. Es prueft die
Rechenvorschriften, die in der Assemblerquelle von Hand umgesetzt sind.
"""
import pathlib
import re
import unittest

SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F]
DAY_CS = 8640000  # Hundertstel pro Tag, 0x83D600


def now_cs(h, m, s, centi):
    return ((h * 60 + m) * 60 + s) * 100 + centi


def split_cs(total):
    centi, total = total % 100, total // 100
    sec, total = total % 60, total // 60
    minute, hour = total % 60, total // 60
    return hour, minute, sec, centi


def elapsed(accum, start, now, running):
    if not running:
        return accum
    diff = now - start
    if diff < 0:
        diff += DAY_CS
    return accum + diff


def adjust(hour, minute, field, delta):
    if field == 0:
        hour = (hour + delta) % 24
    else:
        minute = (minute + delta) % 60
    return hour, minute


def snooze(hour, minute):
    minute += 5
    if minute >= 60:
        minute -= 60
        hour = (hour + 1) % 24
    return hour, minute


# Geschaetzte Berkeley-Zeichenbreiten in Prozent der Punktgroesse,
# wie width_caps/char_width_pct in geowecker.nasm.
WIDTH_CAPS = [67, 67, 72, 72, 61, 56, 72, 72, 33, 39, 67, 61, 89,
              72, 72, 56, 72, 67, 67, 61, 72, 67, 94, 67, 67, 61]
WIDTH_PUNCT = {" ": 25, ".": 25, ",": 25, ":": 28, "/": 28, "-": 33,
               "!": 33, "(": 33, ")": 33, "+": 56, "<": 56, ">": 56,
               "=": 56}


def text_width(text, fsize):
    total = 0
    for ch in text:
        if "A" <= ch <= "Z":
            total += WIDTH_CAPS[ord(ch) - 65]
        elif ch.isdigit():
            total += 50
        else:
            total += WIDTH_PUNCT.get(ch, 50)
    return total * fsize // 100


def layout(width, height):
    """Spiegelt die Maßformeln aus draw_all/geom_digits."""
    tscale = max(9, min(22, min(width // 40, height // 24)))  # Punktgroesse
    margin = max(6, width // 20)
    dw = width // 9
    dh = min(height * 26 // 100, dw * 2)
    dw_s = dw * 3 // 5
    colon = dw // 3
    gap = dw // 6
    total = 4 * dw + 2 * dw_s + 2 * colon + 7 * gap
    return tscale, margin, dw, dh, total


class TimerModel:
    """Spiegelt update_timer/act_timer_* aus geowecker.nasm."""

    def __init__(self, h=0, m=5, sec=0):
        self.set_hms = [h, m, sec]
        self.state = 0  # 0 bereit, 1 laeuft, 2 Pause, 3 fertig
        self.accum = 0
        self.start = 0
        self.left = self.set_cs()

    def set_cs(self):
        h, m, sec = self.set_hms
        return ((h * 60 + m) * 60 + sec) * 100

    def adjust(self, field, delta):
        limits = [24, 60, 60]
        self.set_hms[field] = (self.set_hms[field] + delta) % limits[field]
        self.state = 0
        self.accum = 0
        self.left = self.set_cs()

    def update(self, now):
        if self.state == 3:
            self.left = 0
        elif self.state == 1:
            diff = now - self.start
            if diff < 0:
                diff += DAY_CS
            total = self.accum + diff
            if total >= self.set_cs():
                self.state = 3
                self.accum = self.set_cs()
                self.left = 0
            else:
                self.left = self.set_cs() - total
        else:
            self.left = max(0, self.set_cs() - self.accum)
        return self.left

    def toggle(self, now):
        self.update(now)
        if self.state == 3:
            self.reset(now)
        elif self.state == 1:
            self.accum = self.set_cs() - self.left
            self.state = 2
            self.update(now)
        elif self.left > 0:
            self.start = now
            self.state = 1
            self.update(now)

    def reset(self, now=0):
        self.state = 0
        self.accum = 0
        self.update(now)

    def display(self):
        if self.left == 0:
            return (0, 0, 0)
        h, m, sec, _ = split_cs(self.left + 99)  # aufrunden
        if h >= 24:
            return (23, 59, 59)
        return (h, m, sec)


class LogicTest(unittest.TestCase):
    def test_day_constant(self):
        self.assertEqual(DAY_CS, 0x83D600)
        self.assertEqual(now_cs(23, 59, 59, 99), DAY_CS - 1)

    def test_split(self):
        self.assertEqual(split_cs(now_cs(9, 58, 49, 37)), (9, 58, 49, 37))
        self.assertEqual(split_cs(0), (0, 0, 0, 0))

    def test_stopwatch_across_midnight(self):
        start = now_cs(23, 59, 50, 0)
        now = now_cs(0, 0, 10, 50)
        self.assertEqual(split_cs(elapsed(0, start, now, True)), (0, 0, 20, 50))

    def test_stopwatch_pause_accumulates(self):
        accum = now_cs(0, 1, 0, 0)
        start = now_cs(12, 0, 0, 0)
        now = now_cs(12, 0, 30, 0)
        self.assertEqual(split_cs(elapsed(accum, start, now, True)), (0, 1, 30, 0))
        self.assertEqual(elapsed(accum, start, now, False), accum)

    def test_alarm_adjust_wraps(self):
        self.assertEqual(adjust(23, 59, 0, 1), (0, 59))
        self.assertEqual(adjust(0, 0, 0, -1), (23, 0))
        self.assertEqual(adjust(7, 59, 1, 1), (7, 0))
        self.assertEqual(adjust(7, 0, 1, -1), (7, 59))

    def test_snooze_wraps(self):
        self.assertEqual(snooze(6, 55), (7, 0))
        self.assertEqual(snooze(23, 58), (0, 3))

    def test_alarm_fires_once_per_minute(self):
        fired = (None, None)
        rings = 0
        for sec in range(60):
            if (7, 0) != fired:
                fired = (7, 0)
                rings += 1
        self.assertEqual(rings, 1)

    def test_segments(self):
        # a=1 b=2 c=4 d=8 e=16 f=32 g=64
        self.assertEqual(SEG[8], 0x7F)
        self.assertEqual(SEG[0], 0x3F)  # ohne Mittelbalken
        self.assertEqual(SEG[1], 0x06)  # nur rechte Balken

    def test_layout_scales_and_fits(self):
        for width, height in [(320, 230), (480, 340), (640, 460),
                              (800, 600), (1024, 768)]:
            tscale, margin, dw, dh, total = layout(width, height)
            self.assertLessEqual(total, width - 2 * margin,
                                 f"Uhr zu breit bei {width}x{height}")
            self.assertGreaterEqual(dw, 30)
            self.assertGreater(dh, dw)  # LED-Ziffern sind hoeher als breit
        small = layout(320, 230)
        large = layout(1024, 768)
        self.assertLess(small[2], large[2])   # Ziffern wachsen mit dem Fenster
        self.assertLess(small[0], large[0])   # Punktgroesse ebenfalls
        self.assertEqual(layout(320, 230)[0], 9)
        self.assertEqual(layout(640, 460)[0], 16)
        self.assertEqual(layout(800, 600)[0], 20)
        self.assertEqual(layout(1024, 768)[0], 22)

    def test_berkeley_text_fits(self):
        # Status, Schaltflaechen und Wochentage passen in ihre Felder.
        for width, height in [(320, 230), (640, 460), (800, 600),
                              (1024, 768)]:
            fsize, margin, dw, dh, total = layout(width, height)
            self.assertLess(text_width("WECKER STELLEN 07:00", fsize),
                            width - 2 * margin)
            self.assertLess(text_width("KEIN WECKER", fsize),
                            width - 2 * margin)
            button_w = (width - 2 * margin) // 4 - 4
            for label in ["WECKER", "EIN/AUS", "TIMER", "T-START",
                          "T-PAUSE", "T-WEITER", "START", "STOPP",
                          "RUNDE", "SW-NULL", "T-NULL", "STD/MIN",
                          "FELD", "FERTIG", "+5 MIN"]:
                self.assertLess(text_width(label, fsize), button_w,
                                f"{label} zu breit bei {width}x{height}")
            slot = (width - 2 * margin) // 7
            self.assertLess(text_width("SO.", fsize), slot)
            # Modul-Geometrie (geom_module): breitere Ziffern mit
            # Paar-Abstand Breite/4 und Doppelpunkt Breite/2,
            # Ende + Hundertstel vor Rundenzeit/Status.
            sdh = dh * 2 // 5
            mod_x = margin + 16 + text_width("STOPP", fsize) * 105 // 100 \
                + fsize // 2
            status_x = width * 9 // 16
            sdw = max(8, min((status_x - mod_x - fsize - 16) // 8,
                             sdh * 3 // 4))
            block = 6 * sdw + 3 * max(3, sdw // 4) + 2 * (sdw // 2)
            self.assertLess(mod_x + block + 3 + text_width(".45", fsize),
                            status_x)
            self.assertLess(mod_x + block, status_x)
            # Ziffern nicht mehr hoch/schmal: Breite mindestens
            # 45 % der Hoehe, Paar-Abstand mindestens 3 px.
            self.assertGreaterEqual(sdw * 100, sdh * 45)
            self.assertGreaterEqual(max(3, sdw // 4), 3)
            self.assertLess(width * 9 // 16 + text_width("STELLEN", fsize),
                            width - margin)
            self.assertLess(margin + 6 + text_width("TIMER", fsize),
                            mod_x)
            # Vertikal: Timerfeld endet vor den Schaltflaechen
            digit_y = height // 8
            wy = digit_y + dh + height // 60
            dy = wy + fsize + height // 60
            sy = dy + fsize + height // 30
            sdh = dh * 2 // 5
            ty = sy + sdh + height // 60 + 8
            self.assertLess(ty + sdh + 4, height - height // 6)

    def test_tick_partial_redraw_flags(self):
        # Modell der Flag-Logik in clock_tick.
        RD_SEC, RD_ALL, RD_STATUS, RD_BUTTONS, RD_WEEK, RD_SW, RD_TM = \
            1, 2, 4, 8, 16, 32, 64

        def flags(sec_changed, ring, ring_changed, min_changed,
                  hour, minute, day_changed, sw_run, tm_changed=False,
                  tm_state_changed=False):
            f = 0
            if sec_changed:
                f |= RD_SEC
                if ring:
                    f |= RD_ALL | RD_STATUS
            if ring_changed:
                f |= RD_ALL | RD_STATUS | RD_BUTTONS
            if min_changed:
                f |= RD_ALL
                if hour == 0 and minute == 0:
                    f |= RD_WEEK
            if day_changed:
                f |= RD_WEEK
            if sw_run:
                f |= RD_SW
            if tm_changed:
                f |= RD_TM
            if tm_state_changed:
                f |= RD_TM | RD_BUTTONS
            return f

        # Ruhiger Tick ohne Aenderung: gar nichts neu zeichnen
        self.assertEqual(flags(False, False, False, False, 12, 30,
                               False, False), 0)
        # Normaler Sekundenwechsel: nur Sekunden/Doppelpunkte
        self.assertEqual(flags(True, False, False, False, 12, 30,
                               False, False), RD_SEC)
        # Minutenwechsel: Uhrziffern, aber kein Status/Datum
        self.assertEqual(flags(True, False, False, True, 12, 31,
                               False, False), RD_SEC | RD_ALL)
        # Mitternacht: zusaetzlich Wochentag/Datum
        self.assertEqual(flags(True, False, False, True, 0, 0,
                               True, False),
                         RD_SEC | RD_ALL | RD_WEEK)
        # Klingelbeginn: Status + Schaltflaechen + Ziffern
        self.assertEqual(flags(True, True, True, True, 7, 0,
                               False, False),
                         RD_SEC | RD_ALL | RD_STATUS | RD_BUTTONS)
        # Laufende Stoppuhr: nur ihre Ziffern (plus ggf. Sekunde)
        self.assertEqual(flags(False, False, False, False, 12, 30,
                               False, True), RD_SW)
        # Timer-Sekundenwechsel: nur Timerzeile
        self.assertEqual(flags(False, False, False, False, 12, 30,
                               False, False, tm_changed=True), RD_TM)
        # Timer-Zustandswechsel: Timerzeile + Schaltflaechen
        self.assertEqual(flags(False, False, False, False, 12, 30,
                               False, False, tm_state_changed=True),
                         RD_TM | RD_BUTTONS)



    def test_timer_set_and_countdown(self):
        tm = TimerModel(0, 0, 3)
        self.assertEqual(tm.display(), (0, 0, 3))
        tm.toggle(now_cs(12, 0, 0, 0))
        self.assertEqual(tm.state, 1)
        tm.update(now_cs(12, 0, 1, 50))
        self.assertEqual(tm.left, 150)
        self.assertEqual(tm.display(), (0, 0, 2))  # aufgerundet
        tm.update(now_cs(12, 0, 3, 0))
        self.assertEqual((tm.state, tm.left, tm.display()), (3, 0, (0, 0, 0)))

    def test_timer_pause_resume_across_midnight(self):
        tm = TimerModel(0, 1, 0)
        tm.toggle(now_cs(23, 59, 30, 0))
        tm.toggle(now_cs(23, 59, 50, 0))       # Pause nach 20 s
        self.assertEqual((tm.state, tm.left), (2, 4000))
        tm.update(now_cs(0, 5, 0, 0))          # Pause: keine Aenderung
        self.assertEqual(tm.left, 4000)
        tm.toggle(now_cs(0, 5, 0, 0))          # Weiter
        tm.update(now_cs(0, 5, 39, 99))
        self.assertEqual(tm.state, 1)
        tm.update(now_cs(0, 5, 40, 0))
        self.assertEqual(tm.state, 3)

    def test_timer_adjust_wraps_and_reset(self):
        tm = TimerModel(23, 59, 59)
        tm.adjust(0, 1)
        self.assertEqual(tm.set_hms, [0, 59, 59])
        tm.adjust(1, 1)
        tm.adjust(2, 1)
        self.assertEqual(tm.set_hms, [0, 0, 0])
        tm.toggle(now_cs(12, 0, 0, 0))         # 00:00:00 startet nicht
        self.assertEqual(tm.state, 0)
        tm.adjust(1, -1)
        self.assertEqual(tm.set_hms, [0, 59, 0])
        tm.toggle(now_cs(12, 0, 0, 0))
        tm.update(now_cs(12, 0, 10, 0))
        tm.reset()
        self.assertEqual((tm.state, tm.display()), (0, (0, 59, 0)))

    def test_timer_ack_after_done(self):
        tm = TimerModel(0, 0, 1)
        tm.toggle(now_cs(12, 0, 0, 0))
        tm.update(now_cs(12, 0, 1, 0))
        self.assertEqual(tm.state, 3)
        tm.toggle(now_cs(12, 0, 5, 0))         # Quittieren
        self.assertEqual((tm.state, tm.display()), (0, (0, 0, 1)))

    def test_keyboard_debounce_press_release(self):
        # GeoWorks liefert Druck UND Loslassen als Zeichen: dieselbe
        # Taste <35 Hundertstel wird nur einmal angenommen, sonst
        # schalten T/P/W/E/Leertaste doppelt (Johannes' Test).
        def accepted(events):
            last_key, last_cs, out = None, 0, []
            for key, cs in events:
                if key == last_key and 0 <= cs - last_cs < 35:
                    continue
                last_key, last_cs = key, cs
                out.append(key)
            return out
        # T: Druck+Loslassen = einmal Stellmodus oeffnen
        self.assertEqual(accepted([("T", 0), ("T", 12)]), ["T"])
        # P: Druck+Loslassen = einmal Start (nicht Start+Pause)
        self.assertEqual(accepted([("P", 0), ("P", 15)]), ["P"])
        # Bewusstes zweites P nach 0,5 s pausiert
        self.assertEqual(accepted([("P", 0), ("P", 12), ("P", 62),
                                   ("P", 74)]), ["P", "P"])
        # Andere Taste sofort danach geht durch (X nach P)
        self.assertEqual(accepted([("P", 0), ("X", 5)]), ["P", "X"])
        # W/E/Leertaste/R/Z/S gleiche Fehlerklasse, gleiche Regel
        for key in "WE RZ S".replace(" ", ""):
            self.assertEqual(accepted([(key, 0), (key, 10)]), [key])
        src = (pathlib.Path(__file__).resolve().parent.parent
               / "geowecker.nasm").read_text()
        self.assertIn("ST_LASTKEY", src)
        self.assertIn("cmp ax,35", src)

    def test_module_digits_rounded_and_spaced(self):
        src = (pathlib.Path(__file__).resolve().parent.parent
               / "geowecker.nasm").read_text()
        # Gestufte Segmentenden + groessere Fuge + Paar-Abstand/4
        self.assertIn("hseg:", src)
        self.assertIn(".round:", src)
        self.assertIn("geom_module:", src)
        # Datum als ein Text (keine gesperrte Laufweite)
        self.assertIn("ST_DATEBUF", src)
        date = src.split("deutsche Reihenfolge")[1].split("geom_module")[0]
        self.assertNotIn("str_comma_space", date)
        self.assertNotIn("str_dot_space", date)

    def test_icon_transparent_blue_gray_red(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        rows = [r for r in (root / "icon.txt").read_text().splitlines() if r]
        self.assertEqual((len(rows[0]), len(rows)), (64, 40))
        flat = "".join(rows)
        self.assertGreater(flat.count("."), 400)      # transparenter Grund
        for ch in "bB":                                # Blau
            self.assertIn(ch, flat)
        for ch in "glw":                               # Grau/Zifferblatt
            self.assertIn(ch, flat)
        for ch in "Rr":                                # Rot
            self.assertIn(ch, flat)
        self.assertNotIn("k", flat)                    # kein schwarzer Block
        manifest = (root / "project.json").read_text()
        self.assertIn('"long_name": "GeoWecker"', manifest)
        self.assertIn('"name": "g1wecker"', manifest)
        self.assertIn('"token": "G1GW"', manifest)

    def test_weekday_order_and_german_date(self):
        # Woche beginnt Montag; ST_DOW (DOS) ist 0=So..6=Sa, die
        # Anzeigeposition daher (dow+6)%7: Mo=0, Sa=5, So=6.
        names = ["MO.", "DI.", "MI.", "DO.", "FR.", "SA.", "SO."]
        self.assertEqual(names[(1 + 6) % 7], "MO.")
        self.assertEqual(names[(6 + 6) % 7], "SA.")
        self.assertEqual(names[(0 + 6) % 7], "SO.")
        src = (pathlib.Path(__file__).resolve().parent.parent
               / "geowecker.nasm").read_text()
        table = src.split("weekday_names:")[1].split("month_names:")[0]
        self.assertEqual(re.findall(r'db "([A-Z]{2}\.)"', table), names)
        # Datum deutsch: Wochentag, Tag mit Punkt, Monat, Jahr --
        # die Tageszahl wird vor dem Monatsnamen gezeichnet.
        date = src.split("deutsche Reihenfolge")[1].split("draw_stopwatch")[0]
        self.assertLess(date.index("mov al,[ST_DAY]"),
                        date.index("add si,month_names"))
        self.assertIn("SA., 12. DEZ. 2026", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
