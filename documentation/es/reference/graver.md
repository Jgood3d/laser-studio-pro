# El paso Grabar

**Grabar** muestra lo que hará el láser, coloca el trabajo en la mesa y controla el grabador. El G-Code se
calcula ahí solo, sin botón que pulsar.

![El paso Grabar: la vista previa del recorrido del láser, la columna derecha y el panel del grabador abajo (interfaz en francés)](../images/screenshots/06-onglet-graver.png)

## La vista previa

En el centro, la **vista previa 2D del recorrido del láser**: el trabajo en la mesa, en su lugar real, con
los colores del material elegido. Se recalcula un momento después de cada cambio (dibujo, capas, ajustes,
posición); durante el cálculo, **Cancelar** lo detiene y conserva el G-Code anterior.

A la derecha de la vista previa, las lupas **+** y **−** hacen zoom, y el botón **Simular** (▶) reproduce el
recorrido del láser en unos quince segundos, en el orden en que se grabará.

## La columna derecha

**Lanzamiento.** Un solo botón grande, cuyo texto dice lo que queda por hacer: **Conectar**, **Origen**
(homing), **Encuadrar** y después **Iniciar**; durante un grabado, **Pausa** o **Reanudar**; **Desbloquear**
en caso de alarma; **Reanudar el trabajo** tras una parada. Cuando no se puede enviar nada, una frase dice
por qué, con un botón hacia la página donde corregirlo. Dos pequeños botones son útiles a veces: **Iniciar
sin encuadrar** (volver a grabar una pieza ya colocada) y **Omitir el origen** (grabador sin homing, véase
[Origen y encuadre](../comprendre/origine-et-cadrage.md)).

**Visualización.** El material de la vista previa, e interruptores: **Invertir vista previa**, **Vista previa
negativa**, **Ocultar movimientos rápidos**. Debajo, la leyenda: desplazamientos, sobrebarrido, lo ya
grabado durante el envío, segmentos de cada capa.

**Posición del trabajo en la mesa.** **Punto de anclaje** (**Abajo-izquierda (0,0)** o **Centro**) y
**Desplazamiento X / Y (mm)**: dónde se grabará el trabajo (véase
[Origen y encuadre](../comprendre/origine-et-cadrage.md)).

**Generación.** **Optimizar el recorrido**: el orden de los trazados se elige para limitar los
desplazamientos en vacío.

Debajo, las **estadísticas** del trabajo: número de líneas, dimensiones, **tiempo estimado**. Tras algunos
grabados en la misma máquina, la estimación se ajusta a las duraciones reales.

La pequeña flecha **»** arriba de la columna, o **Ctrl+B**, la pliega para dar todo el ancho a la vista
previa.

## El panel inferior

Solo aparece en **Grabar**. **Ctrl+J**, o un clic en una de sus pestañas, lo despliega o lo pliega; se
despliega solo cuando arranca un grabado y en caso de alarma.

**Grabadora**

- **G-Code enviado**: las líneas aparecen ahí a medida que se envían.
- **Conexión**: el puerto, la velocidad de enlace (115 200 baudios para la mayoría de los grabadores), el
  botón para actualizar la lista de puertos, **¿No aparece el puerto?** (ⓘ) y **Conectar GRBL**. El campo de
  debajo envía una orden GRBL escrita a mano (`$$`, `$H`, `$X`…).
- **Comandos y movimientos manuales**: las flechas mueven el cabezal según el **Paso (mm)** elegido, a la
  **Velocidad** elegida; la casa lanza el homing. Debajo, la posición del cabezal en X, Y y Z.
- **Trabajos**: encuadrar, encuadrar el contorno, **Centro del trabajo**, **Fijar el origen aquí**, ir al
  origen, repetir el último trabajo, reanudar un trabajo interrumpido y después un botón por **macro** (y el
  que abre sus ajustes). La información emergente de cada botón da su nombre.

**Consola / G-Code**: todas las respuestas del grabador, incluidos los mensajes de error (`error:N`,
`ALARM:N`: véase [Errores y alarmas de GRBL](../materiel/erreurs-grbl.md)).

**Cola de trabajos**: varios trabajos para grabar uno tras otro.

**Compagnon**: los trabajos enviados a un [Compagnon](../compagnon.md), para grabar a distancia.

## Lanzar un grabado

1. Coloque el material y haga el **enfoque** ([Enfoque](../comprendre/focale.md)).
2. **Encuadre** (F6): el cabezal recorre el contorno del trabajo, con el láser apenas encendido. Ajuste y
   vuelva a encuadrar.
3. Gafas, extracción y después **Iniciar** (o **Ctrl+Intro**). Una única ventana resume la seguridad y lo
   que pueda fallar (salida de la mesa, grabador sin homing…); confirme.
4. Una **cuenta atrás** de 5 segundos, con un pitido cada segundo, le da tiempo de ponerse las gafas;
   **Cancelar** (o Esc) lo detiene todo. Su duración se ajusta en la **Configuración GRBL** (**Cuenta atrás
   antes del grabado**).
5. El grabado se abre en **su propia pestaña**, junto a **Grabar**, con su avance y los botones **Pausa**,
   **Detener** y **Parada de emergencia**. **Grabar** queda libre para preparar lo siguiente.

Un G-Code que ya no corresponde al dibujo **nunca** se envía al grabador. El botón rojo **Parada de
emergencia** (o **F9**), arriba de la ventana en cuanto hay un grabador conectado, detiene todos los
grabados. Lo que sigue está en [Durante el grabado](../guide/pendant-la-gravure.md).

## Para ir más lejos

La ayuda detallada describe cada caso del bloque **Lanzamiento** (reanudar tras una alarma, cuestiones de
cálculo, G-Code importado…): véase [Las tres pestañas principales](../aide/index.md#les-trois-onglets-principaux).
