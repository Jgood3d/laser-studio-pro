# Origen, homing y encuadre

Para que un dibujo se grabe **en el lugar correcto** del material, el grabador debe saber dónde está su
cabezal, y usted debe saber dónde va a grabar. Tres ideas responden a esto.

## El homing: el cabezal aprende su posición

El **homing** lleva el cabezal contra sus topes (los **finales de carrera**), en una esquina de la mesa. Una
vez allí, conoce su posición exacta: es el punto 0, 0 de la máquina. Una pieza colocada en la esquina de la
mesa se grabará entonces en la esquina de la mesa, cada vez.

- Haga el homing **en cada encendido** del grabador, y tras una alarma o una parada de emergencia: la
  posición ya no es fiable.
- Se lanza con el botón **Origen** del bloque **Lanzamiento** (paso **Grabar**), con el icono de la casa del
  panel **Grabadora**, o en la ventana **Primeros pasos**. La casilla **Incluir $H (homing automático al
  inicio)** de la **Configuración GRBL** también hace uno al principio de cada trabajo.

**¿Sin finales de carrera?** Algunos grabadores no tienen. Laser Studio Pro lo detecta al conectar (ajuste
`$22` de GRBL) y a partir de ahí no envía nunca la orden de homing. El origen es la posición del cabezal
**al encender el grabador**: lleve el cabezal a mano a la esquina delantera izquierda antes de encenderlo.

## El origen del trabajo: dónde se coloca el dibujo

En el paso **Grabar**, el marco **Posición del trabajo en la mesa** indica dónde se grabará el trabajo:

- **Punto de anclaje**: **Abajo-izquierda (0,0)** coloca la esquina inferior izquierda del trabajo en el
  origen, **Centro** coloca ahí su centro;
- **Desplazamiento X (mm)** y **Desplazamiento Y (mm)** mueven el trabajo desde ese punto.

La vista previa muestra el trabajo en la mesa, en su lugar real. Laser Studio Pro le avisa antes del envío
si el trabajo sobresale de la mesa.

**Fijar el origen aquí.** En el marco **Trabajos** del panel **Grabadora**, este botón convierte la posición
actual del cabezal en el punto 0, 0 del trabajo (orden `G92 X0 Y0`). Práctico sin finales de carrera, o
para grabar en un objeto ya colocado: lleve el cabezal sobre la esquina deseada con las flechas de
movimiento y haga clic. Con el punto de anclaje **Centro**, lleve el cabezal al centro de la pieza.

**Omitir el origen.** En el paso **Origen** del bloque **Lanzamiento**, este pequeño botón no envía nada al
grabador y pasa al paso siguiente: el cero del trabajo es entonces la posición del cabezal al encender, o la
fijada con **Fijar el origen aquí**. Esta elección dura hasta la desconexión, una alarma o una pérdida de
posición.

## El encuadre: comprobar antes de grabar

Antes de cada grabado, **encuadre**: el cabezal recorre el contorno del trabajo con el láser apenas
encendido (0,5 % de potencia por defecto), lo justo para ver el punto de luz sin marcar el material.

| Orden | Lo que hace el cabezal |
|---|---|
| **Encuadrar**, **F6** | recorre el rectángulo que contiene todo el trabajo |
| **Encuadrar el contorno**, **Mayús+F6** | recorre lo más cerca posible lo que se va a grabar o cortar, útil para una forma redonda |
| **Centro del trabajo** | el láser queda encendido, inmóvil, en el centro del trabajo (30 segundos como máximo, o hasta el segundo clic): práctico para colocar una medalla redonda |

Si la pieza sobresale del material, mueva el material (o el trabajo) y vuelva a encuadrar. El bloque
**Lanzamiento** vuelve a pedir un encuadre en cuanto cambian la posición del trabajo o el G-Code; el pequeño
botón **Iniciar sin encuadrar** sirve para volver a grabar una pieza que ya está en su sitio.

¿No se ve el punto de luz? Suba la **Potencia del encuadre** en **Archivo › Ajustes… › Configuración GRBL**:
1 o 2 % basta en algunos diodos. Póngase las gafas de protección, incluso para encuadrar.

## Véase también

- [Ajustar el grabador de una vez por todas](../guide/regler-le-graveur.md)
- [Durante el grabado](../guide/pendant-la-gravure.md): reanudar tras una parada.
