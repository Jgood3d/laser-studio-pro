# Die Kamera

Eine über der Arbeitsfläche befestigte Webcam fotografiert die Platte im Gravierer. Im Vektoreditor wird
dieses Foto unter der Zeichnung angezeigt, entzerrt und im Maßstab der Arbeitsfläche: Sie platzieren die
Arbeit genau auf dem Werkstück, auch auf einem Reststück beliebiger Form.

Alles wird einmal für immer unter **Datei › Einstellungen…**, Seite **Kamera**, eingestellt: Webcam wählen,
ihr Objektiv kalibrieren, dann auf die Arbeitsfläche ausrichten. Kalibrierung und Ausrichtung sind nur zu
wiederholen, wenn sich die Kamera bewegt oder das Objektiv wechselt.

## Die Webcam wählen

Der Rahmen **Gerät** listet die Webcams des Rechners (**Webcam**, mit ihrer Auflösung); **Liste
aktualisieren** sucht sie erneut, nachdem Sie eine angeschlossen haben. Eine Webcam an einem gekoppelten
**Laser Studio Compagnon** erscheint ebenfalls, als „Compagnon Werkstatt / Webcam“, und wird genauso
verwendet, Assistenten inbegriffen: Jedes Bild ist ein Foto, das der Compagnon im Moment der Anfrage
aufnimmt.

Der Rahmen **Status** zeigt den Stand der gewählten Webcam: Objektiv kalibriert oder nicht, Ausrichtung
erledigt oder nicht. Die Einstellungen werden für jede Webcam gespeichert.

## Die Kalibrierung vorbereiten

Der Rahmen **Kalibrierung vorbereiten** liefert, was zu drucken ist:

- **Schachbrett (Objektivkalibrierung)**: **Drucken…** oder **PDF…**. Mit 100 % (Originalgröße) drucken,
  ohne „An Seite anpassen“, und auf eine sehr ebene Fläche kleben (fester Karton, Brett).
- **AprilTags (Bettausrichtung)**: die quadratischen Marker in den Ecken der Arbeitsfläche. Ihre Anzahl und
  Lage werden darüber eingestellt: **Abstand Rahmen ↔ Rand der Fläche**, **Tag-Größe** (standardmäßig
  40 mm), **Spalten** und **Zeilen** (2 × 2: ein Tag pro Ecke) und **Höhe der Tags**. Die Zeile darunter
  bestätigt, wie viele Tags auf Ihre Arbeitsfläche passen.
- **Tag-Schablone in den Vektoreditor einfügen (Rahmen + Nummern)**: legt im Editor einen nummerierten
  Rahmen genau an die Stelle jedes Tags. Markieren Sie ihn mit dem Laser, mit geringer Leistung, auf einer
  Platte, die sich nicht mehr bewegt, und kleben Sie dann jeden gedruckten Tag in den Rahmen mit derselben
  Nummer.

Die **Höhe der Tags** ist die Höhe der Marker über der Arbeitsfläche: 0, wenn sie auf ein flach liegendes
Blatt gedruckt sind, die Materialstärke, wenn sie darauf graviert oder geklebt sind. Sie dient zur
Korrektur der Parallaxe des Kamera-Hintergrunds (siehe unten).

## Das Objektiv kalibrieren

**Objektiv kalibrieren…** öffnet den Assistenten **Objektivkalibrierung**. Er misst die Verzerrung des
Objektivs (die Ränder eines Webcam-Bilds sind oft gewölbt), um sie danach zu korrigieren.

1. Zeigen Sie der Kamera das Schachbrett (9 × 6 innere Ecken), bei gleichmäßiger Beleuchtung ohne Reflexe.
   Wenn grüne Ecken im Bild erscheinen, klicken Sie auf **Diese Ansicht aufnehmen**.
2. Wiederholen Sie es mit wechselndem Winkel und Abstand: mindestens 8 Ansichten. **Ansichten löschen**
   beginnt von vorn.
3. **Kalibrierung berechnen** speichert das Ergebnis und zeigt den Reprojektionsfehler in Pixeln: je
   kleiner, desto besser.

Wird das Schachbrett nicht erkannt, verbessern Sie den Kontrast (Licht, sehr weißes Papier) oder ändern Sie
den Winkel. Der Assistent bietet auch **Schachbrett zum Drucken speichern…** an, falls es Ihnen fehlt.

## Auf die Arbeitsfläche ausrichten

**Auf Arbeitsfläche ausrichten…** (nach der Objektivkalibrierung) öffnet den Assistenten **Ausrichtung auf
die Arbeitsfläche**. Er verbindet jeden Bildpunkt mit seiner Position in Millimetern auf der
Arbeitsfläche, dank der Tags.

1. Die erste Seite übernimmt die Tag-Einstellungen der Seite Kamera und bietet die **Kameraauflösung** an
   („Automatisch“: die der Webcam). Sind Ihre Tags noch nicht an ihrem Platz, legt **AprilTags in den
   Vektoreditor einfügen (zum Gravieren)** sie in den Editor, zum direkten Gravieren: entweder die
   schwarzen Felder des Tags (**Tag gravieren**, auf hellem oder lackiertem Material) oder sein Hintergrund
   und ein Ring darum (**Tag-Kontur gravieren**, der Tag liest sich dann als Negativ). Gravieren Sie sie,
   ohne das Werkstück zu bewegen, und öffnen Sie den Assistenten erneut: Die Einstellungen bleiben erhalten.
