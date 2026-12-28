# Ajustes

**Archivo › Ajustes…** abre una ventana que reúne los ajustes del programa: la lista de categorías a la
izquierda, la página elegida a la derecha. La ventana no le impide trabajar: puede dejarla abierta al lado.
También se abre con **F3**: escriba el nombre de una página («macros», «cámara»…).

## Ajustes del grabador

![La página Ajustes del grabador: perfiles de máquina, dimensiones, láser, límites (interfaz en francés)](../images/screenshots/10-page-parametres-du-graveur.png)

- **Perfiles de máquina**: un perfil por grabador, con **+ Nueva máquina**, **Desde el catálogo…** (los
  [grabadores conocidos](../materiel/graveurs-compatibles.md)), **Actualizar** y **Eliminar**. Elegir un
  perfil carga sus dimensiones.
- **Dimensiones del grabador**: **Ancho de la mesa (X)** y **Profundidad de la mesa (Y)**, el área de
  trabajo real. Dibujan la mesa en **Preparar** y **Grabar**.
- **Características del láser**: **Tamaño del punto (focal)**, que sirve para proponer la separación entre
  líneas (véase [Enfoque y tamaño del punto](../comprendre/focale.md)).
- **Límites de la máquina (a título informativo)**: **Velocidad máxima** y **Aceleración**. Sirven para
  avisarle si una capa va demasiado rápido y para estimar la duración; no cambian los ajustes de GRBL.

## Configuración GRBL

![La página Configuración GRBL (interfaz en francés)](../images/screenshots/11-page-configuration-grbl.png)

- **Comando láser**: **M4 dinámico** (recomendado para un diodo) o **M3 constante**, el valor por defecto de
  las capas en **Auto** (véase [Modos de grabado](../aide/modes-de-gravure.md)).
- **Valor S máximo ($30)**: debe ser igual al ajuste `$30` del grabador (a menudo 1000), si no los
  porcentajes de potencia son falsos.
- **Potencia del enfoque** (3 % por defecto, 5 % como máximo): el láser inmóvil de **Herramientas › Encender el
  láser para enfocar** (véase [Herramientas](../aide/outils.md)).
- **Potencia del encuadre** (0,5 % por defecto) y **Cuenta atrás antes del grabado** (5 s; 0 la desactiva).
- Los interruptores: **Incluir $H (homing automático al inicio)**, **Activar sobrebarrido**, **Orden de
  corte seguro** (grabar antes de cortar, el interior antes que el exterior), **Grabar y cortar pieza por
  pieza**, **Cortar una sola vez las aristas comunes**.
- **Sobrebarrido** (modo, valor) y **Desplazamiento de líneas de retorno**, con **Generar prueba de ida y
  vuelta** para ajustarlo si las líneas grabadas en un sentido y en el otro no coinciden exactamente.
- **Eje rotativo (objeto cilíndrico)**: para grabar un vaso o una botella, con el eje al que sustituye, el
  arrastre (mandril o rodillos), los diámetros y el recorrido por vuelta.
- **G-Code de inicio** y **G-Code final**: se añaden al principio y al final de cada trabajo.
- **Ajustes completos de GRBL ($$)**: **Leer desde la máquina** recupera todos los ajustes `$0` a `$132`
  del grabador; **Enviar a la máquina** los escribe (con prudencia); **Exportar…** e **Importar…** los
  guardan; **Vincular al perfil de máquina activo** los asocia al perfil elegido.

## Macros

![La página Macros (interfaz en francés)](../images/screenshots/12-page-macros.png)

Una **macro** envía algunas líneas de G-Code con un clic, desde el marco **Trabajos** del panel del grabador
(grabador conectado, nunca durante un grabado). Para cada una: un **Nombre**, una **Información** (texto
emergente), **Pedir confirmación antes de enviar**, los **Perfiles de máquina** donde aparece (ninguna
casilla marcada: todas las máquinas) y el **G-code**. **Guardar** confirma la lista; **Importar…** y
**Exportar…** la comparten (archivo `macros.yaml`).

## Cámara

Para una webcam colocada sobre la mesa: elección del **Dispositivo**, **Calibrar objetivo…** y **Alinear al
área de trabajo…** (dos asistentes, con hojas para imprimir), y después **Mostrar la cámara en el editor**,
que coloca la imagen de la mesa bajo el dibujo de **Preparar** para situar el trabajo sobre la pieza.

