# Entender las capas y los materiales

En Laser Studio Pro, dos ideas trabajan juntas:

- las **capas** dicen **qué hacer**: grabar, cortar o marcar;
- los **materiales** dicen **con qué fuerza**: el mismo corte no necesita la misma potencia en un
  contrachapado de 3 mm que en cuero.

Ambos se ajustan en la pestaña **Configurar**.

## Las capas

Una capa agrupa los elementos que se tratan de la misma manera. Tres capas de base están siempre ahí:
**Grabado**, **Corte** y **Marcado**. No se pueden eliminar; desmarque *Activo* si una de ellas no sirve.

Puede añadir sus propias capas con **+ Capa**, por ejemplo:

- un «Grabado ligero» para los sombreados, junto al grabado normal;
- un «Corte interior» que se hace antes del contorno;
- un «Marcado fino» para las líneas de plegado.

Los botones **Subir** y **Bajar**, justo a la derecha de la lista, cambian el orden de las capas: se
ejecutan de arriba abajo.

La lista de capas muestra lo esencial: color, nombre, modo, potencia, velocidad, pasadas y *Activo*. Haga
clic en una línea (pasar el ratón por encima no la selecciona): el panel derecho muestra los demás ajustes
de esa capa, solo los que usa su modo. Por ejemplo, los puentes de sujeción y la compensación del kerf solo
aparecen para un corte, la separación entre líneas solo para un grabado relleno. Cambiar el modo cambia los
ajustes mostrados; no se pierde ningún ajuste.

El ajuste **Asistencia de aire** del panel enciende el soplado de aire (air assist, orden M8) durante la
capa y lo apaga (M9) después: útil para el corte, para tener menos llamas y un corte más limpio.

Una capa tiene dos tipos de ajustes:

- **iguales para todos los materiales**: nombre, color, modo (grabado relleno, corte, marcado),
  sobrebarrido, comando láser (M3 / M4), asistencia de aire, activo;
- **propios de cada material**: potencia, velocidad, número de pasadas, paso de relleno.

## Los materiales

Un **perfil de material** guarda, para cada capa, su **potencia**, su **velocidad**, su **número de
pasadas** y su **paso de relleno**.

**Cada capa existe en cada material, con ajustes que pueden ser distintos.** La capa *Corte* es la misma en
todas partes, pero puede estar al 95 % y 2 pasadas para el contrachapado, y al 70 % y 1 pasada para el
cuero.

Cuando cambia de material en la lista **Perfil de material** (o en la lista **Material** de *Preparar*, que
es la misma), todas las capas toman los ajustes de ese material. El dibujo no cambia: el mismo archivo se
puede cortar en madera o en acrílico solo cambiando de material.

Para empezar se suministran algunos perfiles: *Personalizado* (el perfil por defecto), *Contrachapado 3mm*,
*MDF 4mm*, *Acrílico 3mm*, *Pizarra / Azulejo* y *Cuero 2mm*. Son puntos de partida: cada láser es distinto,
compruébelos con una matriz de prueba.

El material elegido se guarda en el proyecto: al volver a abrir el proyecto, recupera su material. También
da sus colores a la vista previa de *Grabar*, y propone un **preajuste de imagen** (fondo, negativo, tonos,
tramado) para las imágenes que nunca ha tocado.

> ⚠ Los valores suministrados no sustituyen a una prueba. Demasiada potencia puede prender fuego al
> material: vigile siempre la máquina.

## Crear un material

1. Elija el material más parecido al suyo.
2. Haga clic en **Nuevo perfil...**, dele un nombre («Bambú 4mm», «Cuero curtido vegetal»…) y elija sus
   dos colores para la vista previa de *Grabar*: el **Color del material** (el fondo) y el **Color del
   grabado** (en lo que se convierte el material quemado). Parte de los ajustes actuales.
3. Ajuste la potencia, la velocidad, las pasadas y el paso de cada capa.

Los cambios se guardan **automáticamente** en el material elegido: no hace falta un botón «Guardar».

**Eliminar perfil** quita el material elegido (salvo *Personalizado*, el perfil por defecto).

## Cambiar los colores de un material

**Colores…**, junto a la lista de perfiles, cambia los dos colores de la vista previa de *Grabar* para el
material elegido, incluido uno suministrado (por ejemplo un acrílico de otro tono que el negro): el **Color
del material** y el **Color del grabado**. La vista previa sigue enseguida, y los colores viajan con el
perfil cuando lo exporta.

**Restablecer** devuelve los colores de origen: los del material suministrado, o el fondo claro para un
material que usted ha creado.

Los colores solo cambian la vista previa: ni el G-Code ni el preajuste de imagen propuesto por un material
suministrado. Si elige un material oscuro que el láser aclara, compruebe que la imagen tiene el negativo
activado (**Invertir colores (negativo)**, o un preajuste de imagen con fondo negro): si no, la vista previa
muestra con razón un grabado en negativo.

## Compartir sus materiales

**Exportar perfiles (.json)...** guarda todos sus materiales en un archivo, para conservarlo como copia de
seguridad o compartirlo con otros usuarios. **Importar perfiles (.json)...** los añade; un material con el
mismo nombre se actualiza.

Los materiales pertenecen a cada **perfil de máquina** (menú *Archivo › Ajustes › Ajustes del grabador*):
dos grabadores de potencia distinta conservan cada uno sus propios ajustes.

Para crear el perfil de un grabador del mercado (Elegoo Phecda, Ortur Laser Master 3, Sculpfun, Creality
Falcon, Longer Ray5, xTool D1 Pro…), haga clic en **Desde el catálogo…**: elija la marca y el modelo, y
después **Crear el perfil**. Se copian el área de trabajo, el tamaño del punto y la velocidad máxima
publicados por el fabricante, con enlaces a sus documentos. La aceleración no se publica: una vez conectado,
**Leer desde la máquina** (*Archivo › Ajustes › Configuración GRBL*) lee los ajustes reales de la máquina,
que usa la duración estimada del grabado. El catálogo no envía nada al grabador.

## Encontrar los ajustes adecuados

**Herramientas › Matriz de prueba** graba una cuadrícula de cuadrados, cada uno con una potencia y una
velocidad distintas. Grábela en un retal de su material, encuentre el mejor cuadrado y copie sus valores en
la capa correspondiente.

Para el corte: busque la velocidad más rápida que atraviese limpiamente el material, en una pasada o más.
Para el marcado: la potencia más baja que deje una línea bien visible.

Véase también [Entender los modos de grabado](modes-de-gravure.md).
