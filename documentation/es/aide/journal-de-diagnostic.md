# El registro de diagnóstico

Cuando algo no funciona (el grabador no se conecta, un grabado se detiene, el programa arranca mal), el
**registro de diagnóstico** muestra lo que ha pasado. Adjunto a una petición de ayuda, ahorra mucho tiempo.

## Abrirlo y enviarlo

1. Abra **Ayuda › Registro de diagnóstico…**, a ser posible justo después del problema, sin cerrar Laser
   Studio Pro entretanto.
2. Pulse **Copiar**: abajo aparece «Registro copiado: péguelo en su mensaje.».
3. Pegue el texto en su mensaje al soporte (véase [Obtener ayuda](../obtenir-de-l-aide.md)).

**Actualizar** vuelve a leer el registro (después de un nuevo intento de conexión, por ejemplo), **Cerrar**
cierra la ventana. El registro se abre en sus últimas líneas.

## Lo que contiene

Arriba, su instalación:

- la versión de Laser Studio Pro;
- el sistema, la versión de Python, de Qt y de PyQt;
- el tipo de instalación (ejecutable autónomo, o fuentes y paquete Python);
- la carpeta del programa (línea «Programme») y la **carpeta de datos** (línea «Données»): ahí se guardan la
  copia automática, la cola de trabajos, el historial de grabados y las [macros](macros.md);
- el idioma del sistema y las opciones de arranque activas.

El registro está escrito en parte en francés, sea cual sea el idioma de la interfaz: lo lee el soporte.

Después, los últimos mensajes de la sesión (las 3000 últimas líneas como máximo): el arranque del programa,
los intentos de conexión al grabador y sus respuestas, la cola, el envío del G-Code, los cortes del puerto
serie.

No contiene ni sus dibujos ni sus archivos. Los datos personales que algunos grabadores envían al conectarse
(contraseña y nombre del Wi-Fi, direcciones IP y MAC) y su nombre de usuario en las rutas de archivos se
sustituyen por asteriscos.

El registro se queda en memoria: vuelve a empezar de cero cada vez que se arranca Laser Studio Pro. Cópielo
por tanto **antes** de salir del programa.

## Después de un error o un cierre inesperado

Si se produce un error inesperado, Laser Studio Pro sigue funcionando y muestra una ventana **Error
inesperado**, sin bloquear su trabajo: guarde su proyecto por precaución, haga clic en **Copiar el
informe** y péguelo en su mensaje al soporte. El botón **Registro de diagnóstico…** abre el registro
completo. Si se suceden varios errores, solo se muestra una ventana.

Si Laser Studio Pro se cerró de forma abrupta, una ventana lo indica en el siguiente arranque, con el mismo
botón **Copiar el informe**.

Incluso sin el registro detallado, dos archivos se conservan en la **carpeta de datos** (línea «Données»
del registro) de un arranque a otro:

- `errors.log`: las advertencias y los errores, sin datos personales; nunca supera 1 MB y se conservan los
  tres anteriores (`errors.log.1` a `errors.log.3`);
- `crash_trace.previous.log`: lo que se registró en el último cierre inesperado, con su nombre de usuario
  oculto (`crash_trace.log` para la sesión en curso).

Si el soporte se los pide, adjúntelos a su mensaje.

## El registro detallado

Para un problema difícil, el soporte puede pedirle el registro detallado. Arranque Laser Studio Pro con la
variable de entorno `LASER_STUDIO_DEBUG=1`, por ejemplo desde un terminal en Linux:

```bash
LASER_STUDIO_DEBUG=1 laser-studio-pro
```

Los mensajes se muestran entonces también en el terminal, y un archivo `gravure_debug.log`, en la carpeta de
datos, guarda además cada línea enviada al grabador y cada una de sus respuestas. Este archivo se reescribe
en cada arranque. La línea «Options» del registro de diagnóstico indica `LASER_STUDIO_DEBUG` cuando este
modo está activo.

Este archivo puede ser largo: envíelo como adjunto en lugar de pegarlo en el mensaje, y reléalo antes de
compartirlo.
