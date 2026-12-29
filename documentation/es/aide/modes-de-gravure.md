# Entender los modos de grabado

Dos ajustes influyen mucho en la calidad de un grabado: la manera en que el láser **dosifica su potencia**
(constante o variable) y el **sobrebarrido**.

## Potencia constante o variable

### El problema

El cabezal del láser no siempre se mueve a la misma velocidad: **frena** para arrancar, para detenerse y
para girar en las esquinas. Ahora bien, cuanto más lento va el cabezal, más tiempo se queda el láser en el
mismo sitio, y más calienta el material.

### M3: potencia constante

En modo **M3**, el láser mantiene **exactamente la misma potencia**, sea cual sea la velocidad. Donde el
cabezal frena (esquinas, principios y finales de línea), el grabado es más oscuro, y a veces quemado.

Este modo sigue siendo útil para el **corte**: una potencia constante ayuda a atravesar el material de forma
regular, esquinas incluidas.

### M4: potencia variable (dinámica)

En modo **M4**, el grabador **adapta la potencia a la velocidad real**: si el cabezal frena a la mitad, la
potencia baja a la mitad. La cantidad de energía que recibe el material sigue siendo la misma en todas
partes.

Es el modo recomendado para el **grabado** y el **marcado**: esquinas nítidas, sin puntos quemados, un tono
uniforme.

### Dónde ajustarlo

- Para toda la máquina: **Archivo › Ajustes › Configuración GRBL**, ajuste *Comando láser*.
- Para una capa: el ajuste **Comando láser** del panel derecho, en la pestaña *Configurar*:
  - **Auto (global)** usa la elección de la Configuración GRBL;
  - **M4 dinámico** o **M3 constante** lo impone solo para esta capa.

Puede, por ejemplo, grabar en M4 y cortar en M3 en el mismo trabajo.

> ⚠ **El modo láser de GRBL ($32) debe estar activado.** Sin él, en M4, el láser puede quedarse encendido
> durante los desplazamientos rápidos y dejar marcas de quemado. Laser Studio Pro comprueba este ajuste al
> conectar y le avisa si está desactivado. Para activarlo, envíe `$32=1` en la consola y después `$$` para
> comprobarlo.

### Escala de grises

El tramado imita los matices con puntos de todo o nada. El algoritmo **Escala de grises** (en los ajustes
de una imagen del lienzo) funciona de otra manera:
cada punto se graba con una **potencia proporcional a su gris**. El resultado es más suave, pero depende
mucho del material: haga una prueba. Se recomienda el modo M4.

## El sobrebarrido

### El problema

En el grabado relleno, el cabezal va y viene. En cada extremo de línea, tiene que **frenar, detenerse y
volver a arrancar**. Mientras tanto, su velocidad no es la pedida: los bordes izquierdo y derecho del grabado
salen más oscuros, o forman bandas.

### La solución

Con el **sobrebarrido**, el cabezal **se pasa un poco del dibujo** por cada lado, con el láser apagado. Así
tiene sitio para acelerar antes de entrar en el dibujo y para frenar después de salir: toda la superficie
grabada se graba a velocidad constante.

```
  láser apagado  láser encendido  láser apagado
  |<---------->|=================|<---------->|
     acelera     velocidad estable    frena
```

### Dónde ajustarlo

- **Archivo › Ajustes › Configuración GRBL**: *Activar sobrebarrido*, después el modo (**Distancia fija
  (mm)**, o **Porcentaje de la velocidad (%)**) y el valor.
- Pestaña *Configurar*: la casilla **Sobrebarrido** del panel derecho, para cada capa de grabado relleno.
  Solo se aplica si el sobrebarrido está activado en la Configuración GRBL.

En porcentaje, la distancia sigue la velocidad de cada capa: **distancia en mm = velocidad en
mm/min ÷ 60 × porcentaje**. Con un 2,5 %, el valor por defecto, 3000 mm/min dan 1,25 mm a cada lado y 6000 mm/min
dan 2,5 mm. Cambiar la velocidad de una capa cambia, pues, también el espacio ocupado alrededor del dibujo. Si los
bordes siguen oscuros, aumente el porcentaje.

El sobrebarrido no tiene efecto en el corte ni en el marcado, que siguen contornos.

Cuando está activado, la imagen que se graba se desplaza hacia la derecha la distancia de sobrebarrido (se
suma al desplazamiento del trabajo), y los dibujos importados en el editor vectorial llegan con el mismo
margen a la izquierda: con un desplazamiento de 0, el cabezal sale del borde de la mesa. Sin sobrebarrido,
no se añade ningún margen.

> **Atención**: el cabezal sale del dibujo. Si el grabado empieza demasiado cerca del borde izquierdo de la
> mesa, el inicio caería fuera de la máquina: Laser Studio Pro se niega entonces a generar el G-code. Mueva
> el dibujo o reduzca el sobrebarrido.

## Desplazamiento de líneas de retorno

Cuando el cabezal graba en los dos sentidos, la holgura mecánica y el retardo de encendido del láser pueden
desplazar las líneas de retorno: los bordes verticales parecen dientes de sierra. El ajuste
**Desplazamiento de líneas de retorno** (Configuración GRBL) lo corrige. El botón **Generar prueba de ida y
vuelta** graba un patrón de columnas: elija la columna con el borde más recto e introduzca el valor
correspondiente.
