# Laser Studio Pro

Laser Studio Pro es más que un programa de grabado: es un verdadero **estudio creativo**. Prepara sus
imágenes, dibuja o importa sus formas, crea objetos listos para cortar (cajas, puzzles, bolas de Navidad,
llaveros…) y después controla su grabador láser hasta la pieza terminada.

Desde la aplicación, esta ayuda se abre en su navegador con la tecla **F1** o desde el menú
**Ayuda › Documentación**.

En el primer arranque, la ventana **Primeros pasos** propone cuatro pasos: elegir su máquina en el
catálogo, conectar, hacer el homing y probar un encuadre. Cada paso recibe una marca cuando está hecho. La
ventana vuelve mientras «Mostrar al iniciar» siga marcado, y también se abre desde **Ayuda › Primeros
pasos…**.

Para hacer una pregunta, compartir sus grabados o apoyar el proyecto, **Ayuda › Acerca de y apoyo…** reúne
la dirección de correo del soporte, el código QR de la comunidad de WhatsApp (para escanear con su teléfono,
o su enlace para hacer clic desde el ordenador) y la página ko-fi.

## ⚠ Aviso de seguridad

> **Un grabador láser es una máquina peligrosa que nunca debe funcionar sin vigilancia.**
>
> - Quédese junto a la máquina durante todo el trabajo: una llama puede aparecer en pocos segundos. Tenga
>   un extintor a mano.
> - Lleve gafas de protección adaptadas a la longitud de onda de su láser, y haga que las personas de
>   alrededor también las lleven.
> - Ventile o extraiga los humos. No grabe nunca PVC ni vinilo: desprenden gases tóxicos y corrosivos.
> - Compruebe el recorrido en la pestaña *Grabar* antes de lanzar un trabajo.
>
> El usuario es el único responsable de los archivos enviados a su máquina.

## Contenido

**Para empezar bien**

- [Recorrido por la interfaz](../interface.md): lo que ve en la pantalla
- [Guía de inicio](../guide/index.md): seguridad, primer inicio, ajuste del grabador, primeros proyectos
  paso a paso
- [Glosario](../glossaire.md): las palabras del láser y del programa

**Preparar un trabajo**

- [Cómo grabar una imagen](graver-une-image.md): foto, dibujo
- [Cómo grabar o cortar con una imagen vectorial](graver-decouper-vectoriel.md): el editor vectorial y
  todos sus comandos
- [Imágenes vectoriales](images-vectorielles.md): ¿qué es un vector?
- [Las herramientas](outils.md): biblioteca, generadores, serie, anidado…

**Ajustar y grabar**

- [Comprender las capas y los materiales](calques-et-materiaux.md)
- [Comprender los distintos modos de grabado](modes-de-gravure.md): potencia fija o variable, sobrebarrido
- [La etapa Configurar](../reference/configurer.md), [La etapa Grabar](../reference/graver.md) y
  [Ajustes](../reference/parametres.md)
- [La cámara](camera.md), [Macros](macros.md) y [Grabadores en paralelo](graveuses-en-parallele.md)

**Si algo va mal**

- [Registro de diagnóstico](journal-de-diagnostic.md), [Errores y alarmas de GRBL](../materiel/erreurs-grbl.md)
  y [Preguntas frecuentes](../faq.md)

## Primeros pasos

1. **Conecte el grabador**: enchufe el cable USB, encienda el grabador y haga clic en **Conectar** en la
   etapa *Grabar*; después haga el **Origen** (el homing, la vuelta del cabezal a su punto de partida) si
   su máquina tiene finales de carrera.
2. **Ponga su trabajo en la mesa**, en la etapa *Preparar*: importe una foto, un dibujo SVG o DXF, parta
   de un modelo o dibuje directamente.
3. **Diga al láser qué hacer**: cada elemento está en una capa (grabado, marcado, corte), cuya velocidad y
   potencia ajusta la etapa *Configurar* según su material.
4. **Compruebe la vista previa** en la etapa *Grabar*: el G-code (las instrucciones enviadas al grabador)
   se calcula solo.
5. **Encuadre** (**F6**) para ver por dónde pasará el láser, luego **lance** el trabajo y quédese cerca.

Si se desenchufa el cable USB, la insignia pasa a «Grabadora desconectada»: vuelva a enchufarlo, reconecte
y vuelva a hacer el homing. Si el grabador se apaga con el cable enchufado, muestra «No responde» y los
comandos quedan en gris; todo vuelve en cuanto se enciende de nuevo el grabador, pero hay que repetir el
homing, porque la posición ya no es fiable.

