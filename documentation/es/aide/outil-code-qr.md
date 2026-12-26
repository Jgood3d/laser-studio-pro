# Código QR

[‹ Volver a las herramientas](outils.md)

**Herramientas › Código QR…** Un enlace, un texto o el acceso a una red Wi-Fi se convierten en un código QR
para grabar: un solo objeto vectorial cuyos módulos vecinos se funden en contornos limpios, listo para el
relleno de grabado.

## Paso a paso

1. En **Contenido**, elija **Enlace o texto** y escríbalo, o **Red Wi-Fi** e indique el nombre de la red, su
   contraseña y su seguridad. Un enlace corto da un código más pequeño, con módulos más grandes.
2. En **Código**, ajuste el tamaño (zona de silencio incluida), la corrección de errores y la zona de
   silencio.
3. Compruebe la vista previa y la línea de debajo (número y tamaño de los módulos) y haga clic en
   **Importar**. El código se coloca como en las demás herramientas; **Deshacer** (Ctrl+Z) lo quita.

## Ajustes

- **Tamaño del código (mm)**: lado del código, zona de silencio incluida.
- **Corrección de errores**: L (7 %), M (15 %), Q (25 %) o H (30 %). Una corrección mayor se lee aunque haya
  módulos dañados, pero necesita más módulos, es decir, módulos más pequeños con el mismo tamaño.
- **Zona de silencio (módulos)**: margen vacío alrededor del código. La norma pide 4; 2 bastan a la mayoría
  de móviles.
- **Invertir**: para un material que apenas oscurece al grabar (pizarra, metal anodizado), se graban el fondo
  y la zona de silencio y los módulos quedan claros. La mayoría de móviles leen un código invertido.
- **Capa de grabado**: la capa que recibe el código (una capa de grabado por defecto).

## Legibilidad

Aparece un aviso bajo los ajustes cuando un módulo mide menos de 0,8 mm: el haz desborda sobre los módulos
claros y el código puede no leerse. Agrande el código, baje la corrección o acorte el contenido. El código
generado también se relee, como lo haría un móvil.

Haga siempre una prueba: grabe el código en un retal y léalo con su móvil antes de lanzar la pieza.

La contraseña Wi-Fi se guarda en claro en el código: cualquiera que lo lea la ve. No se guarda en los ajustes
de la herramienta.
