# Untersetzer

[‹ Zurück zu den Werkzeugen](outils.md)

**Werkzeuge › Untersetzer…** Ein runder oder eckiger Untersetzer mit dekorativem Rand, einem Loch zum
Aufhängen sowie graviertem Text und Bild. Mehrere Untersetzer lassen sich in Serie auf der Platte anordnen.
Die Vorschau hat einen Reiter **Zuschnitt**, einen Reiter **3D** und einen Reiter **Serie**.

Die Einstellungen sind in Abschnitte sortiert, die dieser Seite. Die Wahlmöglichkeiten (Form, Rand, Loch,
Inhalt, Bildgravur) werden mit einem Klick auf Schaltflächen getroffen; die Werte, die Sie nach Augenmaß
anpassen (Größe, Tiefe und Anzahl der Muster, Texthöhe, Bildgröße), haben einen Schieberegler neben ihrem
Feld. Eine Option ohne Wirkung ist verborgen: Der Abschnitt **Bild** erscheint nur, wenn Sie ein Bild
gravieren, der Abschnitt **Text** nur, wenn Sie Text gravieren, die Eckenrundung nur beim Quadrat. Selten
geänderte Einstellungen sind unter **Weitere Einstellungen** eingeklappt.

Die Vorschau **Zuschnitt** zoomt (Schaltflächen oben rechts, Mausrad, Ziehen; Doppelklick zum Einpassen). Die
Zeile unter der Vorschau nennt die Größe des Untersetzers, ihre Anzahl bei einer Serie und was nicht stimmt.
Was sich nicht gravieren lässt (Text außerhalb des Teils oder auf dem Loch), erscheint dort **rot**, was beim
Schneiden zu brechen droht, **orange**.

Wenn etwas nicht stimmt, erscheint unter dem betroffenen Abschnitt ein Hinweis, mit der Schaltfläche, die es
behebt, wenn die Korrektur einfach ist: **Text verkleinern**, **Loch an den Rand setzen**, **Auf N Muster
gehen**.

## Form und Rand { #forme-et-bordure }

- **Form**: rund oder quadratisch mit abgerundeten Ecken, von 50 bis 150 mm (Durchmesser oder Seite). Der
  **Eckenradius** des Quadrats geht bis zur halben Größe.
- **Rand**: glatt, Spitze, Zahnrad, Welle oder Perlen. Die **Tiefe** der Muster geht von 0,5 mm bis zu einem
  Viertel der Größe.
- **Musteranzahl**: Das Feld hält bei der Anzahl an, die für die gewählte Tiefe passt. Mehr, enger stehende
  Muster würden zu dünne Holzstreifen lassen, die beim Schneiden brechen. Bereiche, in denen weniger als
  1,5 mm Material bleibt, erscheinen in der Vorschau **Zuschnitt** **orange**: Der Hinweis bietet die größte
  Anzahl Muster an, die sie verschwinden lässt (**Auf N Muster gehen**); Sie können auch die Tiefe
  verringern.

## Loch zum Aufhängen { #trou-de-suspension }

**Loch (aufhängen)**: **Keins**, **Rand** oder **Mitte**. Das Loch, von 2 mm bis zu einem Drittel der Größe,
wird in der **Mitte** oder am **Rand** platziert. Am Rand behält es immer 2 mm Holz darüber, gemessen von der
tiefsten Vertiefung des Randes: Die Wand reißt nicht, wenn der Untersetzer aufgehängt wird.

## Text { #texte }

- **Text**: Das Feld zeigt 3 Zeilen; **CSV importieren…** daneben füllt es mit einer Spalte einer Datei. Mit
  **Ein Untersetzer pro Zeile (Los)** (Abschnitt **Serie**) ergibt jede Zeile einen Untersetzer (zum Beispiel
  eine Serie von Namen); abgehakt kommen alle Zeilen auf dasselbe Teil.