Junto al puerto, elija la **velocidad** del enlace, en baudios: 115 200 sirve para la mayoría de los
grabadores, otros piden 250 000 o un valor más antiguo (9600 a 57 600). Elíjala en la lista o escriba otra;
se recuerda la última que funcionó.

Al conectar, el programa espera hasta 10 segundos a que el grabador responda, sin reiniciarlo. Si no
responde, compruebe el puerto, la velocidad y que ningún otro programa (LightBurn, LaserGRBL…) use ese
puerto.

Si algo va mal, **Ayuda › Registro de diagnóstico…** muestra su instalación, el arranque del programa y los
intentos de conexión al grabador: haga clic en **Copiar** y pegue el texto en su mensaje al soporte. No
contiene ni sus dibujos ni sus archivos.

Las secciones siguientes explican las ideas que usa la aplicación.

## Las tres maneras de trabajar con un láser

Todo trabajo láser se basa en tres operaciones.

**El grabado**: el láser barre una superficie, línea tras línea, y oscurece o hunde el material. Así se
reproduce una foto, un logotipo relleno o un texto relleno.

**El corte**: el láser sigue un contorno, despacio y con mucha potencia, en una o varias pasadas, hasta
atravesar el material. Es lo que separa la pieza de la plancha.

**El marcado**: el láser también sigue un contorno, pero con poca potencia. Deja un trazo fino en la
superficie, sin atravesar: contorno decorativo, marca de montaje, línea de plegado…

## Las capas

En Laser Studio Pro, estas tres operaciones las hacen las **capas**. Cada elemento de su trabajo está en
una capa, y es la capa la que dice al láser cómo tratarlo.

Siempre existen tres capas de base: **Grabado**, **Corte** y **Marcado**. No se pueden eliminar (se
desactivan si no sirven). Puede añadir otras, por ejemplo dos grabados, uno más oscuro que el otro.

Cada capa tiene sus ajustes, en la pestaña *Configurar*. La lista muestra lo esencial; el panel derecho
muestra los demás ajustes de la capa seleccionada, solo los que usa su modo (haga clic en una línea para
seleccionarla):

![La pestaña Configurar (interfaz en francés)](images/onglet-calques.jpg)

| Ajuste | Función |
|-------------------|------|
| Modo | *Grabado relleno*, *Corte* o *Marcado (contorno)* |
| Potencia (%) | Fuerza del láser. Cuanto más alta, más profunda la marca |
| Velocidad (mm/min) | Velocidad del cabezal. Cuanto más lenta, más calienta el láser el material |
| Pasadas | Número de veces que se repite el trabajo, útil para cortar un material grueso |
| Activo | Una capa desmarcada no se envía al grabador |
| Separación entre líneas | Panel, grabado relleno: distancia entre dos líneas de grabado (véase abajo) |
| Sobrebarrido | Panel, grabado relleno: el cabezal se pasa un poco del dibujo para grabar a velocidad constante |
| Comando láser | Panel: *M3 constante*, *M4 dinámico* o *Auto* (véase abajo) |

**El relleno.** En grabado relleno, la superficie se cubre de líneas paralelas. El *paso de relleno* es la
separación entre esas líneas: demasiado grande, se ven rayas; demasiado pequeño, se quema el material y el
trabajo tarda más. Puede vincularse al tamaño del punto del láser: entonces se actualiza solo al cambiar de
lente o de enfoque.

**Potencia constante o adaptada.** En modo *M3 constante*, el láser mantiene la misma potencia todo el
tiempo. En modo *M4 dinámico*, adapta su potencia a la velocidad real del cabezal: en las esquinas, donde
el cabezal frena, calienta menos, lo que evita los puntos quemados. *Auto* usa la elección hecha en
**Archivo › Ajustes › Configuración GRBL**.

**El orden de las capas** cuenta: se ejecutan de arriba abajo. Ponga el corte al final, para que la pieza
no se mueva durante el grabado.

Para ir más lejos: [Entender las capas y los materiales](calques-et-materiaux.md) y
[Entender los modos de grabado](modes-de-gravure.md).

## Las tres pestañas principales { #les-trois-onglets-principaux }

