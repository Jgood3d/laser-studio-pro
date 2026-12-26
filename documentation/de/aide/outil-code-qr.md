# QR-Code

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › QR-Code…** Ein Link, ein Text oder die Zugangsdaten eines WLAN-Netzwerks werden zu einem
QR-Code zum Gravieren: ein einziges Vektorobjekt, dessen benachbarte Module zu sauberen Konturen
verschmolzen sind, bereit für die Gravurfüllung.

## Schritt für Schritt

1. Wählen Sie unter **Inhalt** **Link oder Text** und geben Sie ihn ein, oder **WLAN-Netzwerk** und geben
   Sie Netzwerkname, Passwort und Sicherheit an. Ein kurzer Link ergibt einen kleineren Code mit größeren
   Modulen.
2. Stellen Sie unter **Code** die Größe (Ruhezone inbegriffen), die Fehlerkorrektur und die Ruhezone ein.
3. Prüfen Sie die Vorschau und die Zeile darunter (Anzahl und Größe der Module) und klicken Sie auf
   **Importieren**. Der Code wird wie bei den anderen Werkzeugen platziert; **Rückgängig** (Strg+Z)
   entfernt ihn.

## Einstellungen

- **Codegröße (mm)**: Seitenlänge des Codes, Ruhezone inbegriffen.
- **Fehlerkorrektur**: L (7 %), M (15 %), Q (25 %) oder H (30 %). Eine höhere Korrektur liest auch
  beschädigte Module, braucht aber mehr Module, also kleinere Module bei gleicher Größe.
- **Ruhezone (Module)**: leerer Rand um den Code. Die Norm verlangt 4; 2 reichen den meisten Handys.
- **Invertieren**: für ein Material, das beim Gravieren kaum dunkler wird (Schiefer, eloxiertes Metall),
  werden Hintergrund und Ruhezone graviert und die Module bleiben hell. Die meisten Handys lesen einen
  invertierten Code.
- **Gravurebene**: die Ebene, die den Code erhält (standardmäßig eine Gravurebene).

## Lesbarkeit

Eine Warnung erscheint unter den Einstellungen, wenn ein Modul kleiner als 0,8 mm ist: Der Strahl greift auf
die hellen Module über und der Code ist womöglich nicht lesbar. Vergrößern Sie den Code, senken Sie die
Korrektur oder kürzen Sie den Inhalt. Der erzeugte Code wird außerdem zurückgelesen, wie es ein Handy tun
würde.

Machen Sie immer einen Test: Gravieren Sie den Code auf ein Reststück und lesen Sie ihn mit Ihrem Handy, bevor
Sie das Werkstück starten.

Das WLAN-Passwort wird im Klartext im Code gespeichert: Wer ihn liest, sieht es. Es wird nicht in den
Einstellungen des Werkzeugs behalten.
