# 3. Den Lasergravierer ein für alle Mal einrichten

Diese Einstellungen nehmen Sie **nur einmal** pro Maschine vor. Danach rühren Sie sie nicht mehr an.

## 3.1 Die Maschine im Katalog wählen

Klicken Sie in **Erste Schritte** auf **Katalog öffnen** (oder **Datei › Einstellungen… ›
Lasergravierer-Einstellungen › Aus dem Katalog…**).

![Der Maschinenkatalog: Marke, Modell und was der Hersteller veröffentlicht](images/02-catalogue-des-machines.png)

1. Suchen Sie Ihre Marke und Ihr Modell (das Suchfeld oben hilft).
2. Prüfen Sie die rechts angezeigte Arbeitsfläche.
3. Klicken Sie auf **Profil erstellen**.

Ihr Lasergravierer steht nicht in der Liste? Kein Problem: Klicken Sie in **Lasergravierer-Einstellungen** auf
**+ Neue Maschine** und geben Sie selbst die **Breite** und **Tiefe** der Arbeitsfläche (laut
Herstellerunterlagen) sowie die **Spotgröße** ein.

![Lasergravierer-Einstellungen: Profil, Maße der Arbeitsfläche, Spotgröße](images/03-parametres-du-graveur.png)

> **Die Spotgröße** ist der Durchmesser des Lichtpunkts des Lasers, wenn er richtig fokussiert ist
> (bei einer Diode oft 0,08 bis 0,1 mm). Laser Studio Pro nutzt sie, um beim Gravieren die passende
> Anzahl Linien pro Millimeter vorzuschlagen.

## 3.2 Mit dem Lasergravierer verbinden

1. **Schalten Sie den Lasergravierer ein** und schließen Sie ihn per **USB** an den Computer an.
2. Klicken Sie in **Erste Schritte** auf **Verbinden**. Der Schritt **Gravieren** öffnet sich, mit dem
   Bereich **Lasergravierer** unten im Fenster; dort können Sie auch den Port wählen und auf **Verbinden**
   klicken. Dieser Bereich erscheint nur unter **Gravieren**: **Strg+J** klappt ihn auf oder zu. Auf
   einem kleinen Bildschirm (Fenster weniger als 850 Pixel hoch, zum Beispiel ein Laptop mit 125 oder
   150 % Skalierung) bleibt er beim Öffnen von **Gravieren** zugeklappt, damit die Vorschau Platz hat;
   er klappt sich von selbst auf bei der Verbindung, während einer Gravur, bei einem Alarm oder wenn Sie
   auf das Statusabzeichen klicken.
3. Wenn die Verbindung gelingt, erscheint der Zustand des Lasergravierers im Bereich: **Bereit**. Oben im
   Fenster zeigt ein Abzeichen **Verbunden**, und daneben erscheint die rote Schaltfläche **Not-Halt**.

![Lasergravierer verbunden: der Schritt Gravieren mit dem unteren Bereich (Verbindung, manuelle Bewegungen, Zustand „Bereit“)](images/05-graveur-connecte.png)

**Der Port erscheint nicht?**

- Unter **Windows** fehlt vielleicht der USB-Treiber für die Platine des Lasergravierers (oft ein Treiber
  „CH340“ oder „CP210x“, vom Hersteller geliefert). Die Schaltfläche **Port nicht gefunden?** (neben der
  Portliste) erklärt, was zu installieren ist.
- Unter **Linux** muss Ihr Benutzer zur Gruppe `dialout` gehören: `sudo usermod -aG dialout $USER`,
  dann ab- und wieder anmelden.
- Probieren Sie ein anderes USB-Kabel: Manche Kabel laden nur und übertragen keine Daten.

Bei der Verbindung liest Laser Studio Pro die Konfiguration des Lasergravierers und warnt Sie, wenn eine
wichtige Einstellung ein Problem ist (Lasermodus deaktiviert, keine Referenzfahrt…).

## 3.3 Referenzfahrt (oder ohne auskommen)