Las tres pestañas son botones del encabezado, arriba de la ventana. En la misma fila, a la derecha, una
pequeña barra de herramientas: **Abrir proyecto**, **Estimar el tiempo de grabado** y después **pantalla
completa** (F11). El G-Code se calcula solo al abrir **Grabar**; para lanzarlo a mano: menú *Trabajo* ›
*Generar el G-Code* (F5). El resto está en los menús (**Estimar** y la **cola de trabajos** también están
en el menú *Trabajo*) y en la búsqueda (F3). Clic derecho en la barra: **Personalizar la barra de
herramientas…** para poner en ella los iconos que elija. A partir de cinco, los siguientes pasan al menú
**…** al final de la barra. Una barra ya personalizada conserva sus iconos.

**Preparar**: el editor. Importe un archivo SVG o DXF o una imagen (foto, dibujo, logotipo), añada textos y
formas, colóquelo todo en la mesa y asigne cada elemento a una capa de grabado, de corte o de marcado.
Véase [Cómo grabar o cortar con una imagen vectorial](graver-decouper-vectoriel.md) y
[Cómo grabar una imagen](graver-une-image.md); para entender qué es un dibujo vectorial, lea la página
[Las imágenes vectoriales](images-vectorielles.md). Encima del dibujo, la barra de edición sigue al objeto
seleccionado; a la derecha, el zoom (**−** y **+**), el interruptor **Vista láser**, la lista **Material** y
el menú **Vista** (fondo de cámara, ajuste) siguen siempre visibles.

La lista **Material** de **Preparar** es la misma que la lista **Perfil de material** de **Configurar**:
elegir un material en un sitio lo elige también en el otro y aplica sus ajustes a las capas. El lienzo de
**Preparar** sigue neutro; la vista previa de **Grabar** muestra el grabado con los colores del material
(lo indica en su marco **Visualización**), y las imágenes que nunca ha tocado reciben el **preajuste de
imagen** que propone, igual que las importadas después. El material se guarda en el proyecto y se recupera
en el siguiente arranque.

**Configurar**: la gestión de las capas y de los **perfiles de material**. Un perfil de material (madera,
bambú, cuero, vidrio, pizarra…) agrupa los ajustes de todas las capas para ese material. Cree un perfil por
material, ajuste cada capa, y después basta con elegir el material para recuperar los ajustes correctos.
Los perfiles se exportan e importan para compartirlos. Véase
[Entender las capas y los materiales](calques-et-materiaux.md).

**Grabar**: la vista previa del G-Code generado, la posición del trabajo en la mesa y la duración estimada,
antes de lanzar el grabado. La leyenda de la vista previa (desplazamientos, líneas grabadas, segmentos de
cada capa) está en el marco **Visualización** de la columna derecha.

Arriba de su columna derecha, el bloque **Lanzamiento** tiene un solo botón cuyo texto le dice lo que queda
por hacer: **Conectar**, **Origen** (solo si la máquina admite el homing y no se ha hecho), **Calcular el
G-code**, **Encuadrar** y después **Iniciar**; durante un grabado, **Pausa** o **Reanudar**, y
**Desbloquear** en caso de alarma. Hace exactamente lo mismo que los botones del panel inferior, con la
misma confirmación de seguridad antes de lanzar. En el paso **Encuadrar**, el pequeño botón **Iniciar sin
encuadrar** sirve para volver a grabar una pieza ya colocada. En el paso **Origen**, el pequeño botón
**Omitir el origen** no envía nada al grabador y pasa al paso siguiente: sin homing, el cero del trabajo es
la posición del cabezal al encender el grabador, o la fijada con **Fijar el origen aquí** (marco
*Trabajos*). Esta elección dura hasta la desconexión, una alarma o una pérdida de posición; después se
vuelve a pedir el homing. El encuadre se vuelve a pedir en cuanto cambian la posición del trabajo o el
G-Code. Cuando cambia de función (salvo para **Pausa**), el botón queda inactivo un breve momento, para que
un doble clic no haga nada más; y un clic solo hace lo que el botón decía en el momento del clic.

