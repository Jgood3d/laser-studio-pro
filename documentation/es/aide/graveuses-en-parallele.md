# Varios grabadores en paralelo

En un grabador de Compagnon, **Enviar al láser** abre una pestaña de seguimiento para este grabado, con el
nombre del grabador: vista previa 2D de su G-code con el cabezal y las líneas ya grabadas, avance, y sus
botones **Pausa** / **Reanudar**, **Detener** y **Parada de emergencia**. El panel **Grabadora** queda libre
de inmediato: prepare el siguiente trabajo, elija otro grabador (del mismo Compagnon o de otro) y láncelo;
cada grabado tiene su pestaña.

Un grabador cuya pestaña está abierta aparece en gris en la lista de puertos: cierre su pestaña (la cruz)
para volver a elegirlo. Cerrar la pestaña de un grabado sin terminar pide confirmación y no lo detiene:
continúa en el Compagnon. La **Parada de emergencia** del encabezado (F9) detiene todos los grabados en
curso; la de una pestaña solo detiene el suyo. Igualmente, la **Pausa** / **Reanudar** del encabezado se
aplica a todos, la de una pestaña solo al suyo. Un grabador ocupado por su pestaña no se puede volver a
conectar al panel.

**▶ Ejecutar cola (una tras otra)** (pestaña *Cola de trabajos* del panel inferior) envía toda la cola a
**una sola** pestaña de grabado, en el grabador del panel (USB o Compagnon): muestra el trabajo actual y su
lugar en la cola («Trabajo 2/5»), su estado y su avance. Cada trabajo que termina bien lanza el siguiente;
el primero que falla (parada, alarma, corte de luz) detiene la cola, y la pestaña muestra dónde. El grabador
queda ocupado, en gris en la lista de puertos, hasta el final de la cola. Una vez terminada, la cola se
vacía; si se detiene, se queda en la pestaña *Cola de trabajos*.

Cuando la cola procede de un dibujo repartido en varias placas, se detiene después de cada una: la pestaña
muestra **Cambie el material**. Coloque la nueva plancha y pulse **Material colocado: continuar**; nada empieza sin
ese clic. Si detiene la cola en ese momento, solo quedan en ella las placas por grabar.

Un grabado USB detenido antes del final (parada, alarma, corte de luz) se reanuda desde su pestaña:
**Reanudar desde Grabar** cierra la pestaña, devuelve el grabador al panel inferior con su punto de parada y
abre **Grabar**, donde el bloque *Lanzamiento* lleva a **Desbloquear**, **Origen** y después **Reanudar el
trabajo** (F8). La reanudación arranca entonces en una nueva pestaña de grabado: su vista previa muestra
todo el trabajo con las líneas ya grabadas, y el historial de grabados anota «reanudado en la línea N». Una
reanudación solo se puede lanzar una vez. El panel inferior debe estar libre (desconecte antes otro
grabador), y tras un corte de luz hay que esperar a que el puerto se vuelva a abrir.

Un grabado de Compagnon **interrumpido** (parada de emergencia, corte de luz, error del grabador) se reanuda
de la misma manera: **Reanudar desde Grabar** cierra la pestaña, conecta el panel inferior a esa máquina y
abre **Grabar**. Un grabado cancelado no se puede reanudar. En general, conectar el panel a una máquina de
Compagnon cuyo último grabado se interrumpió propone reanudarlo: mismo bloque *Lanzamiento*, misma
confirmación, mismo F8. Es el Compagnon el que reanuda el grabado, y rechaza:

- una reanudación sin nuevo homing si la posición se ha perdido: haga **Origen** y después reanude. Solo una
  máquina cuyos ajustes dicen que no tiene homing ($22=0) reanuda sin él, con el aviso habitual; en caso de
  duda (ajustes ilegibles), el homing es obligatorio;
- una segunda reanudación del mismo grabado, aunque dos ordenadores hagan clic a la vez.

Solo se propone el último grabado de la máquina: si le siguió otro, la pieza probablemente ha cambiado; los
anteriores quedan en el historial de la pestaña **Compagnon**. Un Compagnon demasiado antiguo para hacer
estas comprobaciones se señala: Laser Studio exige entonces el homing por sí mismo, e invita a actualizar el
paquete del Compagnon.

Los grabados que ya están en curso en los Compagnon cuando arranca Laser Studio (lanzados antes de cerrarlo,
o desde otro ordenador) vuelven a abrir cada uno su pestaña, con su G-code descargado del Compagnon y lo ya
grabado. Igualmente, conectar el panel **Grabadora** a un grabador que está grabando abre la pestaña de su
grabado y libera el panel.

Un grabador USB también tiene su pestaña de seguimiento: el panel **Grabadora** le pasa el enlace serie ya
abierto (sin volver a abrirlo, así se conserva el homing) y queda libre para otro grabador. Este ordenador
envía él mismo las líneas: la pestaña no se cierra hasta que el grabado termina o se detiene, y salir de
Laser Studio lo detiene. Al cerrar la pestaña, el grabador vuelve al panel, todavía conectado; tras una
parada, **Reanudar** en el panel vuelve a empezar desde donde se detuvo el grabado.
