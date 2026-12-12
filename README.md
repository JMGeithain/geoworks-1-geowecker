# GeoWecker für GeoWorks 1.x

GeoWecker ist ein eigenständiges Tool für GeoWorks Ensemble 1.2,
weiterentwickelt aus „Uhr Wecker Stoppuhr“. Es verbindet große
LED-Uhrzeit, Wecker, Stoppuhr und einen neuen Countdown-Timer in einer
Anzeige. Gebaut mit Johannes' `pcgeos-1-sdk-v2`.

![GeoWecker-Vorschau](preview-640.png)

![Kleine Vorschau](preview-320.png)

Die Vorschauen sind Layout-Simulationen (keine GEOS-Screenshots);
Berkeley wird darin durch eine Serifenschrift angenähert.

## Funktionen

- Große grüne 7-Segment-LED-Uhrzeit `HH:MM:SS`, Sekunden kleiner,
  blinkender Doppelpunkt, dunkle Geister-8.
- Wochentagsreihe `MO. DI. MI. DO. FR. SA. SO.` (Woche ab Montag),
  aktueller Tag hell hervorgehoben.
- Deutsches Datum, z. B. `SA., 12. DEZ. 2026`.
- Wecker stellen, ein-/ausschalten, Schlummern (+5 Minuten),
  Piepton und Blinkanzeige beim Klingeln.
- Stoppuhr mit Hundertsteln, Runde und Nullstellung.
- **Timer (Countdown)** bis `23:59:59` mit eigenem Anzeigebereich:
  Beschriftung `TIMER`, Restzeit als LED-Ziffern `HH:MM:SS` und
  Status `BEREIT` / `LAEUFT` / `PAUSE` / `FERTIG!` / `STELLEN`.
  Start, Pause, Weiter, Zurücksetzen auf die eingestellte Zeit;
  bei Ablauf Piepton und Blinkanzeige wie beim Wecker, Quittieren
  mit beliebiger Taste oder Schaltfläche. Vorgabe: 5 Minuten.
- Stoppuhr- und Timer-Anzeige sitzen in einheitlichen Feldern mit
  **deutlich abgerundeten Ecken** (grüner Außenrand, graue Innenlinie);
  ihre LED-Segmente haben größere Fugen und wirken dadurch ebenfalls
  runder. Die große Uhrzeit behält ihren bisherigen LED-Charakter.
- Alle Texte in der Berkeley-Systemschrift (Font-ID `0202h`,
  `BERKELEY.FNT`); nur Uhrzeit/Stoppuhr/Timer sind LED-Grafik.
- Fenster klein wie bildschirmfüllend (maximiert) lesbar; Layout und
  Schriftgröße skalieren mit der Fenstergröße.
- Kein Flackern: Der Tick zeichnet nur geänderte Bereiche
  (Sekunden, Stoppuhr-/Timerziffern, Status, Schaltflächen).

## Icon

Eigenes Wecker-Symbol in Blau, Grau und Rot auf transparentem
Hintergrund: blaue Glocken und Gehäuse, graues/weißes Zifferblatt
mit Schattierung, rote Zeiger und roter Knopf, dazu Füße. Alle
Moniker-Varianten (Farbe + Mono, groß/klein) enthalten die
Transparenz-Maske, sodass im GeoManager kein schwarzer Block entsteht.

![Icon-Vorschau](icon-preview.png)

## Bedienung

Acht Schaltflächen in zwei Reihen:

| Reihe | Schaltflächen |
|---|---|
| oben | `WECKER` · `EIN/AUS` · `TIMER` · `T-START`/`T-PAUSE`/`T-WEITER` |
| unten | `START`/`STOPP` · `RUNDE` · `SW-NULL` · `T-NULL` |

Im Stellmodus wird die obere Reihe zu `-` · `+` · `STD/MIN` bzw.
`FELD` · `FERTIG`; die untere Reihe bleibt bedienbar. Beim
Weckerklingeln steht links `+5 MIN` (Schlummern), sonst `AUS`;
bei abgelaufenem Timer quittiert jede Schaltfläche (`AUS`).

Tastatur (mit Entprellung gegen Druck+Loslassen, die GeoWorks
beide als Zeichen liefert – Umschalt-Tasten wirken genau einmal):

| Taste | Wirkung |
|---|---|
| `W` | Wecker stellen (erneut: fertig) |
| `E` | Wecker ein/aus |
| `T` | Timer stellen (erneut: fertig) |
| `P` | Timer Start/Pause/Weiter (im Stellmodus: fertig + Start) |
| `X` | Timer auf eingestellte Zeit zurücksetzen |
| Leertaste | Stoppuhr Start/Stopp |
| `R` | Runde nehmen |
| `Z` | Stoppuhr zurücksetzen |
| `S` | Schlummern (+5 Minuten), nur beim Weckerklingeln |
| `+` / `-` | Wert im Stellmodus ändern |
| `H` / `M` / `S` | Feld Stunde/Minute/Sekunde wählen (Timer; Wecker: `H`/`M`) |
| Tab | Feld wechseln |
| Eingabe / Esc | Stellen beenden |

Beim Timerstellen ist das gewählte Feld hell und unterstrichen,
die übrigen Felder sind dunkler. Stellen setzt den Timer auf
„bereit“ zurück. `00:00:00` startet nicht. Die Restzeit-Anzeige
rundet auf volle Sekunden auf, zeigt also beim Start die volle
eingestellte Zeit.

## Installation

`g1wecker.geo` in den `WORLD`-Ordner der GeoWorks-1.2-Installation
kopieren. GeoWecker erscheint dann im GeoManager mit eigenem Icon.
Token: `G1GW` (eindeutig, kollidiert nicht mit Uhr `G1CK`,
Squad Brücke `G1SQ` oder Kronenreich `G1KR`). Falls der GeoManager
trotz neuer Datei ein generisches Symbol zeigt, kann ein alter
Token-Eintrag in `TOKEN.DB` blockieren; dann den Eintrag löschen
(z. B. mit dem Token Deleter) oder den Ordner aktualisieren.

## Bauen

Mit dem `pcgeos-1-sdk-v2` (enthält die Icon-Unterstützung, siehe
`sdk-patch/icon-support.patch`):

```sh
cd pcgeos-1-sdk-v2
perl sdk.pl build --project ../geoworks-geowecker
perl sdk.pl inspect build/g1wecker/g1wecker.geo
```

Startgröße 640×460, maximal 2048×1536. Das SDK ist ein
Community-SDK für das beobachtete Ensemble-1.2-ABI; andere
1.x-Ziele brauchen ein eigenes geprüftes Profil.

## Tests

```sh
python3 tests/test_logic.py    # Host-Logiktests inkl. Timer
python3 tests/check_source.py  # statische Quellchecks
python3 tools/render_preview.py
python3 tools/render_icon_preview.py
```

Details und Laufzeittest: siehe `TESTBERICHT.md`.

## Annahmen (dokumentiert und abschaltbar)

Wie bei „Uhr Wecker Stoppuhr“ sind die nicht dokumentierten
Annahmen im Quellkopf von `geowecker.nasm` markiert:
DOS-Zeit über `INT 21h`, Poll-Schleife per Selbstnachricht mit
`TimerSleep`, PC-Lautsprecher über PIT Kanal 2 / Port `61h`,
Tastatur-/Mausnachrichten und Fensterkoordinaten ab (0,0).
Alle Grafiken und der Code sind eigenständig; es wurden keine
Original-GeoWorks-Dateien oder -Assets übernommen.