El G-Code se calcula solo cuando se muestra la página **Grabar** y falta o ya no corresponde al dibujo, y
después un momento tras cada cambio (dibujo, capas, ajustes, posición). Este cálculo solo llena la vista
previa: nunca encuadra, envía ni mueve nada. Volver a **Grabar** sin haber cambiado nada no recalcula nada,
y un G-Code importado o editado a mano nunca se sustituye. Durante el cálculo, **Cancelar** lo detiene de
inmediato y conserva el G-Code anterior; solo vuelve a arrancar con el siguiente cambio. El cálculo arranca
sea cual sea su duración, incluso para una foto grande: la barra de progreso lo sigue. Durante un grabado no
se calcula nada solo. Un trabajo interrumpido pendiente de reanudar no impide el cálculo: la reanudación
conserva el G-Code tal como se envió. Una pregunta del cálculo (velocidad por encima del límite, trazados
duplicados) aparece en el bloque en lugar de abrir una ventana: el botón de cálculo la plantea; su
respuesta vale después para la misma situación hasta que cierre el programa. Un dibujo vacío muestra **Nada
que grabar**.

Un G-Code desactualizado (el dibujo o los ajustes han cambiado desde su cálculo), o en curso de cálculo,
nunca se envía al grabador, ni con el botón, ni con el menú, la cola de trabajos, **Repetir el último
trabajo** o el Compagnon. Solo la reanudación de un trabajo interrumpido (**F8**, **Reanudar el trabajo**)
vuelve a enviar el G-Code tal como se envió: un G-Code recalculado ya no tendría el punto de parada en la
misma línea.

Tras una alarma, una parada de emergencia o un corte de luz en pleno grabado, el bloque lleva a la
reanudación en el orden que exige la seguridad: **Desbloquear** si hay una alarma, **Origen** si la posición
se ha perdido (obligatorio aquí: sin él, el final del trabajo se grabaría desplazado; un homing omitido
antes del incidente se vuelve a pedir) y después **Reanudar el trabajo**, que hace exactamente lo mismo que
**F8** (reanudación en el punto de parada, con la confirmación y la cuenta atrás). Mientras la reanudación
no es posible, una nota recuerda que hay un trabajo esperando. El pequeño botón **Renunciar a reanudar**
devuelve el bloque a la secuencia normal sin enviar nada, con de nuevo **Omitir el origen**; la reanudación
sigue siendo posible con **F8** hasta el envío del siguiente trabajo.

Si cambia un ajuste tras la parada (brillo de una imagen, potencia de una capa, posición…), el G-Code se
recalcula como de costumbre y el botón grande vuelve a la secuencia normal (**Encuadrar**, **Iniciar**): un
nuevo grabado, desde el principio, con sus nuevos ajustes. **Reanudar el trabajo** sigue propuesto justo
debajo, con una frase que lo recuerda: reanuda en el punto de parada con los ajustes anteriores. Lanzar el
nuevo grabado renuncia a reanudar el antiguo.

Cuando no se puede enviar nada, el bloque dice por qué: grabador no conectado, en alarma u ocupado, o
G-Code que hay que **Recalcular** porque el dibujo o los ajustes han cambiado desde el cálculo. Si el cálculo
se detiene (nada que grabar, objetos en una capa desactivada, sobrebarrido que se saldría de la mesa), el
motivo aparece en rojo en el bloque (la página **Grabar** se abre si lanzó el cálculo desde otra página),
con un botón hacia la página donde corregirlo (*Preparar*, *Configurar* o *Configuración GRBL*); también
queda en la barra de estado y en el registro, y se borra en el siguiente cálculo o en cuanto cambian el
dibujo o los ajustes. Las preguntas de seguridad (velocidad por encima del límite de la máquina,
confirmación y cuenta atrás antes del envío) siguen siendo ventanas.

Otras pestañas se abren desde el menú *Herramientas* y se cierran con su cruz: *Vectorización de imagen*
(una imagen se convierte en dibujo vectorial), *Separación de color / vidrio* y *Grabado en relieve*. Véase también
[La vectorización de imagen](../reference/vectorisation.md),
[La separación de color / vidrio](../reference/separation-couleur-verre.md) y
[El grabado en relieve](../reference/gravure-en-relief.md).

**El panel inferior**, como el de VS Code, solo aparece en el paso **Grabar**: **Grabadora** (conexión,
movimientos del cabezal, lanzamiento y seguimiento del trabajo), **Consola / G-Code** y **Cola de
trabajos**. Plegado, solo muestra sus pestañas; un clic en una de ellas, **Ctrl+J**, o un clic en la
insignia del grabador, abajo a la derecha (su estado está escrito ahí: «Listo», «En marcha», «Alarma»…;
durante los grabados lanzados en su propia pestaña, «1 grabado en curso» o «N grabados en curso», que se
añade al estado del grabador del panel si este tiene otro), lo despliega, pasando al paso **Grabar** si
hace falta. Está desplegado la primera vez que va a **Grabar**, y se despliega solo cuando arranca un
grabado y en caso de alarma.

