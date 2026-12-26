# 10. No funciona, ¿qué hago?

**El puerto del grabador no aparece en la lista.**
Véase el § 3.2: controlador USB en Windows, grupo `dialout` en Linux, cable USB de datos.

**El grabado se detiene justo después de arrancar, con un mensaje de error.**
Mire la pestaña **Consola / G-Code** del panel inferior (paso **Grabar**): la respuesta del grabador está
escrita ahí (`error:…` o `ALARM:…`). Una alarma tras un movimiento indica a menudo que el trabajo sale del
área de trabajo: compruebe el tamaño de la mesa en los Ajustes del grabador y la posición del trabajo en el
paso **Grabar**. El significado de cada código se explica en la página
[Errores y alarmas de GRBL](../materiel/erreurs-grbl.md).

**El grabador está en «Alarma».**
Haga el homing, o haga clic en **Desbloquear** (en el bloque **Lanzamiento** de **Grabar**, o en el panel
Grabadora). Una alarma señala a veces un problema real (final de carrera tocado, un golpe): mire la máquina
antes de desbloquear.

**El botón del bloque Lanzamiento no propone Iniciar.**
Indica lo que falta: grabador por conectar, homing por hacer, encuadre por hacer, cálculo en curso… Si el
cálculo se detiene (nada que grabar, objetos en una capa desactivada), el motivo aparece en rojo en el
bloque, con un botón hacia la página donde corregirlo.

**El grabado sale desplazado en el material.**
Haga el homing tras cada encendido y encuadre (F6) antes de cada grabado.

**El grabado es demasiado claro.**
Baje la velocidad o suba la potencia de la capa, poco a poco. Compruebe también el enfoque.

**El grabado está quemado, negro, con bordes borrosos.**
Suba la velocidad o baje la potencia. Un grabado ancho y borroso suele deberse al enfoque.

**El corte no atraviesa.**
Añada una pasada a la capa **Corte**, o baje su velocidad. Compruebe el enfoque: para el corte, cuenta
todavía más.

**Un mensaje habla de «G-Code desactualizado», o el botón indica «Recalcular el G-code».**
Ha cambiado el dibujo o un ajuste desde el último cálculo. Abra **Grabar**: el G-Code se recalcula ahí
solo. Tranquilo: un G-Code que ya no corresponde al dibujo nunca se envía al grabador.

**No encuentro un comando.**
Pulse **F3** y escriba algunas letras de su nombre: la lista indica dónde está y da su atajo.

**Necesito más detalles.**
La ayuda completa se abre en su navegador con la tecla **F1**: ahí se describen todas las pestañas y todas
las herramientas.
