# Velocidad, potencia y pasadas

Tres ajustes deciden lo que el láser hace al material. Se ajustan para cada capa, en el paso
**Configurar**, y se recuerdan para cada material.

## La idea: una cantidad de energía

Lo que cuenta es **la energía que recibe cada milímetro** de material. Aumenta cuando:

- la **potencia** sube: el haz es más fuerte;
- la **velocidad** baja: el haz se queda más tiempo en el mismo sitio;
- el número de **pasadas** sube: el láser vuelve a pasar por el mismo sitio.

Duplicar la potencia o dividir la velocidad por dos da más o menos la misma energía. Pero no exactamente el
mismo resultado: una potencia alta y una velocidad rápida marcan de forma más nítida; una potencia baja y una
velocidad lenta calientan más en profundidad y doran más el entorno del trazo.

## Los tres ajustes

**Potencia (%)**: la fuerza del láser, en porcentaje de su potencia máxima. El 100 % corresponde al valor
`$30` de su grabador (a menudo 1000), indicado en **Archivo › Ajustes… › Configuración GRBL**, campo **Valor
S máximo ($30)**: compruebe que coincide con el de la máquina, si no los porcentajes son falsos. En el
G-Code, la potencia se escribe `S` (por ejemplo `S350` para el 35 % con `$30=1000`).

**Velocidad (mm/min)**: la velocidad del cabezal mientras graba o corta. En el G-Code se escribe `F`. Si
supera la velocidad máxima de la máquina (**Ajustes del grabador**), Laser Studio Pro le avisa antes del
envío.

**Pasadas**: el número de veces que el láser recorre la capa. Útil para cortar un material grueso: dos o
tres pasadas medias suelen ser mejores que una sola muy lenta, que quema los bordes y puede prender fuego.
Para el corte (y para los trazados de marcado o perforación), el ajuste **Rampa: potencia de la última
pasada (%)** permite una última pasada más suave.

## Valores orientativos

No hay un valor universal: dos grabadores con la misma potencia anunciada no graban igual, ni dos tablas de
la misma madera. Los **materiales incluidos** (contrachapado 3 mm, MDF 4 mm, acrílico 3 mm, pizarra, cuero
2 mm…) dan **puntos de partida**. Para encontrar los suyos:

1. elija el material más parecido en la lista **Material**;
2. grabe una **matriz de prueba** (**Herramientas › Matriz de prueba**) en un retal del mismo material: una
   cuadrícula de cuadrados, cada uno con una potencia y una velocidad distintas;
3. copie los valores del mejor cuadrado en la capa y guárdelos en su propio perfil de material (**Nuevo
   perfil...**).

El procedimiento completo está en [Encontrar los ajustes de un material](../guide/trouver-les-reglages.md).

## Ajustes según el tipo de trabajo

| Trabajo | Potencia | Velocidad | Pasadas | Qué buscar |
|---|---|---|---|---|
| **Grabado** (foto, superficie rellena) | baja a media | rápida | 1 | oscuro sin estar quemado, bordes nítidos |
| **Marcado** (trazo fino) | baja | media a rápida | 1 | línea visible sin profundizar |
| **Corte** | alta | lenta | 1 o varias | la pieza cae sola, bordes apenas quemados |

Al grabar, la **separación entre líneas** (panel derecho de la capa) cuenta tanto como la potencia: cuanto
más pequeña, más energía recibe la superficie. Puede seguir automáticamente el tamaño del punto del láser:
véase [Enfoque y tamaño del punto](focale.md).

## Si el resultado no es el esperado

- **Demasiado claro**: baje la velocidad o suba la potencia, poco a poco. Compruebe el enfoque.
- **Quemado, bordes borrosos**: suba la velocidad o baje la potencia. Compruebe el enfoque.
- **Esquinas más oscuras**: use el comando láser **M4 dinámico**, que baja la potencia cuando el cabezal
  frena (véase [Modos de grabado](../aide/modes-de-gravure.md)).
- **El corte no atraviesa**: añada una pasada, o baje la velocidad.