## El G-code

Una vez todo ajustado, solo queda **generar el G-code**: Laser Studio Pro convierte la imagen y los
elementos vectoriales en órdenes GRBL, el lenguaje que entiende su grabador láser (desplazamientos,
velocidad, potencia). Antes de lanzar el trabajo, compruebe el recorrido en la pestaña *Grabar*: ahí ve el
trayecto del láser y la duración estimada.

El botón **Simular** (▶, a la derecha de la vista previa) reproduce el recorrido del láser en unos quince
segundos, en el orden en que se grabará.

**Encuadrar** hace que el cabezal recorra el contorno del trabajo, con el láser encendido al 0,5 % para ver
el trayecto sin marcar el material: el rectángulo que contiene todo el trabajo (**F6**), o el contorno más
ajustado alrededor de lo que se va a grabar o cortar, agujeros incluidos (**Mayús+F6**, después de generar
el G-code). Si el punto no se enciende, suba la **Potencia del encuadre** en *Configuración GRBL* (1 o 2 %).

**Centro del trabajo** (el punto blanco en un círculo) enciende el láser a la misma potencia, inmóvil, en el
centro de lo que se va a grabar o cortar, en X y en Y: práctico para encontrar el centro de una medalla
redonda y colocar ahí la pieza. El láser se apaga solo al cabo de 30 segundos, o con un segundo clic en el
botón.

Pase el ratón por encima de un botón: su información emergente también da su atajo de teclado.

¿No encuentra una acción? Pulse **F3** o **Ctrl+Mayús+P** (o *Ayuda › Buscar una acción…*) y escriba
algunas letras de su nombre, sin preocuparse por los acentos. La lista indica dónde está cada acción y da
su atajo; elija con las flechas, **Intro** la ejecuta, **Esc** cierra. Una acción en gris no es posible en
ese momento: el motivo está escrito al lado. Nada que mueva el grabador o encienda el láser se lanza desde
aquí: Intro le muestra el botón, y usted hace clic en él.

El menú **Trabajo** reúne los atajos: **F5** generar, **F6** y **Mayús+F6** encuadrar, **Ctrl+Intro**
enviar al láser, **F7** pausa, **F8** reanudar (tras una pausa o una parada), **F9** parada de emergencia.

En cuanto hay un grabador conectado (USB o Compagnon), el botón rojo **Parada de emergencia** aparece arriba
a la derecha de la ventana, en las tres páginas. Un clic hace exactamente lo mismo que **F9**: el grabador
se detiene de inmediato, y también los grabados de las pestañas de seguimiento. Siempre conserva su tamaño,
sea cual sea el ancho de la ventana.

Cada grabado lanzado tiene su pestaña, arriba junto a los pasos. En cuanto hay más de uno, se agrupan
detrás de un solo botón **Grabados (N) ▾**: su menú enumera cada grabado con su avance, y un clic abre su
pestaña; la cruz junto al botón cierra el grabado mostrado.

Durante un grabado, aparece un botón **Pausa** justo a la izquierda, también en todas las páginas. Como la
parada de emergencia, se aplica a TODOS los grabados en curso, incluidos los de las pestañas de
seguimiento: un clic los pone todos en pausa, y el botón se convierte en **Reanudar**; un segundo clic los
reanuda todos. Si unos siguen en marcha y otros ya están en pausa, muestra **Pausa**: la pausa tiene
prioridad. No hace nada más (ni encuadre, ni lanzamiento, ni reanudación de un trabajo interrumpido: eso
sigue en el bloque *Lanzamiento* y en **F8**). Un grabado que todavía no ha arrancado en un Compagnon aún no
se puede poner en pausa.

A su izquierda, una insignia da el estado del grabador en una palabra: **Conectado**, **Grabando** (con el
porcentaje), **En pausa**, **Alarma**, **No responde**, **Reconectando…**, **Buscando el origen** u
**Ocupado**. También muestra un grabado lanzado en una pestaña de seguimiento (USB o Compagnon); si hay
varios, el primero, y su información emergente cuenta los demás. La información emergente da la máquina y
el puerto; un clic abre **Grabar**, o la pestaña del grabado seguido. Desaparece cuando no hay ningún
grabador conectado.

