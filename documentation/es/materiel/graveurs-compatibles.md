# Grabadores compatibles

Laser Studio Pro controla grabadores y cortadores láser que funcionan con **GRBL** y se conectan al
ordenador por **USB**. Es el caso de la mayoría de los grabadores de diodo vendidos a particulares y
talleres.

## GRBL en pocas palabras

**GRBL** es un pequeño programa libre, instalado en la placa electrónica del grabador. Recibe del ordenador
líneas de texto, el **G-Code** («ir a X 10 Y 20», «encender el láser al 50 %»), y las convierte en
movimientos de los motores y potencia del láser. Laser Studio Pro prepara este G-Code a partir de sus
dibujos y fotos, y después se lo envía línea a línea a GRBL.

Como muchos fabricantes usan GRBL (o una variante compatible, como grblHAL o las placas ESP32 que lo
imitan), el mismo programa puede controlar máquinas de marcas distintas.

## ¿Cómo saber si su grabador funciona con Laser Studio Pro? { #tester-son-graveur }

Su grabador tiene muchas posibilidades de funcionar si una de estas afirmaciones es cierta:

- su manual menciona **GRBL**, o **LaserGRBL** como programa recomendado;
- funciona con **LightBurn** eligiendo un dispositivo de tipo «GRBL»;
- se conecta por **USB** y aparece como un puerto serie (COM3, `/dev/ttyUSB0`…).

Para estar seguro, lo más sencillo es probar:

1. [instale Laser Studio Pro](../installation.md), conecte y encienda el grabador;
2. en el panel **Grabadora** del paso **Grabar**, elija el puerto y haga clic en **Conectar** (véase
   [Ajustar el grabador](../guide/regler-le-graveur.md));
3. si el estado pasa a **Listo**, su grabador habla GRBL. Al conectar, Laser Studio Pro lee su configuración
   y le avisa si un ajuste importante plantea un problema (modo láser desactivado, sin homing…).

¿El grabador no responde? Compruebe la **velocidad** de enlace junto al puerto (115 200 baudios sirve para
la mayoría de los grabadores, otros piden 250 000 o un valor más antiguo), y que ningún otro programa
(LightBurn, LaserGRBL…) esté usando ya el puerto. **Ayuda › Registro de diagnóstico…** muestra los intentos
de conexión: es lo que hay que adjuntar a una [petición de ayuda](../obtenir-de-l-aide.md).

## Grabadores probados

Estos grabadores han sido usados con Laser Studio Pro por el equipo o por usuarios. Las características
proceden del **catálogo de máquinas** integrado en el programa, que solo recoge lo que publica el fabricante
(ficha de producto, manual), con sus fuentes.

Los **grabadores de referencia** del equipo son la **Elegoo Phecda 10 W** y la **Elegoo Phecda 20 W**:
Laser Studio Pro se prueba primero en ellas.

| Grabador | Área de trabajo | Tamaño del punto | Velocidad máxima | Láser | Notas |
|---|---|---|---|---|---|
| **Elegoo Phecda 10 W** | 400 × 400 mm | 0,06 × 0,06 mm | X 25 000, Y 18 000 mm/min | diodo 10 W, 455 nm | grabador de referencia del equipo |
| **Elegoo Phecda 20 W** | 400 × 400 mm | 0,07 × 0,13 mm | X 25 000, Y 18 000 mm/min | diodo 20 W, 455 nm | grabador de referencia del equipo |
| **Longer Ray5** | 400 × 400 mm (versión 10 W) | 0,06 × 0,06 mm (versión 10 W) | 10 000 mm/min (versión 10 W) | diodo, 455 nm | grabador de dos ejes, sin Z: véase abajo |

Para la Longer Ray5, el catálogo solo conoce la versión 10 W; las demás versiones se crean con **+ Nueva
máquina**, a partir de las dimensiones de su manual.

**Grabadores de dos ejes (sin Z).** Algunos grabadores, como la Longer Ray5, no tienen motor para subir o
bajar el cabezal y solo indican su posición en X e Y. Hasta la versión 3.0.5, Laser Studio Pro los creía
mudos justo después de conectar. Desde la **3.0.6**, se leen con normalidad: use al menos esa versión. La
Ray5 (como otras placas ESP32) también tarda en arrancar: Laser Studio Pro espera hasta 10 segundos su
primera respuesta al conectar.

## Los demás grabadores del catálogo

El catálogo conoce otros modelos GRBL del mercado: Atomstack, Creality, Elegoo, Longer, Ortur, Sculpfun y
xTool (modelos GRBL como el D1 Pro). Elegir su modelo ajusta de una vez el tamaño de la mesa, el tamaño del
punto y la velocidad máxima:

- en el primer arranque, en la ventana **Primeros pasos**, botón **Abrir el catálogo**;
- o en **Archivo › Ajustes… › Ajustes del grabador › Desde el catálogo…**.

No se envía nada al grabador: solo se crea el perfil de máquina en Laser Studio Pro. El equipo no ha probado
todos estos modelos; si hablan GRBL por USB, deberían funcionar.

¿Su máquina no está? En **Ajustes del grabador**, haga clic en **+ Nueva máquina** e introduzca el ancho y la
profundidad del área de trabajo, y el tamaño del punto, según el manual. Quien se sienta cómodo también
puede describir su máquina en un archivo YAML, en la carpeta `machines/` de los datos de la aplicación
(formato descrito en
[el repositorio](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/src/laser_studio/resources/machines/README.md)).

¿Su grabador funciona bien con Laser Studio Pro y no está en la tabla? Díganoslo
([Obtener ayuda](../obtenir-de-l-aide.md)): se añadirá a la lista.

## Lo que no se admite

- **Láseres CO2 con controlador Ruida** (o Trocen, TopWisdom): no hablan GRBL.
- Láseres **galvo** (con espejos, a menudo para marcar metal) y láseres de **fibra** con controlador EZCAD.
- Los grabadores que solo se controlan con su propia aplicación o por la red, como los modelos recientes de
  xTool (S1, F1…).
- La conexión directa por **Wi-Fi** o por la red: Laser Studio Pro habla con el grabador a través del cable
  USB. Para grabar a distancia, el [Compagnon](../compagnon.md) (una Raspberry Pi o un PC conectado al
  grabador) hace de enlace.

## Véase también

- [Errores y alarmas de GRBL](erreurs-grbl.md): lo que significan los mensajes del grabador.
- [Ajustar el grabador de una vez por todas](../guide/regler-le-graveur.md).