Die **Referenzfahrt** (Homing) schickt den Kopf gegen seine Anschläge (die „Endschalter“), damit er
seine genaue Position kennt. Das garantiert, dass ein Werkstück, das in die Ecke der Arbeitsfläche
gelegt wird, auch in der Ecke der Arbeitsfläche graviert wird.

- Ihr Lasergravierer hat Endschalter: Klicken Sie auf **Referenzfahrt** (in Erste Schritte, auf das
  Haus-Symbol im Bereich Lasergravierer oder auf **Referenzfahrt** im Block **Start** des Schritts
  **Gravieren**). Der Kopf fährt zu seinem Ursprung und hält an. Machen Sie das **bei jedem
  Einschalten**.
- Ihr Lasergravierer **hat keine Endschalter**: Das Programm erkennt das bei der Verbindung und sagt es
  Ihnen. Es sendet dann nie den Befehl für die Referenzfahrt. Schieben Sie den Kopf einfach von Hand in
  die vordere linke Ecke, bevor Sie den Lasergravierer einschalten: Das wird der Ursprung.

## 3.4 Die GRBL-Konfiguration

Ihr Lasergravierer läuft mit **GRBL**, einem kleinen Programm, das die Bewegungsbefehle empfängt. Seine
Einstellungen finden Sie unter **Datei › Einstellungen… › GRBL-Konfiguration**.

![GRBL-Konfiguration: Laserbefehl, maximale Leistung, Overscan, Start- und End-G-Code](images/04-configuration-grbl.png)

Klicken Sie zu Beginn bei verbundenem Lasergravierer auf **Von Maschine lesen** (Rahmen **Vollständige
GRBL-Einstellungen ($$)**): Das Programm holt die echten Einstellungen der Maschine. Prüfen Sie dann,
dass **Maximaler S-Wert ($30)** der gelesenen Einstellung `$30` entspricht (oft 1000): Er dient zur
Berechnung der Leistung in Prozent.

Lassen Sie die übrigen Einstellungen auf ihren Standardwerten, solange alles funktioniert:

- **Laserbefehl M4** (dynamische Leistung): Die Leistung folgt der tatsächlichen Geschwindigkeit, die
  Ecken werden nicht verbrannt. Das ist die richtige Wahl für eine Diode.
- **Sichere Schneidreihenfolge**: angehakt. Das Programm graviert vor dem Schneiden und schneidet das
  Innere eines Werkstücks vor seinem Umriss, damit sich unterwegs nichts verschiebt.

## 3.5 Fokussieren

Der Laser muss in der **richtigen Höhe** über dem Material stehen: Das ergibt einen feinen Punkt und eine
scharfe Gravur. Jeder Lasergravierer hat seine eigene Methode (mitgelieferter Abstandshalter, Drehknopf, im
Handbuch angegebener Abstand): Folgen Sie der des Herstellers, und **wiederholen Sie es jedes Mal, wenn
sich die Materialstärke ändert**. Eine unscharfe oder breite Gravur kommt fast immer von einer
vergessenen Fokussierung.

## 3.6 Umriss abfahren: die Position vor dem Gravieren prüfen

Fahren Sie vor jeder Gravur **den Umriss ab**: Der Kopf fährt um den Auftrag herum, mit kaum
eingeschaltetem Laser (0,5 % Leistung), gerade genug, um den Lichtpunkt zu sehen, ohne das Material zu
markieren.

- **F6** oder die Schaltfläche **Umriss fahren** im Block **Start** (Schritt **Gravieren**): das
  Rechteck, das den ganzen Auftrag enthält.
- **Umschalt+F6**: der engste Umriss um jedes Werkstück, nützlich bei einer runden oder ausgeschnittenen
  Form.

Wenn das Werkstück über den Rand des Materials hinausragt, verschieben Sie das Material (oder den
Auftrag) und fahren den Umriss erneut ab. Der Lichtpunkt ist nicht zu sehen? Erhöhen Sie **Leistung beim
Umriss** in der GRBL-Konfiguration (bei manchen Dioden reichen 1 oder 2 %).
