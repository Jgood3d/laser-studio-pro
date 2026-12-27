================================================================================
  GEBURTSKARTE - MEHRLAGIGE KARTE
  Modell der Laser Studio Pro-Bibliothek
================================================================================

Technik:     Gravur + Laserschnitt, 2 Lagen
Größe:       2 Teile von 105 × 150 mm

--------------------------------------------------------------------------------
  ÜBERSICHT
--------------------------------------------------------------------------------

Eine Karte aus zwei Lagen, die übereinandergelegt werden:
  - die RÜCKSEITE (beim Import rechts): der Vorname graviert, dann Datum, Uhrzeit,
    Gewicht, Körpergröße und Stadt;
  - die VORDERSEITE (beim Import links): gleiche Kontur, mit einem Fenster,
    das den Vornamen auf der Rückseite zeigt.

Das Fenster wird in den Details gewählt (Auswahl „Fenster“): Stern, Herz,
Wolke oder Teddybär. Der Vorname auf der Rückseite setzt sich von selbst in die
Mitte des gewählten Fensters: Ein Wechsel des Fensters versetzt ihn.

Die Texte werden in den Details eingegeben, jeder mit seiner Schrift und Größe:
Vorname (Dancing Script), dann Datum, Uhrzeit, Gewicht, Größe (Körpergröße des
Babys) und Stadt (Rubik). Für eine Karte ohne Uhrzeit und Stadt diese Texte nach
dem Import im Vektoreditor löschen (auswählen, Taste Entf).

--------------------------------------------------------------------------------
  GRAVIEREN UND SCHNEIDEN MIT LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In den Details das Fenster wählen und die Texte eingeben. Der Reiter
     „Vorschau“ zeigt das Werkstück so, wie es importiert wird.

  2. Auf „Importieren“ klicken. Das Modell kommt auf zwei Ebenen an:
       - Gravur: auf der Rückseite der Vorname und die Angaben;
       - Schneiden: die beiden Konturen und das Fenster der Vorderseite.

  3. Im Reiter „Konfigurieren“ das Materialprofil Ihrer Platte wählen
     (oder Geschwindigkeit, Leistung und Durchgänge jeder Ebene einstellen).
     Beispiele für 3-mm-Sperrholz (an einem Reststück testen):
       - Gravur: 2000–3000 mm/min, 30–50 %
       - Schneiden: 500–800 mm/min, 80–100 %, Durchgänge je nach Stärke

  4. Prüfen, dass „Sichere Schneidreihenfolge“ aktiviert ist (Einstellungen →
     GRBL-Konfiguration): Die Gravur erfolgt vor dem Schneiden und die
     Öffnungen vor der Kontur.

  5. Auf „G-Code berechnen“ klicken, den Verlauf im Reiter „Gravieren“
     prüfen, die Platte positionieren („Umriss fahren“), dann „Starten“.

--------------------------------------------------------------------------------
  ZUSAMMENBAU
--------------------------------------------------------------------------------

  - Beide Teile aus derselben Platte schneiden oder die Vorderseite aus einer
    anderen Farbe (dunkles Holz, Karton, dickes Papier) für mehr Kontrast:
    Dann das Modell importieren und die beiden Teile im Editor trennen.
  - Die Vorderseite auf die Rückseite legen, Konturen bündig, und an den vier
    Ecken mit Holzleim verkleben; für mehr Relief kleine Abstandshalter
    (1–3 mm) dazwischen kleben.
  - Der Vorname ist auf die Rückseite graviert, an der Stelle des Fensters: In
    der Vorschau prüfen, dass der Vorname gut in das Fenster passt (bei einem
    langen Vornamen seine Größe verringern).

--------------------------------------------------------------------------------
  SCHRIFTEN
--------------------------------------------------------------------------------

  Dancing Script von Impallari Type und Rubik von den Autoren des Rubik-Projekts,
  unter der SIL Open Font License 1.1 (Texte in resources/fonts/).
