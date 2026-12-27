================================================================================
  SPORTMEDAILLE - MODELL 1
  Modell der Laser Studio Pro-Bibliothek
================================================================================

Autor:       Antoine Le Morvan
Technik:     Gravur + Laserschnitt
Lizenz:      CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/


--------------------------------------------------------------------------------
  ÜBERSICHT
--------------------------------------------------------------------------------

Diese Medaille ist dafür gedacht, Wettkämpfer auszuzeichnen. Es gibt sie
mit zwei Motiven, in den Details zu wählen (Liste „Motiv“):

  Rudern                         →  ein Skuller
  Basketball (Eins gegen Eins)   →  zwei Spieler im Eins gegen Eins
  Kajak, Surfen, Schwimmen, Laufen, Radfahren, Basketball, Handball,
  Volleyball, Turnen, Kampfsport  →  Sportpiktogramme

in zwei Formen (Liste „Form“):

  Sechseckig  →  ursprüngliche Form
  Rund

und für mehrere Ergebnisse (Liste „Ergebnis“):

  1. Platz    →  Wettkampfpodest
  2. Platz    →  Wettkampfpodest
  3. Platz    →  Wettkampfpodest
  Stern       →  Sonderauszeichnung Jugend-Challenge

Der Name des Wettkampfs wird vor dem Import in den Details geändert (Feld
„Compétition de XXXX“).

Die Medaille ist ein einziges lasergeschnittenes Teil mit einem Loch, durch
das ein Band oder eine Kordel gezogen wird.


--------------------------------------------------------------------------------
  GRAVIEREN UND SCHNEIDEN MIT LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In den Details:
       - das Motiv wählen (Rudern, Basketball oder eines der Piktogramme);
       - die Form wählen (sechseckig oder rund);
       - das Ergebnis wählen (1., 2. oder 3. Platz oder Stern);
       - „Compétition de XXXX“ durch den Namen Ihres Wettkampfs ersetzen.
     Der Reiter „Vorschau“ zeigt die Medaille so, wie sie
     importiert wird.

  2. Auf „Importieren“ klicken. Die Medaille kommt auf zwei Ebenen an:
       - Gravur: der schwarze Hintergrund, das Motiv, die Zweige und die Nummer;
       - Schneiden: die Kontur der Medaille und das Loch für das Band.

     Der Name des Wettkampfs ist im schwarzen Band ausgespart (nicht graviert):
     Er wird daher als Pfad importiert und nicht als änderbarer Text.
     Um ihn zu ändern, zu den Details zurückkehren und erneut importieren. Die
     Nummer dagegen bleibt im Vektoreditor ein änderbarer Text.

  3. Im Reiter „Konfigurieren“ das Materialprofil Ihrer Platte wählen
     (oder Geschwindigkeit, Leistung und Durchgänge jeder Ebene einstellen).
     Beispiele für 3-mm-Sperrholz (an einem Reststück testen):
       - Gravur: 2000–3000 mm/min, 30–50 %
       - Schneiden: 500–800 mm/min, 80–100 %, Durchgänge je nach Stärke

  4. Prüfen, dass „Sichere Schneidreihenfolge“ aktiviert ist (Einstellungen →
     GRBL-Konfiguration): Die Gravur erfolgt vor dem Schneiden und das
     Loch für das Band vor der Kontur. So bewegt sich die Medaille bis zum
     Schluss nicht.

  5. Auf „G-Code berechnen“ klicken, den Verlauf im Reiter „Gravieren“
     prüfen, die Platte positionieren („Umriss fahren“), dann „Starten“.

  Für eine Serie (1., 2., 3. Platz): die Medaille mehrmals importieren,
  einmal pro Variante, und auf der Platte verteilen („Auto-Anordnung“
  im Vektoreditor).


--------------------------------------------------------------------------------
  OBERFLÄCHE
--------------------------------------------------------------------------------

  Band / Kordel:
    - Satinband (15 mm breit) für eine gepflegte Optik
    - Gewachste Kordel oder Paracord für einen sportlicheren Stil
    - Farbe passend zu den Farben des Vereins oder des Wettkampfs

  Optional:
    - Die Kanten nach dem Schneiden mit einem Dremel leicht abschleifen,
      damit sie sich weicher anfühlen
    - Eine Schicht Lack oder Öl auftragen, um das Holz zu schützen
      und die Gravur hervorzuheben


--------------------------------------------------------------------------------
  MATERIALTIPPS
--------------------------------------------------------------------------------

  Linden- oder Pappelsperrholz (3 mm)
    → Warme, natürliche Optik, sehr kontrastreiche Gravur
    → Ideal für eine handwerkliche, authentische Optik

  Birkensperrholz (3 mm)
    → Glattere Oberfläche, etwas edlere Optik
    → Sehr gutes Preis-Leistungs-Verhältnis für Serien


--------------------------------------------------------------------------------
  LIZENZ DER PIKTOGRAMME
--------------------------------------------------------------------------------

  Die Sportpiktogramme (Kajak, Surfen, Schwimmen, Laufen, Radfahren,
  Basketball, Handball, Volleyball, Turnen, Kampfsport) stammen aus
  Material Symbols von Google, unter der Lizenz Apache 2.0 (vollständiger Text in
  LICENCE-material-symbols.txt, im Stammverzeichnis der Bibliothek). Sie wurden auf die Medaille skaliert.
  https://github.com/google/material-design-icons


--------------------------------------------------------------------------------
  KONTAKT & TEILEN
--------------------------------------------------------------------------------

  Wenn Sie diese Medaillen bei Ihren Wettkämpfen verwenden, teilen Sie gerne
  Ihre Ergebnisse und Ihre Lasereinstellungen!
  Jede Rückmeldung zu den verwendeten Materialien oder den Oberflächen ist willkommen.


================================================================================
  Gutes Schneiden und schöne Wettkämpfe!
================================================================================
