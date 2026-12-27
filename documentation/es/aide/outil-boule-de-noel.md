# Bola de Navidad

[‹ Volver a las herramientas](outils.md)

**Herramientas › Bola de Navidad…** Una bola calada para colgar del árbol, con un nombre y un motivo: copos
de nieve, estrellas, abetos, Papá Noel, muñeco de nieve, regalos, acebo, campana, vela, guirnalda… Una lista
de nombres da una bola por nombre. La vista previa tiene una pestaña **Plano**, que muestra los contornos
que se cortan realmente (la rueda hace zoom), y una pestaña **3D**.

Los ajustes están ordenados en secciones, las de esta página. Un ajuste sin efecto queda oculto: el filete
solo aparece para un nombre grabado, el número y el tamaño de los motivos solo si se elige un motivo, el
agujero solo si la bola tiene colgador.

## Partir de un modelo { #partir-dun-modèle }

La banda superior muestra los modelos dibujados con su nombre y su fuente. Un clic en un modelo copia sus
ajustes (motivo, disposición, banda, relleno…); el nombre, la fuente, las dimensiones y las capas siguen
siendo los suyos, y todo se puede cambiar después. El modelo cuyos ajustes coinciden exactamente con la
página queda seleccionado.

## Nombre { #prénom }

- **Nombres**: un nombre por línea, una bola por nombre (100 como máximo). **Importar un CSV…** llena la
  lista a partir de una hoja de cálculo.
- **Fuente**, **Negrita**, **Cursiva**: todas las fuentes del sistema. Las fuentes que acompañan al programa
  (Rubik, Dancing Script) tienen licencia SIL OFL: puede grabar y vender sus bolas; una fuente del sistema
  conserva su propia licencia. Un carácter que la fuente no sabe dibujar (un emoji, por ejemplo) se señala
  bajo el nombre: faltaría en el corte.
- **El nombre va**:
    - **Recortado**: las letras se recortan en la madera y se sueldan al aro, la bola queda calada;
    - **Grabado en una banda**: el nombre se graba en una banda llena que cruza la bola, con un filete
      grabado alrededor si lo marca.
- **Letras sujetas por** (nombre recortado): **Una barra** bajo las letras, **Dos barras** (debajo y
  encima), o **Solo el aro**, para una fuente cursiva ancha que toca el aro por ambos lados.
- **Unir puntos y acentos** (marcado por defecto): el punto de una i o de una j, un acento, una diéresis, un
  guion o una letra que no toca nada serían piezas sueltas, que se caerían al cortar. Se unen al resto con
  **puentes** de 1,5 mm, dibujados **en verde** en la vista previa. Con la casilla desmarcada, lo que se
  caerá se dibuja **en ámbar** y un aviso propone las tres soluciones: unir, dos barras o grabar.
- **Altura de las letras**: es la altura de las **mayúsculas** (la letra «H»), como en las demás
  herramientas de texto; en automático, el nombre llena el espacio libre. **Posición vertical**: la altura
  del nombre respecto al centro de la bola.

Un nombre largo se vuelve pequeño: por debajo de **4 mm** de alto, las letras recortadas son demasiado finas
para aguantar; por debajo de **3 mm**, las letras grabadas se leen mal. Un aviso lo indica, sin bloquear la
importación: agrande la bola, acorte el nombre o grábelo. Un nombre de más de 40 caracteres se rechaza.

## Bola { #boule }

- **Diámetro**: de 30 a 400 mm. **Ancho del aro**: el ancho del círculo de madera, hasta una cuarta parte
  del diámetro (el campo se detiene ahí).
- **Colgador**: un anillo, un tapón, un capuchón o ninguno. La pared alrededor del agujero del hilo es de al
  menos 1,8 mm, y del 3 % del diámetro en una bola grande, que pesa más.
- **Silueta**: la bola sola o con cuernos de reno.

## Motivo { #motif }

El motivo, su disposición (colgantes del aro, arriba y abajo, arriba o abajo), su estilo, el número de
motivos y su tamaño. **Distancia al aro** los acerca al centro; **Colgante** ajusta el ancho del hilo que
une un motivo colgante al aro (automático por defecto). Las estrellas y el copo «Estrella» se sujetan por
su cuerpo, no por una punta, y ninguna unión baja de 1,2 mm.

## Relleno { #remplissage }

Rayas, celosía, punto, ondas u hojas encima y debajo del nombre, con el paso del motivo.

## Capas y hoja { #calques-et-feuille }

La capa de corte, la capa de grabado (nombre grabado) y el tamaño de la hoja de material.

## Serie de nombres { #série-de-prénoms }

Con varios nombres, una lista muestra el **Estado** de cada uno: ✓, el número de puentes añadidos, o lo que
falla (pieza que se caería, letras demasiado pequeñas, carácter ausente, nombre demasiado largo). Haga clic
en un nombre para ver su bola en la vista previa. La parte inferior de la ventana da el número de bolas y de
hojas; las bolas se calculan mientras escribe, y la importación solo las coloca.

Las bolas se disponen en cuadrícula en hojas del tamaño elegido, colocadas una junto a otra. Si la serie
ocupa más de una, las bolas quedan seleccionadas tras la importación y el mensaje propone el **Anidado
automático** para disponerlas lo más juntas posible.

## En el lienzo { #sur-le-canevas }

Cada bola es **un grupo**: su contorno, sus calados y su grabado se mueven con un clic (doble clic para
entrar en el grupo). Los contornos van a la capa de corte, el nombre grabado y su filete a la capa de
grabado.

**Restablecer**, abajo de la ventana, vuelve a poner las dimensiones, el colgador, los motivos, el nombre
recortado, los puentes y el relleno por defecto; los nombres, la fuente, las capas y la hoja se conservan.
Un ajuste imposible (aro demasiado ancho para el diámetro…) se señala en rojo en el mismo lugar, e
**Importar** queda en gris hasta que se corrija.
