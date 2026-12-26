# El paso Configurar

**Configurar** dice al láser **qué hacer** con cada elemento (las capas) y **con qué fuerza** (el material).
Se llega aquí después de preparar el dibujo, antes de grabar.

![El paso Configurar: la lista de capas a la izquierda, los ajustes de la capa elegida a la derecha (interfaz en francés)](../images/screenshots/05-onglet-configurer.png)

## Arriba: el material

- **Perfil de material**: el material que graba (contrachapado 3 mm, MDF 4 mm, acrílico 3 mm, pizarra /
  azulejo, cuero 2 mm…, o sus propios perfiles). Es la misma elección que la lista **Material** de
  **Preparar**: cambiar una cambia la otra. Elegir un material aplica su potencia, velocidad, pasadas y
  separación entre líneas a todas las capas a la vez; el dibujo no cambia.
- **Colores…**: el color del material y el del grabado, para que la vista previa de **Grabar** se parezca al
  resultado.
- Los iconos de la derecha: **Nuevo perfil...**, **Eliminar perfil**, **Exportar perfiles (.json)...** e
  **Importar perfiles (.json)...**, para guardar o compartir sus ajustes.

Sus ajustes se guardan automáticamente en el perfil elegido, máquina por máquina.

## A la izquierda: la lista de capas

Una línea por capa, ejecutadas **de arriba abajo**:

| Columna | Función |
|---|---|
| **Color** | el color de los elementos de esta capa en el lienzo |
| **Nombre** | «Grabado», «Corte», «Marcado», o el nombre que usted le dé |
| **Modo** | **Grabado relleno** (barrido línea a línea), **Corte**, **Marcado (contorno)** o **Perforación** (trazos y huecos, para doblar o arrancar) |
| **Potencia (%)**, **Velocidad (mm/min)**, **Pasadas** | la fuerza del láser, véase [Velocidad, potencia y pasadas](../comprendre/vitesse-puissance-passes.md) |
| **Activo** | una capa desactivada no se envía al grabador |

Los botones a la derecha de la lista añaden una capa, eliminan la elegida (las tres capas de base no se
pueden eliminar, se desactivan) y la suben o bajan. Ponga el corte al final: la pieza no debe moverse
durante el grabado.

## A la derecha: los ajustes de la capa elegida

Haga clic en una línea: el panel derecho muestra los demás ajustes de esa capa, **solo los que usa su
modo**. Cambiar el modo no hace perder ningún ajuste.

- Grabado relleno: **Separación entre líneas (mm)**, **Sentido de las líneas**, **Sobrebarrido**, **Grabar
  objeto por objeto**;
- Corte: **Puentes de sujeción**, **Compensar el kerf (mm)**, **Arco de entrada y salida** (véase
  [El kerf](../comprendre/kerf.md));
- Perforación: **Longitud de un trazo (mm)** y **Longitud de un hueco (mm)**;
- Corte, marcado y perforación: **Rampa: potencia de la última pasada (%)**;
- para todas: **Comando láser** (**Auto (global)**, **M4 dinámico** o **M3 constante**, véase
  [Modos de grabado](../aide/modes-de-gravure.md)) y **Asistencia de aire**, que enciende el soplado de aire
  durante la capa.

## Para ir más lejos

- [Entender las capas y los materiales](../aide/calques-et-materiaux.md): el detalle de cada ajuste y lo que
  pertenece a cada material.
- [Encontrar los ajustes de un material](../guide/trouver-les-reglages.md): la matriz de prueba.
