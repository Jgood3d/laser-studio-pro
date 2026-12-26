# Errores y alarmas de GRBL

El grabador responde a cada línea que Laser Studio Pro le envía. Cuando algo va mal, responde con un
código: `error:N` (una línea rechazada) o `ALARM:N` (la máquina se pone en seguridad). Esta página explica lo
que significa cada código y qué hacer.

Los códigos de abajo son los de **GRBL 1.1**, la versión de la mayoría de los grabadores de diodo. Las
variantes (grblHAL, placas ESP32, firmwares propios de algunos fabricantes) suelen conservar los mismos
números, pero pueden añadir otros: en caso de duda, el manual del fabricante es la referencia.

## ¿Dónde ver el mensaje?

- En el paso **Grabar**, panel inferior, pestaña **Consola / G-Code**: cada respuesta del grabador está
  escrita ahí. Un error durante un grabado aparece como `!!! ERREUR GRBL : error:N` (esta línea de la
  consola está en francés en todos los idiomas).
- La insignia de estado, arriba de la ventana, y el panel **Grabadora** muestran **Alarma** cuando el
  grabador está en alarma.
- **Ayuda › Registro de diagnóstico…** guarda el rastro de las conexiones y los errores, para adjuntarlo a
  una [petición de ayuda](../obtenir-de-l-aide.md).

## Lo que hace Laser Studio Pro

**Un error (`error:N`) durante un grabado** detiene el trabajo: Laser Studio Pro pone el grabador en pausa y
después lo reinicia, para que no ejecute las líneas ya enviadas (el grabador guarda por adelantado una
pequeña reserva de líneas). El mensaje `>>> Error de GRBL: máquina detenida` lo indica en la consola. La
posición del cabezal puede haberse perdido: se propone un nuevo homing antes del siguiente grabado, y
**Reanudar el trabajo** (o **F8**) permite volver a empezar desde el punto de parada
([Durante el grabado](../guide/pendant-la-gravure.md)).

**Una alarma (`ALARM:N`)** bloquea el grabador: rechaza cualquier movimiento y cualquier G-Code hasta que se
desbloquee. Laser Studio Pro también se niega entonces a enviar un trabajo o mover el cabezal, y el bloque
**Lanzamiento** de **Grabar** propone **Desbloquear** (la orden `$X`) y después **Origen** (homing).
Desbloquear sigue siendo siempre una acción voluntaria: una alarma puede señalar un problema mecánico real.
**Mire la máquina antes de desbloquear.**

Laser Studio Pro también evita algunos errores de antemano: por ejemplo, si su grabador no tiene homing
(`$22=0`), la casilla **Incluir $H (homing automático al inicio)** queda desmarcada y en gris, para que GRBL
no rechace el trabajo con `error:5`.

## Las alarmas

| Código | Qué significa | Qué hacer |
|---|---|---|
| `ALARM:1` | **Final de carrera tocado** durante un movimiento (límites físicos). La posición probablemente se ha perdido. | Compruebe que nada bloquea el cabezal y que el trabajo cabe en la mesa, después **Desbloquear** y vuelva a hacer el homing. |
| `ALARM:2` | **Límites de software**: el movimiento pedido sale del área de trabajo conocida por el grabador. La posición se conserva. | El trabajo sobresale de la mesa: compruebe su posición en **Grabar** y el tamaño de la mesa en los **Ajustes del grabador**. Después **Desbloquear**. |
| `ALARM:3` | **Reinicio durante un movimiento** (parada de emergencia, reset). La posición probablemente se ha perdido. | Es normal tras una **parada de emergencia (F9)**. **Desbloquear**, después homing, y **Reanudar el trabajo** si hace falta. |
| `ALARM:4` | Sonda: no estaba en el estado esperado al principio. | Afecta a las máquinas con sonda (raro en un grabador láser). Compruebe la sonda y su cableado. |
| `ALARM:5` | Sonda: no ha tocado nada dentro del recorrido previsto. | Igual que arriba. |
| `ALARM:6` | Homing interrumpido por un reinicio. | Vuelva a lanzar el homing sin interrumpirlo. |
| `ALARM:7` | Homing interrumpido: puerta de seguridad abierta. | Cierre la tapa o la puerta y vuelva a lanzar el homing. |
| `ALARM:8` | Homing: el cabezal no ha logrado separarse del final de carrera. | Compruebe el interruptor y su cable. El ajuste `$27` (distancia de separación) quizá es demasiado bajo. |
| `ALARM:9` | Homing: **final de carrera no encontrado** dentro de la distancia de búsqueda. | Compruebe los interruptores y sus cables. Un grabador **sin finales de carrera** no puede hacer homing: desactívelo (véase [Ajustar el grabador](../guide/regler-le-graveur.md), § 3.3). |