Tras la confirmación, una **cuenta atrás** de 5 segundos le da tiempo de ponerse las gafas de protección,
con un pitido suave cada segundo: **Cancelar** (o Esc) lo detiene todo. Su duración se ajusta en
*Configuración GRBL* (0 para desactivarla, en una máquina cerrada por ejemplo).

Durante un grabado, un homing o un encuadre, un botón rojo **Parada de emergencia** sigue en la barra de
herramientas, incluso con el panel del grabador plegado.

Si cambia un ajuste después de generar el G-code, la barra de estado muestra **⚠ G-Code desactualizado**
(haga clic para regenerarlo), y el antiguo G-code ya no se envía hasta que se recalcule.

En los paneles de ajustes, la rueda del ratón desplaza el panel: solo cambia un campo después de hacer clic
en él.

Con el teclado, **Tab** pasa de un campo o un botón al siguiente: el que tiene el foco queda rodeado (o
subrayado para una pestaña), y **Espacio** lo activa.

Si un trabajo se detiene antes del final (alarma, parada, corte de luz), el botón verde de reanudación
(**F8**) o **Reanudar el trabajo** (marco Trabajos del panel del grabador) lo vuelve a lanzar donde se
detuvo, en una nueva pestaña de grabado: el cabezal vuelve, con el láser apagado, al punto de parada exacto
y continúa. Tras un corte de luz, ese punto no se ha podido volver a leer: las últimas líneas antes de la
parada se graban entonces de nuevo. Tras una alarma (parada de emergencia incluida), haga primero el homing
o desbloquee el grabador (`$X`): la reanudación se lo recuerda mientras no esté hecho.

Antes del envío, una única ventana reúne el aviso de seguridad, los puntos que comprobar (líneas de riesgo,
grabador sin homing, salida de la mesa) y la pregunta. Los éxitos (proyecto guardado, G-code exportado,
archivo importado…) simplemente aparecen en la barra de estado.

Los proyectos se guardan con la extensión **.lsp** (Archivo › Guardar proyecto). **Ctrl + S** (o el botón
Guardar) guarda sin preguntar, sobre el archivo del proyecto; el cuadro de guardado solo se abre para un
proyecto que nunca se ha guardado. Para **cambiar el nombre** de un proyecto, modifique su nombre arriba de
la ventana: Ctrl + S lo guarda con ese nuevo nombre, en la misma carpeta (el archivo antiguo se queda), e
**Intro** en el nombre abre el cuadro de guardado, con ese nombre propuesto, para elegir otra carpeta. Los
antiguos proyectos .json siguen abriéndose; su siguiente guardado escribe un .lsp con el mismo nombre, al
lado, sin tocar el archivo antiguo. Un proyecto .lsp soltado en la ventana se abre directamente, y un doble
clic en un .lsp en el gestor de archivos abre Laser Studio Pro con ese proyecto.

**Ctrl + Mayús + S** (Archivo › Guardar proyecto como…) elige otro nombre u otra carpeta; cancelar no cambia
nada en el proyecto. **Ctrl + N** (Archivo › Nuevo proyecto) vuelve a empezar desde una mesa vacía: se
borran el dibujo, las guías, los parámetros de croquis, el nombre del proyecto, los pasos de deshacer y el
G-code generado, los desplazamientos del trabajo vuelven a cero y el punto de anclaje vuelve al del perfil
de máquina; la máquina, las capas, los materiales y los ajustes de relieve se mantienen. Un grabado en curso
continúa.

Si el proyecto ha cambiado desde el último guardado, Laser Studio Pro propone guardarlo antes de un nuevo
proyecto, de abrir otro o de cerrar: **Sí** lo guarda, **No** abandona los cambios, **Cancelar** no toca
nada. Un proyecto sin cambios, o vacío y nunca guardado, no hace ninguna pregunta. Abrir un proyecto borra
los pasos de deshacer y el G-code del anterior; un proyecto ilegible deja el suyo como estaba.

Un G-code de otro programa que cambiaría la configuración del grabador (`$130=…`, `$RST=*`) o superaría la
potencia máxima solo se envía tras su confirmación, mostrando las líneas en cuestión.

Tras algunos grabados en la misma máquina, la duración estimada se ajusta a las duraciones reales
(«ajustado con N grabados»).

En el G-code, la potencia y la velocidad de una capa se escriben por ejemplo `S1000 F3000`: `S` es la
potencia del láser, `F` la velocidad de desplazamiento en mm/min.

> ⚠ **Antes de cada lanzamiento**: la máquina está vigilada, las gafas puestas, la extracción en marcha.
