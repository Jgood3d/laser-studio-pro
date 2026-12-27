# Macros

Una macro envía algunas líneas de G-code con un clic: mover el cabezal 20 mm, volver al origen de la
máquina, encender un puntero a baja potencia… Sus botones aparecen bajo las acciones del trabajo (encuadre,
origen, repetir), en el marco **Trabajos** del panel **Grabadora**, junto a los movimientos manuales. También se
preparan con el grabador desconectado.

**Archivo › Ajustes…**, página *Macros*, o el botón a la derecha de las acciones del trabajo, abre el editor
(**Guardar** aplica la lista, **Descartar los cambios** vuelve a la lista guardada):

- **Añadir**, **Duplicar**, **Eliminar**, **Subir**, **Bajar**: la lista de macros, en el orden de los
  botones;
- **Nombre** (el texto del botón) e **Información** (texto emergente);
- **Pedir confirmación antes de enviar**;
- **Perfiles de máquina**: las máquinas donde aparece la macro. Ninguna casilla marcada: todas las máquinas;
- **G-Code**: una orden por línea. Los comentarios después de «;» se quitan.

Una macro solo se envía si el grabador está conectado, y nunca mientras se envía un trabajo. Si **enciende el
láser** (M3 o M4 con una potencia S superior a 0), se marca con un ⚠ y siempre se pide confirmación, con
**No** por defecto.

Las macros se guardan en el archivo `macros.yaml`, en la carpeta de datos de Laser Studio Pro.
**Exportar…** e **Importar…** permiten compartirlas. El archivo también se puede leer y editar a mano:

```yaml
macros:
  - name: Mover +20 X +10 Y
    tooltip: Mueve el cabezal, láser apagado
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Puntero 1 %
    confirm: true
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

Cada macro tiene un `name` (obligatorio) y un `gcode` (al menos una línea). Los demás campos son opcionales:

| Campo | Función |
|-------|---------|
| `tooltip` | el texto de la información del botón |
| `confirm` | `true`: pedir confirmación antes de enviar |
| `machines` | los perfiles de máquina donde aparece la macro (todas si falta) |

El `gcode` se escribe en bloque (`|`, una orden por línea) o en lista. La carpeta de datos se indica en la
línea «Données» del [registro de diagnóstico](journal-de-diagnostic.md).

Si el archivo está mal escrito (YAML no válido, macro sin nombre o sin G-Code), el editor lo indica al
abrirse, con el número de la macro o de la línea en cuestión. El archivo solo se sustituye si guarda nuevas
macros: corríjalo a mano primero si quiere conservarlo.

> **Atención**: en G91 (movimientos relativos), acuérdese de volver a G90 al final de la macro, si no el
> siguiente trabajo arrancaría en el lugar equivocado.

Con un grabador conectado a un **Laser Studio Compagnon**, las macros pasan por el Compagnon y exigen un
ordenador emparejado como administrador: véase [Las herramientas](outils.md#consola-ajustes-grbl-y-macros).
