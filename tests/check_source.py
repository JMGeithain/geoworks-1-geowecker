#!/usr/bin/env python3
"""Statischer Check der NASM-Quelle ohne SDK-Ausführung.

Prüft: definierte vs. referenzierte Labels, doppelte Labels,
80186+-Instruktionen (Ziel ist 8086) und die DGROUP-Belegung.
Ersetzt weder NASM noch den SDK-Build.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "geowecker.nasm").read_text(encoding="utf-8")
lines = src.splitlines()

defined = {}
current_global = None
errors = []
for nr, line in enumerate(lines, 1):
    code = line.split(";")[0].rstrip()
    m = re.match(r"^([A-Za-z_][\w]*):", code)
    if m:
        current_global = m.group(1)
        if current_global in defined:
            errors.append(f"Zeile {nr}: Label {current_global} doppelt")
        defined[current_global] = nr
        continue
    m = re.match(r"^\s*(\.[\w]+):", code)
    if m and current_global:
        name = current_global + m.group(1)
        if name in defined:
            errors.append(f"Zeile {nr}: Label {name} doppelt")
        defined[name] = nr

current_global = None
for nr, line in enumerate(lines, 1):
    code = line.split(";")[0].rstrip()
    m = re.match(r"^([A-Za-z_][\w]*):", code)
    if m:
        current_global = m.group(1)
    for target in re.findall(r"\b(?:call|jmp|je|jne|jz|jnz|jb|jae|ja|jbe|jc|jnc)\s+(\.?[A-Za-z_][\w]*)", code):
        name = current_global + target if target.startswith(".") else target
        if name not in defined:
            errors.append(f"Zeile {nr}: Sprungziel {target} nicht definiert")

for nr, line in enumerate(lines, 1):
    code = line.split(";")[0]
    if re.search(r"\bpush\s+(word|byte)\s+-?\d", code):
        errors.append(f"Zeile {nr}: push imm ist kein 8086-Befehl")
    if re.search(r"\b(shl|shr|sar|rol|ror)\s+\w+,\s*[2-9]\b", code):
        errors.append(f"Zeile {nr}: Shift mit Immediate >1 ist kein 8086-Befehl")
    if re.search(r"\b(pusha|popa|enter|leave|movzx|movsx|imul\s+\w+,\s*\w+,\s*-?\d)", code):
        errors.append(f"Zeile {nr}: Instruktion nicht auf 8086 verfügbar")

# DGROUP-Belegung aus den ST_-Defines lesen
offsets = {}
for name, value in re.findall(r"%define\s+(ST_\w+)\s+0x([0-9a-fA-F]+)", src):
    offsets[name] = int(value, 16)
if offsets:
    lo, hi = min(offsets.values()), max(offsets.values())
    if lo < 0x88 or hi > 0xFF:
        errors.append(f"DGROUP-Belegung {lo:#x}..{hi:#x} außerhalb 088h..0FFh")

# Nur dokumentierte Kernel-Ordinale?
documented = {149, 169, 184, 211, 212, 330, 336, 355, 359, 366, 440, 446, 447, 489}
used = {int(n) for n in re.findall(r"KCALL\s+(\d+)", src)}
undocumented = used - documented
if undocumented:
    errors.append(f"Nicht dokumentierte KCALL-Ordinale: {sorted(undocumented)}")

# Systemschrift Berkeley statt eigener Pixel-Schrift?
if "0x0202" not in src:
    errors.append("Berkeley Font-ID 0202h fehlt")
for ordinal in (330, 359, 366):
    if ordinal not in used:
        errors.append(f"Systemschrift-Ordinal {ordinal} wird nicht benutzt")
if "glyphs:" in src:
    errors.append("Eigene 5x7-Glyphentabelle noch vorhanden")
# Teil-Neuzeichnung im Tick statt Vollbild?
if "redraw_partial" not in src or "RD_CLOCK_SEC" not in src:
    errors.append("Teil-Neuzeichnung (redraw_partial) fehlt")
# Timer-Modul und abgerundete Modulfelder vorhanden?
for needle in ("update_timer", "act_timer_toggle", "draw_timer",
               "RD_TIMER", "draw_round_panel", "ST_DROUND"):
    if needle not in src:
        errors.append(f"Timer/Rundung: {needle} fehlt")
# Schriftgroesse eigenes Byte, kein 4-Bit-Packen (Squad-Fehler)
if "ST_FSIZE    0xf9" not in src:
    errors.append("ST_FSIZE ist kein eigenes Byte bei 0F9h")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"OK: {len(defined)} Labels, KCALL-Ordinale {sorted(used)}, "
      f"DGROUP {min(offsets.values()):#x}..{max(offsets.values()):#x}")