## Los errores más frecuentes

| Código | Qué significa | Qué hacer |
|---|---|---|
| `error:1` | Una línea no empieza por una letra de orden. | A menudo un G-Code de otro programa, o un texto escrito en la consola. Compruebe el archivo; con un G-Code de Laser Studio Pro, vuelva a calcularlo. |
| `error:2` | Número mal escrito o ausente. | Igual que arriba. |
| `error:3` | Orden `$` desconocida para este grabador. | La orden escrita en la consola no existe en este firmware. |
| `error:5` | **Homing desactivado** en este grabador (`$22=0`), pero se ha pedido un homing (`$H`). | Desmarque **Incluir $H** en **Archivo › Ajustes… › Configuración GRBL**, o active el homing (`$22=1`) si la máquina tiene finales de carrera. |
| `error:8` | Orden `$` rechazada: el grabador no está en reposo (grabado en curso, pausa). | Espere al final del trabajo, o deténgalo, antes de leer o escribir los ajustes. |
| `error:9` | **G-Code rechazado: el grabador está en alarma** (o en movimiento manual). | **Desbloquear** o haga el homing, y vuelva a empezar. |
| `error:15` | Movimiento manual fuera de los límites de la mesa. | Mueva el cabezal menos lejos, o haga el homing para que el grabador conozca su posición. |
| `error:20` | Orden G-Code no admitida. | A menudo un G-Code previsto para otra máquina (fresadora, impresora 3D). |
| `error:22` | Velocidad de avance (`F`) no definida. | Archivo G-Code incompleto: vuelva a calcularlo, o añada una velocidad. |
| `error:33` | Destino de movimiento no válido (a menudo un arco mal definido). | Vuelva a calcular el G-Code; si el archivo viene de otro sitio, rehágalo en su programa de origen. |

## Los demás códigos de error

Aparecen pocas veces con un G-Code producido por Laser Studio Pro. Suelen señalar un archivo de otro
programa, una orden escrita a mano o un ajuste de la placa.

| Código | Qué significa |
|---|---|
| `error:4` | Valor negativo donde solo se admite uno positivo. |
| `error:6` | Impulso de paso de los motores demasiado corto (`$0` inferior a 3 µs). |
| `error:7` | No se ha podido leer la memoria de la placa (EEPROM): ajustes restablecidos por defecto. Vuelva a leer y comprobar la configuración (**Leer desde la máquina**). |
| `error:10` | Límites de software imposibles sin homing activado. |
| `error:11` | Línea demasiado larga. |
| `error:12` | Frecuencia de pasos demasiado alta (más de 30 kHz): velocidad demasiado alta para este ajuste. |
| `error:13` | Puerta de seguridad abierta. |
| `error:14` | Línea de arranque o de información demasiado larga para la memoria. |
| `error:16` | Orden de movimiento manual mal formada. |
| `error:17` | Modo láser imposible: la salida de potencia (PWM) no está disponible. |
| `error:21` | Dos órdenes incompatibles en la misma línea. |
| `error:23` | Se esperaba un valor entero. |
| `error:24` | Dos órdenes que necesitan ejes en la misma línea. |
| `error:25` | Misma palabra repetida en una línea. |
| `error:26` | Se esperaban ejes y faltan. |
| `error:27` | Número de línea no válido. |
| `error:28` | Falta un valor necesario para la orden. |
| `error:29` | Sistema de coordenadas G59.x no admitido. |
| `error:30` | G53 solo se admite con G0 y G1. |
| `error:31` | Ejes presentes sin una orden que los use. |
| `error:32` | Arco sin eje en el plano elegido. |
| `error:34` | Radio de arco no válido. |
| `error:35` | Arco sin desplazamiento en el plano elegido. |
| `error:36` | Valores presentes pero no usados en la línea. |
| `error:37` | Compensación de longitud de herramienta no asignada al eje correcto. |
| `error:38` | Número de herramienta demasiado grande. |

## ¿El grabador no responde en absoluto?

No es un código GRBL: la insignia muestra **No responde**, o la conexión falla. Véase
[Grabadores compatibles](graveurs-compatibles.md#tester-son-graveur) (puerto, velocidad de enlace, otro
programa que usa el puerto) y [No funciona, ¿qué hago?](../guide/depannage.md).

*Fuente de los códigos: la documentación pública de GRBL 1.1 (proyecto gnea/grbl, archivos
`error_codes_en_US.csv` y `alarm_codes_en_US.csv`), reformulada.*
