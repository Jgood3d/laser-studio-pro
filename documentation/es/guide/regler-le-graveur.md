# 3. Ajustar el grabador de una vez por todas

Estos ajustes se hacen **una sola vez** por máquina. Después, no hace falta tocarlos.

## 3.1 Elegir su máquina en el catálogo

En **Primeros pasos**, haga clic en **Abrir el catálogo** (o **Archivo › Ajustes… › Ajustes del grabador ›
Desde el catálogo…**).

![El catálogo de máquinas: marca, modelo y lo que publica el fabricante](images/02-catalogue-des-machines.png)

1. Busque su marca y su modelo (el campo de búsqueda de arriba ayuda).
2. Compruebe el área de trabajo indicada a la derecha.
3. Haga clic en **Crear el perfil**.

¿Su grabador no está en la lista? No pasa nada: en **Ajustes del grabador**, haga clic en **+ Nueva
máquina** e introduzca usted mismo el **ancho** y la **profundidad** del área de trabajo (según la
documentación del fabricante) y el **tamaño del punto**.

![Ajustes del grabador: perfil, dimensiones del área de trabajo, tamaño del punto](images/03-parametres-du-graveur.png)

> **El tamaño del punto** es el diámetro del punto de luz del láser bien enfocado (a menudo de 0,08 a
> 0,1 mm para un diodo). Laser Studio Pro lo usa para proponer el número adecuado de líneas por milímetro
> al grabar.

## 3.2 Conectar el grabador

1. **Encienda el grabador** y conéctelo al ordenador por **USB**.
2. En **Primeros pasos**, haga clic en **Conectar**. Se abre el paso **Grabar**, con el panel **Grabadora**
   abajo de la ventana; también puede elegir ahí el puerto y hacer clic en **Conectar**. Este panel solo
   aparece en **Grabar**: **Ctrl+J** lo despliega o lo pliega. En una pantalla pequeña (ventana de menos
   de 850 píxeles de alto, por ejemplo un portátil al 125 o 150 %), queda plegado al abrir **Grabar** para
   dejar sitio a la vista previa; se despliega solo al conectar, durante un grabado, ante una alarma o al
   hacer clic en la insignia de estado.
3. Cuando la conexión sale bien, el estado del grabador aparece en el panel: **Listo**. Arriba de la
   ventana, una insignia indica **Conectado**, y el botón rojo **Parada de emergencia** aparece a su lado.

![Grabador conectado: el paso Grabar, con el panel inferior (conexión, movimientos manuales, estado «Listo»)](images/05-graveur-connecte.png)

**¿No aparece el puerto?**

- En **Windows**, puede faltar el controlador USB de la placa del grabador (a menudo un controlador
  «CH340» o «CP210x», suministrado por el fabricante). El botón **¿No aparece el puerto?** (junto a la
  lista de puertos) explica qué instalar.
- En **Linux**, su usuario debe pertenecer al grupo `dialout`: `sudo usermod -aG dialout $USER` y después
  cierre la sesión y vuelva a entrar.
- Pruebe otro cable USB: algunos cables solo cargan y no transmiten datos.

Al conectar, Laser Studio Pro lee la configuración del grabador y le avisa si un ajuste importante plantea
un problema (modo láser desactivado, sin homing…).

## 3.3 Hacer el homing (o prescindir de él)

El **homing** lleva el cabezal contra sus topes (los «finales de carrera») para que conozca su posición
exacta. Es lo que garantiza que una pieza colocada en la esquina de la mesa se grabe en la esquina de la
mesa.

- Su grabador tiene finales de carrera: haga clic en **Homing** (en Primeros pasos), en el icono de la casa
  del panel Grabadora, o en **Origen** en el bloque **Lanzamiento** del paso **Grabar**. El cabezal va a su
  origen y se detiene. Hágalo **en cada encendido**.
- Su grabador **no tiene finales de carrera**: el programa lo detecta al conectar y se lo indica (homing no
  admitido). A partir de ahí no envía nunca la orden de homing. Simplemente lleve el cabezal a mano a la
  esquina delantera izquierda antes de encender el grabador: ese será el origen.

## 3.4 La configuración GRBL

Su grabador funciona con **GRBL**, un pequeño programa que recibe las órdenes de movimiento. Sus ajustes
están en **Archivo › Ajustes… › Configuración GRBL**.

![Configuración GRBL: comando láser, potencia máxima, sobrebarrido, G-Code de inicio y final](images/04-configuration-grbl.png)

Para empezar, con el grabador conectado, haga clic en **Leer desde la máquina** (marco **Ajustes completos de
GRBL ($$)**): el programa recupera los ajustes reales de la máquina. Después compruebe que **Valor S máximo
($30)** coincide con el ajuste `$30` leído (a menudo 1000): sirve para calcular los porcentajes de potencia.

Deje los demás ajustes por defecto mientras todo funcione:

- **Comando láser** en **M4 dinámico** (potencia dinámica): la potencia sigue la velocidad real, así que las
  esquinas no se queman. Es la elección correcta para un diodo.
- **Orden de corte seguro**: marcado. El programa graba antes de cortar y corta el interior de una pieza
  antes que su contorno, para que nada se mueva por el camino.

## 3.5 El enfoque

El láser debe estar a la **altura correcta** sobre el material: es lo que da un punto fino y un grabado
nítido. Cada grabador tiene su método (calzo suministrado, rueda, distancia indicada en el manual): siga el
del fabricante y **repítalo cada vez que cambie el grosor del material**. Un grabado borroso o ancho casi
siempre se debe a un enfoque olvidado.

## 3.6 El encuadre: comprobar la posición antes de grabar

Antes de cada grabado, **encuadre**: el cabezal recorre el contorno del trabajo con el láser apenas
encendido (0,5 % de potencia), lo justo para ver el punto de luz sin marcar el material.

- **F6**, o el botón **Encuadrar** del bloque **Lanzamiento** (paso **Grabar**): el rectángulo que contiene
  todo el trabajo.
- **Mayús+F6**: el contorno más ajustado alrededor de cada pieza, útil para una forma redonda o recortada.

Si la pieza sobresale del material, mueva el material (o el trabajo) y vuelva a encuadrar. ¿No se ve el
punto de luz? Suba la **Potencia del encuadre** en la Configuración GRBL (1 o 2 % basta en algunos diodos).