- **Texthöhe**: die Höhe der **Großbuchstaben** (des Buchstabens „H“), von 4 mm bis 55 % der Größe des Teils.
  12 mm verlangt ergeben ein graviertes „H“ von 12 mm, unabhängig von der Schrift. Weihnachtskugel, Girlande
  und Schlüsselanhänger folgen derselben Regel.
- **Verkleinern, wenn der Text übersteht** (standardmäßig angehakt): Ein für das Teil zu langer Text wird
  kleiner, um 1,5 mm Holz um sich zu behalten. Sinkt seine Höhe unter 4 mm, sagt es eine Warnung: Kürzen Sie
  den Text oder vergrößern Sie das Teil. Abgehakt behält der Text seine Höhe: Was übersteht, ist in der
  Vorschau rot, und der Hinweis bietet **Text verkleinern** an.
- **Weitere Einstellungen**: **Zeichenabstand**, **Versatz** und **Drehung** verschieben den Text auf dem
  Teil. Text, der das Loch berührt oder ihm näher als 1 mm kommt (der Rand des Lochs würde verbrennen), wird
  unter dem Abschnitt gekennzeichnet; bei einem Loch in der Mitte bietet der Hinweis **Loch an den Rand
  setzen** an.
- Zeichen, die die Schrift nicht zeichnen kann (zum Beispiel ein Emoji), werden gekennzeichnet: Sie werden
  nicht graviert.

Mit einer früheren Version gespeicherte Einstellungen, bei denen die Höhe die der Schrift war, werden beim
Öffnen einmalig umgerechnet: Die Teile behalten dieselbe Textgröße.

## Bild { #image }

Ein Bild wird als **Vektor** (Umrisse) oder **Raster** (Punkte, wie ein Foto) graviert, mit seiner
**Größe**; sein **Versatz**, Helligkeit und Kontrast stehen unter **Weitere Einstellungen**. **In Form
einpassen** verkleinert das Bild, damit es vollständig innerhalb des Schnitts bleibt. Ein Vektorbild wird
immer 1 mm vor dem Rand beschnitten: Die Gravur berührt den Schnitt nicht.

## Serie { #série }

Der Abschnitt **Serie** ordnet mehrere Untersetzer auf der Platte des Lasergravierers an:

- die Zeilen des Textes (als Los) und die mit **Zur Platte hinzufügen** hinzugefügten **Entwürfe** (Text,
  Bild oder beides);
- die Anzahl der **Exemplare** jedes Entwurfs;
- die Größe der **Platte** und der **Abstand** zwischen den Teilen.

Der Reiter **Serie** der Vorschau zeigt die Platte so, wie sie platziert wird. Die Anordnung behält die beste
Platzierung zwischen einem Raster (gerade oder bei runden versetzt) und der Verschachtelung: 6 runde
Untersetzer von 90 mm passen auf eine Platte von 300 × 200 mm. Die Exemplare, die nicht passen, werden
**vor** dem Platzieren unten im Fenster angekündigt und auf einer 2. Platte neben der ersten platziert. Ein
Untersetzer, der größer als die Platte ist, wird weggelassen, mit einer Meldung. **Importieren** wird zu **N
Untersetzer platzieren**, und die Plattengröße wird für das nächste Mal gespeichert.

Nach dem Platzieren nennt eine Benachrichtigung die Anzahl der Teile und die Größe des Ganzen.

## Meldungen { #messages }

Eine unmögliche Einstellung erscheint rot unten im Fenster, mit der einzuhaltenden Grenze (zum Beispiel der
erlaubte Größenbereich von 50 bis 150 mm), und **Importieren** bleibt ausgegraut, bis sie behoben ist (außer
eine Platte ist bereit). **Zurücksetzen** unten im Fenster stellt die Standardwerte für Form, Text, Bild und
Exemplare wieder her; die Texte, die Bilddatei, die Entwürfe der Platte und die Ebenen bleiben.
