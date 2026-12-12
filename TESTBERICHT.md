# Testbericht GeoWecker

Stand: 13. Dezember 2026 (korrigierte Version nach Johannes' Test). Neues Tool aus „Uhr Wecker Stoppuhr“
weiterentwickelt (Original unverändert), mit neuem Timer-Modul,
abgerundeten Stoppuhr-/Timer-Anzeigefeldern und neuem Icon.

## Build

- SDK: `pcgeos-1-sdk-v2`, NASM 2.16.01, Kernel 622.3, UI 693.0
- `g1wecker.geo`: 14.680 Byte, Token `G1GW`, Langname „GeoWecker“,
  11 Ressourcen (inkl. 6 Icon-Varianten)
- SHA256: `0b9da975d35425757737ebebeb049a525e0137d364752d0c31e7e93505953e7c`
- `sdk.pl check` und `sdk.pl inspect` ohne Warnungen, Build
  reproduzierbar (zwei Builds, gleicher SHA256)
- SDK-Testsuite: 717 von 718 Tests OK; ein Fehler in
  `tests/native_format/writer.t` („invalid metadata 2“) besteht
  bereits mit den lokalen SDK-Patches (Icon-/Umlaut-Unterstützung)
  und ist unabhängig von GeoWecker

## Host-Tests

- `tests/test_logic.py`: 19 Tests OK, darunter Timer stellen
  (inkl. Umlauf 23:59:59), Countdown mit aufgerundeter Anzeige,
  Pause/Weiter über Mitternacht, Ablauf, Quittieren, Reset,
  `00:00:00` startet nicht, Layout/Textbreiten für
  320×230 bis 1024×768 (Timerfeld endet vor den Schaltflächen,
  keine Überlagerung), Tick-Teilneuzeichnung inkl. Timerzeile,
  Icon-Transparenz und Farben Blau/Grau/Rot ohne Schwarz.
- `tests/check_source.py`: OK (337 Labels, dokumentierte
  KCALL-Ordinale, DGROUP 88h..FFh, Berkeley 0202h, Timer- und
  Rundungs-Routinen vorhanden, Schriftgröße als eigenes Byte –
  kein 4-Bit-Packen wie beim Squad-Brücke-HUD-Fehler).

## Laufzeittest (DOSBox, Kopie von GeoWorks 1.2.8)

Nur als Referenz verwendet, nichts davon ins Projekt kopiert.

- GeoManager: GeoWecker mit neuem blau/grau/rotem Wecker-Icon auf
  transparentem (weißem GeoManager-)Hintergrund, kein schwarzer Block.
- Start: Fenstertitel „GeoWecker“, Uhrzeit läuft, Wochentage
  MO.–SO. mit SA. hervorgehoben, Datum „SA., 12. DEZ. 2026“.
- Stoppuhr- und Timerfeld mit deutlich abgerundeten Ecken sichtbar,
  einheitliches Design, Timer `00:05:00` Status `BEREIT`.
- Timer per Maus: `TIMER` → Stellmodus (Minute hell/unterstrichen,
  Status `STELLEN`, Schaltflächen `- + FELD FERTIG`), Minuten auf 0,
  `FELD` → Sekunden, `+`×3 → `00:00:03`, `FERTIG` → `BEREIT`,
  `T-START` → `LAEUFT`/`T-PAUSE`, Pause bei `00:00:02`
  (`PAUSE`/`T-WEITER`), Weiter → Ablauf: `00:00:00`, `FERTIG!`,
  alle Schaltflächen `AUS`; Quittieren → wieder `00:00:03` `BEREIT`.
  Piepton ist im Code wie beim Wecker verdrahtet, in DOSBox ohne
  Ton nicht hörbar geprüft.
- Stoppuhr per Maus: Start, Runde (`RUNDE 00:00:02.41`), Stopp,
  `SW-NULL` → `00:00:00.00`, Rundenzeit gelöscht.
- Wecker per Maus: `WECKER` → „WECKER STELLEN 07:00“ mit
  Unterstrich, `FERTIG`, `EIN/AUS` → „WECKER 07:00 EIN“.
- Kein sichtbares Flackern, keine Textüberlagerung in Startgröße.
  Maximieren per Automation nicht auslösbar; stattdessen
  Startgrößen-Varianten 320×230 (klein) und 640×480 (groß) mit
  gleichem Code in DOSBox geprüft: abgerundete Felder sichtbar,
  keine Textüberlagerung (kleine Variante nach Abstands-Korrektur
  zwischen Datum und Stoppuhrfeld erneut geprüft).
- Tastatur in DOSBox per Automation nachgewiesen (13.12.2026):
  `T` öffnet sichtbar den Timer-Stellmodus (`STELLEN`,
  Schaltflächen `- + FELD FERTIG`), Eingabe beendet ihn,
  `P` startet (`LAEUFT`/`T-PAUSE`), `P` pausiert
  (`PAUSE`/`T-WEITER`), `P` läuft weiter, `X` setzt zurück
  (`BEREIT`). Auch `W` (Wecker stellen), `E` (07:00 EIN),
  Leertaste (Stoppuhr startet), `R` (Runde) und `Z`
  (Stoppuhr-Reset) wirken jeweils genau einmal.

## Johannes' Test der ersten Version (13.12.2026) und Korrekturen

- Meldung: `T` und `P` ohne sichtbare Wirkung, `X` funktioniert;
  Stoppuhr-/Timer-Ziffern zu eng und schlecht lesbar, noch
  abgerundetere Ecken gewünscht; Datum wirkte gesperrt.
- Ursache Tastatur: GeoWorks 1.2.8 liefert Druck und Loslassen
  beide als Zeichen an die App. Umschalt-Tasten (`T/P/W/E`/
  Leertaste/`R`/`S`) schalteten dadurch doppelt und hoben sich
  auf; `X`/`Z` fielen nicht auf, weil Reset idempotent ist.
  Korrektur: Entprellung – dieselbe Taste innerhalb von
  0,35 s nur einmal annehmen (bewusstes zweites `P` danach
  wirkt, andere Taste sofort). Wichtig: Der Datums-Textpuffer
  darf die Entprell-Daten nicht überschreiben (eigener Bereich
  0AEh..0BFh, Länge statt NUL).
- Ziffern: Modul-Geometrie nutzt jetzt den Platz zwischen
  Beschriftung und Status aus, Ziffern breiter, Paar-Abstand
  ein Viertel der Ziffernbreite, Doppelpunkte breiter,
  Hundertstel mit Abstand – klein wie groß ohne Überlagerung.
- Rundung: Segmentenden der Stoppuhr-/Timer-Ziffern stärker
  gestuft abgerundet, dünnere Segmente, größere Fugen
  (einheitlich inkl. Geister-8; große Uhrzeit unverändert).
- Datum wird als ein Text am Stück gezeichnet statt in
  Einzelstücken mit geschätzten Abständen: „SA., 12. DEZ. 2026“
  in normaler Laufweite.

## Offen / von Johannes zu prüfen

- Retest der korrigierten Version: `T/P/X` und
  `W/E`/Leertaste/`R`/`Z`/`S` auf seinem System, Ziffernabstand
  und Rundung im maximierten Fenster.
- Timer-Ablauf-Piepton auf echter Hardware/GeoWorks.
- Maximiertes Fenster: HUD/Timerzeile ohne Überlagerung,
  abgerundete Felder auch groß sichtbar.
- Icon im GeoManager auf seinem System (Transparenz).