2. **Weiter** geht zu den Aufnahmen. Das Portal kann Tags verdecken: Machen Sie 2 bis 3 Aufnahmen (**Für
   Ausrichtung aufnehmen**) und verschieben Sie es dazwischen, zum Beispiel ganz nach links, dann ganz nach
   rechts. Erkannte Tags werden grün umrandet, bereits gesammelte blau, und die Statuszeile nennt die
   fehlenden. **Aufnahmen neu beginnen** fängt von vorn an.
3. Unter dem Bild die Größe einer Tag-Zelle in Pixeln: Ziel sind 6 px oder mehr. Darunter Tags
   vergrößern, eine höhere Auflösung wählen oder die Kamera näher heranbringen.
4. **Ausrichtung berechnen** (mindestens 3 Tags gesehen) speichert das Ergebnis, mit dem
   Reprojektionsfehler in Millimetern.

Die Ausrichtung der Tags spielt keine Rolle. Gedruckte und aufgeklebte Tags bleiben an ihrem Platz: Die
Ausrichtung wird nicht für jedes Werkstück wiederholt.

## Der Kamera-Hintergrund im Editor

Im Vektoreditor enthält das Menü **Ansicht** oben rechts über der Arbeitsfläche:

- **Kamera-Hintergrund**: zeigt (oder entfernt) das Foto der Arbeitsfläche unter dem Raster. Das Foto wird
  beim Einschalten aufgenommen;
- **Kamerabild aktualisieren** (**F4** oder die Schaltfläche neben dem Zoom): nimmt ein neues Foto auf,
  nachdem Sie das Material hingelegt oder verschoben haben, mit der bereits eingestellten Stärke und
  Korrektur (ohne Rückfrage);
- **Einstellungen des Kamera-Hintergrunds…**: die Stärke des Werkstücks und die Versatzkorrektur (siehe
  unten), danach wird der Hintergrund aktualisiert. Das Menü zeigt die aktuellen Einstellungen, zum
  Beispiel „3 mm · X +0,2 · Y -0,1“.

Das Objektiv muss kalibriert und die Kamera ausgerichtet sein: sonst erinnert eine Meldung daran.

Auf der Seite **Kamera** der Einstellungen macht **Kamera im Editor anzeigen** dasselbe wie **Kamerabild
aktualisieren**; **Bilddeckkraft** macht das Foto mehr oder weniger durchsichtig, und **Bild entfernen**
nimmt es aus dem Editor.

### Materialstärke und Versatzkorrektur

Die Kamera sieht die Oberseite eines dicken Werkstücks höher als die Tags: Das Werkstück erscheint zu den
Bildrändern hin verschoben. **Einstellungen des Kamera-Hintergrunds…** fragt nach der **Materialstärke**,
ab der Arbeitsfläche gemessen (0 bei flacher Lage), und das Foto wird an seinen echten Platz gerückt. Die
Stärke bleibt für die nächsten Aktualisierungen gespeichert; sie lässt sich auch auf der Seite **Kamera**
einstellen (**Materialstärke**).

Bleibt ein kleiner Versatz, bietet dasselbe Fenster eine **Versatzkorrektur X** und **Y** in Millimetern an
(positiv: Bild nach rechts bzw. nach oben). Sie wird für jede ganze Stärke von 1 bis 20 mm gespeichert: Die
Liste **Voreinstellung** springt von einer Stärke zur anderen und zeigt die bereits eingestellten. **Andere
Stärken schätzen** füllt die noch auf null stehenden, indem die angezeigte Korrektur fortgeführt wird
(eine erste Näherung, zu prüfen); **Diese Stärke auf null setzen** löscht die angezeigte.

Um die Korrektur zu finden: Markieren Sie mit dem Laser ein kleines Kreuz auf einem Reststück, aktualisieren
Sie den Kamera-Hintergrund und verschieben Sie das Bild, bis das fotografierte Kreuz auf dem gezeichneten
liegt.

## Live-Kameraansicht

**Job › Live-Kameraansicht…** öffnet das Bild der gewählten Kamera in einem eigenen Fenster: Lassen Sie es
während der Gravur offen, auf Wunsch auf einem zweiten Bildschirm, und vergrößern Sie es. **Verzerrung
korrigieren** wendet die Objektivkalibrierung an (ausgegraut, solange das Objektiv nicht kalibriert ist).
Unten die Bildgröße und die Anzahl der Bilder pro Sekunde (nur wenige mit einer Compagnon-Kamera). Die
Kamera ist nur eingeschaltet, solange das Fenster offen ist; antwortet sie nicht mehr, öffnet **Erneut
versuchen** sie wieder.

> **Sicherheit**: Die Live-Ansicht ersetzt nicht die Aufsicht. Bleiben Sie während der ganzen Gravur bei
> der Maschine.
