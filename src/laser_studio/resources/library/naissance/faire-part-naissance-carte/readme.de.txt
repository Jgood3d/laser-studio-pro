================================================================================
  GEBURTSKARTE - KARTE
  Modell der Laser Studio Pro-Bibliothek
================================================================================

Technik:     Gravur + Laserschnitt
Größe:       105 × 150 mm

--------------------------------------------------------------------------------
  ÜBERSICHT
--------------------------------------------------------------------------------

Flache Karte: der Vorname groß in der Mitte, eine gravierte Verzierung darüber
(und ein kleiner Fries unten), dann Datum, Uhrzeit, Gewicht, Körpergröße und
Stadt in kleiner Schrift.

Die Verzierung wird in den Details gewählt (Auswahl „Verzierung“): Sterne,
Wolken oder Mond.

Die Texte werden in den Details eingegeben, jeder mit seiner Schrift und Größe:
Vorname (Dancing Script), dann Datum, Uhrzeit, Gewicht, Größe (Körpergröße des
Babys) und Stadt (Rubik). Für eine Karte ohne Uhrzeit und Stadt diese Texte nach
dem Import im Vektoreditor löschen (auswählen, Taste Entf).

--------------------------------------------------------------------------------
  GRAVIEREN UND SCHNEIDEN MIT LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In den Details die Verzierung wählen und die Texte eingeben. Der Reiter
     „Vorschau“ zeigt das Werkstück so, wie es importiert wird.

  2. Auf „Importieren“ klicken. Das Modell kommt auf zwei Ebenen an:
       - Gravur: die Verzierung, der Vorname und die Angaben (im Vektoreditor änderbare Texte);
       - Schneiden: die Kontur der Karte.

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

  Um die Karte an die ganze Familie zu schicken: das Modell importieren, dann
  „In Serie duplizieren“ und „Auto-Anordnung“.

--------------------------------------------------------------------------------
  OBERFLÄCHE
--------------------------------------------------------------------------------

  - Die Kanten sanft schleifen. Die Gravur mit Wasserfarbe oder Tinte
    einfärben, damit sie hervortritt, oder das Holz natur lassen.
  - Pappel- oder Birkensperrholz von 3 mm lässt sich sehr scharf gravieren.

--------------------------------------------------------------------------------
  SCHRIFTEN
--------------------------------------------------------------------------------

  Dancing Script von Impallari Type und Rubik von den Autoren des Rubik-Projekts,
  unter der SIL Open Font License 1.1 (Texte in resources/fonts/).
