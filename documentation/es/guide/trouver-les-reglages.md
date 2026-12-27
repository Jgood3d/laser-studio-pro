# 5. Cómo encontrar los ajustes adecuados para un material

**Ejemplo: quiere grabar tablillas de abedul y no sabe qué potencia elegir.**

El método seguro es la **matriz de prueba**: el programa graba una cuadrícula de pequeños cuadrados, cada
uno con una potencia y una velocidad distintas. Usted mira el resultado y elige.

![La matriz de prueba: rangos de potencia y de velocidad, tamaño y separación de los cuadrados](images/07-matrice-de-test.png)

1. Abra **Herramientas › Matriz de prueba**.
2. Elija un **rango de potencia** (**Potencia mínima (%)** y potencia máxima, por ejemplo del 10 al 60 %) y
   un **rango de velocidad** (por ejemplo de 1000 a 4000 mm/min). Los cuadrados llevan sus valores.
3. Haga clic en **GENERAR MATRIZ DE PRUEBA**: se abre el paso **Grabar** y muestra la matriz.
4. Ponga un **retal del mismo material** en la mesa, haga el enfoque (§ 3.5) y encuadre (**Encuadrar** en el
   bloque **Lanzamiento**, o F6).
5. Haga clic en **Iniciar** y **quédese junto a la máquina**.
6. Mire el resultado:
   - para el **grabado**, elija el cuadrado más bonito: oscuro sin estar quemado, con bordes nítidos;
   - para el **corte**, busque la velocidad más rápida que atraviese limpiamente (dé la vuelta al retal
     para comprobarlo);
   - para el **marcado**, la potencia más baja que deje una línea bien visible.
7. Copie la potencia y la velocidad de ese cuadrado en la capa correspondiente (paso **Configurar**), en su
   material.

> **Consejo**: la matriz también puede grabar un trozo de su propia imagen en cada cuadrado. Es la mejor
> manera de elegir los ajustes de una foto.