## Laser Studio Compagnon

Los [Compagnon](../compagnon.md) emparejados (**Olvidar**, **Reiniciar…**, **Apagar…**) y el emparejamiento
de un nuevo Compagnon: elíjalo en la lista encontrada en la red o introduzca su dirección, compruebe la
huella de su certificado y después introduzca el código de 6 cifras que muestra.

## Idioma y tema

![La página Idioma y tema (interfaz en francés)](../images/screenshots/13-page-langue-et-theme.png)

- **Idioma**: francés, inglés, alemán o español, aplicado en el siguiente arranque.
- **Tema de la interfaz**: **Oscuro**, **Oscuro azul petróleo** o **Claro**.

## Energía

**Impedir la suspensión** del ordenador, para no cortar el enlace USB durante un grabado largo: **Durante un
grabado** (por defecto, cola de trabajos incluida), **Mientras el grabador esté conectado** o **Nunca**.
**Mantener también la pantalla encendida** impide además que la pantalla se apague.

## Barra de herramientas

Los botones de la pequeña barra del encabezado, arriba de la ventana: a la izquierda todos los comandos,
agrupados por menú, con una búsqueda; a la derecha los botones de la barra, en orden. **Añadir →**,
**← Quitar**, **Subir**, **Bajar**, **Añadir separador**, o **Restablecer predeterminado**. Un clic derecho
en la barra, **Personalizar la barra de herramientas…**, abre también esta página.

## La matriz de prueba

**Herramientas › Matriz de prueba** tiene su propia ventana: graba una cuadrícula de cuadrados, cada uno con
una potencia y una velocidad distintas (o un número de pasadas), para encontrar los ajustes de un material.
El método paso a paso está en [Encontrar los ajustes de un material](../guide/trouver-les-reglages.md);
estos son los ajustes en detalle.

![La ventana Matriz de prueba (interfaz en francés)](../images/screenshots/14-page-matrice-de-test.png)

- **Modo de prueba**: **Grabado** (los cuadrados se rellenan línea a línea), **Corte** (un contorno por
  cuadrado) o **Relieve** (cada cuadrado es una escalera de profundidades, para el
  [grabado en relieve](gravure-en-relief.md#encontrar-la-velocidad-la-potencia-y-la-profundidad-por-pasada)).
- **Desplazamiento X de la matriz** y **Desplazamiento Y de la matriz**: dónde empieza la cuadrícula en la
  mesa.
- **Potencia mínima**, **Potencia máxima** y **Paso de potencia**: las potencias probadas, una por columna
  (grabado y relieve). En corte, una **Potencia única** para todos los cuadrados, y lo que varía son las
  pasadas: **Pasadas mínimas**, **Pasadas máximas** y **Paso de pasadas**.
- **Velocidad mínima**, **Velocidad máxima** y **Paso de velocidad**: las velocidades probadas, una por
  fila.
- **Tamaño del cuadrado** y **Espaciado** entre los cuadrados.
- **Líneas por mm (grabado)**: la separación de las líneas de relleno, tomada del enfoque del láser (con
  su equivalente en DPI).
- **Comando láser** (**M4 dinámico** o **M3 constante**) e **Incluir $H (homing automático al inicio)**.
- En **Relieve**: **Escalones de la escalera** (el número de escalones de cada cuadrado); **Relieve
  afinado (alrededor de un ajuste)** sustituye los rangos por un ajuste de partida (**Velocidad de
  partida**, **Potencia de partida**), márgenes por encima y por debajo (**Margen de velocidad**,
  **Margen de potencia**) y el **Ancho de una banda**.
- **Prueba a partir de una imagen** (solo grabado): cada cuadrado graba un trozo de su imagen, con sus
  ajustes, en lugar de un relleno liso. **Elegir una imagen…** o **Imagen cargada** (la imagen
  seleccionada en el lienzo, o la única del lienzo), **Ancho real de la imagen**, **Negativo (invertir
  colores)**, y la zona grabada (**Zona: ancho**, **Zona: alto**, a colocar en la vista previa): el tamaño
  de los cuadrados pasa a ser el de esa zona.

**GENERAR MATRIZ DE PRUEBA** calcula la cuadrícula, etiquetada con sus valores, y abre la etapa
**Grabar**.
