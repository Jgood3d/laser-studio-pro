---
hide:
  - toc
---

# Laser Studio Pro

<div class="lsp-accroche" markdown>

**El estudio creativo libre y gratuito para su grabador láser GRBL.**
Prepare una foto, dibuje o importe sus formas, cree una caja, un puzle o un llavero con unos pocos
ajustes, y luego controle su grabador hasta la pieza terminada: todo se hace en un solo programa, en
Windows, macOS y Linux.

[Descargar Laser Studio Pro](#descargar){ .md-button .md-button--primary }
[Instalación](installation.md){ .md-button }

</div>

![La etapa Preparar: una foto tramada sobre la mesa, lista para grabar (interfaz en francés)](images/screenshots/04-onglet-preparer.png)

## Verlo en vídeo

Primeros pasos con Laser Studio Pro en pocos minutos (en francés). Hay más vídeos en el [canal de YouTube de Laser Studio Pro](https://www.youtube.com/@LaserStudioPro).

<div class="lsp-video">
<iframe src="https://www.youtube-nocookie.com/embed/aAe80fY_a7U?start=38" title="Primeros pasos con Laser Studio Pro" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
</div>

## Lo que puede hacer

<div class="grid cards" markdown>

-   **Grabar sus fotos**

    ---

    Preajustes de imagen, brillo, contraste y nitidez, varios métodos de tramado: la foto se ajusta
    y se comprueba antes de calentar la primera tabla.

-   **Cortar y grabar en vectorial**

    ---

    Un editor vectorial completo: formas, texto, nodos de Bézier, operaciones booleanas, importación
    SVG y DXF, vectorización de imágenes, anidado automático de las piezas.

-   **Crear sin dibujar**

    ---

    Las herramientas fabrican la pieza por usted: caja con uniones de dedos, puzle, bola de Navidad,
    llavero, posavasos, guirnalda de nombres y una biblioteca de modelos listos.

-   **Encontrar los ajustes correctos**

    ---

    Capas y materiales guardados para cada máquina, matriz de prueba para encontrar velocidad y
    potencia, catálogo de las máquinas del mercado.

-   **Grabar con confianza**

    ---

    Vista previa del recorrido del láser con los colores del material, encuadre, pausa y reanudación,
    botón de parada de emergencia siempre visible.

-   **Ir más lejos**

    ---

    Grabado en relieve, separación color / vidrio para cajas de luz, Stencil Studio para plantillas y
    el Compagnon para grabar a distancia desde una Raspberry Pi.
    Véase también [El grabado en relieve](reference/gravure-en-relief.md) y
    [La separación de color / vidrio](reference/separation-couleur-verre.md).

</div>

## En imágenes

<div class="grid" markdown>

![La simulación del recorrido del láser](images/shot-path-simulation.png)

![El generador de llaveros](images/shot-keychain-generator.png)

</div>

Y el resultado, sobre vidrio pintado: la capa negra grabada, la capa de color impresa, y luego ambas
juntas con una luz detrás.

<div class="grid" markdown>

![La capa negra grabada sobre vidrio pintado](images/result-black-layer.jpg)

![El resultado, retroiluminado](images/result-backlit.jpg)

</div>

## Descargar { #descargar }

Laser Studio Pro es gratuito, sin cuenta y sin publicidad. La última versión está en la
[página de versiones publicadas](https://github.com/Jgood3d/laser-studio-pro/releases/latest) del
proyecto.

| Su sistema | Archivo que debe tomar | |
|---|---|---|
| **Windows** 10 y 11 | `LaserStudioPro_Setup-<version>-Windows.exe` | [Descargar](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Apple Silicon (M1, M2…) | `LaserStudioPro_<version>_macos_arm64.dmg` | [Descargar](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Intel | `LaserStudioPro_<version>_macos_x86_64.dmg` | [Descargar](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Fedora** 43 a 45, **RHEL / Rocky / Alma** 10 | repositorio Copr, actualizado con el sistema | [Instalar](installation.md#fedora){ .md-button } |
| **Debian** 13, **Ubuntu** 25.04 y posteriores | `laser-studio-pro_<version>_all.deb` | [Descargar](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Otros Linux** (Ubuntu 22.04 y 24.04, Debian 12, RHEL 9…) | `LaserStudioPro-<version>-x86_64.AppImage` | [Descargar](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |

Cada sistema tiene sus pequeñas particularidades en el primer arranque (advertencia de Windows,
aplicación no firmada en macOS, permisos del puerto USB en Linux): la página
[Instalación](installation.md) las explica paso a paso.

## ¿Es compatible su grabador?

Laser Studio Pro controla los grabadores y cortadoras láser con **firmware GRBL** conectados por
**USB**: es el caso de la mayoría de los grabadores de diodo del mercado, los que funcionan con
LaserGRBL o con LightBurn en modo GRBL. El catálogo integrado ya conoce, entre otros, modelos de
Atomstack, Creality, Elegoo, Longer, Ortur, Sculpfun y xTool: la máquina se elige en el primer
arranque y sus dimensiones se ajustan solas. Los grabadores de referencia del equipo son las Elegoo Phecda de 10 W y 20 W, y
la Longer Ray5 (dos ejes, sin Z) funciona desde la versión 3.0.6.

Las máquinas que no hablan GRBL (controladores Ruida de los láseres CO2, láseres galvo, modelos
recientes de xTool como el S1 o el F1) no son compatibles.

## Primeros pasos

1. **[Instale](installation.md)** Laser Studio Pro y lea las normas de seguridad: un grabador láser
   nunca debe funcionar sin vigilancia, y unas gafas de protección adecuadas a su longitud de onda
   son imprescindibles.
2. En el primer arranque, la ventana **Primeros pasos** le guía: elegir su máquina, conectarse, hacer
   un homing (búsqueda de origen), probar un encuadre.
3. Encuentre los ajustes correctos para su material con una matriz de prueba
   (**Herramientas › Matriz de prueba**).
4. Haga su primera pieza: una foto, una medalla de la biblioteca o un llavero con un nombre.

En el programa, la tecla **F1** abre esta documentación.

## ¿Por qué Laser Studio Pro es gratuito, y lo seguirá siendo? { #gratuit }

Laser Studio Pro ha sido desarrollado por apasionados del grabado láser para apasionados del grabado
láser, y porque el programa de referencia, LaserGRBL, ya no evoluciona desde principios de 2025.

Sus desarrolladores eligieron la licencia libre [GNU GPL versión 3](https://www.gnu.org/licenses/gpl-3.0.html)
para que este programa siga siendo libre y de código abierto. Cualquiera puede usarlo gratis para
todos sus proyectos, copiar su código, modificarlo, mejorarlo y compartir el resultado con la
comunidad. La GPL garantiza además que seguirá siendo así: toda versión modificada y redistribuida
debe publicarse con la misma licencia y con su código fuente.

¿Necesita ayuda? Escriba a [laserstudiopro.support@proton.me](mailto:laserstudiopro.support@proton.me),
o únase a la comunidad desde **Ayuda › Acerca de y apoyo…** en el programa.
