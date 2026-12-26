# QR code

[‹ Back to the tools](outils.md)

**Tools › QR code…** A link, a text or the access to a Wi-Fi network becomes a QR code to engrave: a single
vector object whose neighbouring modules are merged into clean outlines, ready for the engraving fill.

## Step by step

1. In **Content**, choose **Link or text** and type it, or **Wi-Fi network** and enter the network name, its
   password and its security. A short link makes a smaller code with bigger modules.
2. In **Code**, set the size (quiet zone included), the error correction and the quiet zone.
3. Check the preview and the line under it (number and size of the modules), then click **Import**. The code
   is placed like the other tools; **Undo** (Ctrl+Z) removes it.

## Settings

- **Code size (mm)**: side of the code, quiet zone included.
- **Error correction**: L (7%), M (15%), Q (25%) or H (30%). Higher correction reads even if some modules
  are damaged, but needs more modules, hence smaller modules at the same size.
- **Quiet zone (modules)**: margin around the code. The standard asks for 4. Below, a warning reminds you
  that the code only reads if the material all around keeps the shade of its background.
- **Invert**: tick it when engraving lightens the material (slate, anodised metal, dark wood). Engraving the
  modules would then give a negative code; with **Invert**, the background and the quiet zone are engraved,
  the modules stay dark and the code reads the right way round.
- **Engraving layer**: the layer that receives the code (an engraving layer by default).

## Readability

A warning appears under the settings when a module is smaller than 0.8 mm: the beam spills over the light
modules and the code may not read. Enlarge the code, lower the correction or shorten the content. The
generated code is also read back, as a phone would, as it will look once engraved (engraving that darkens the
material, or that lightens it with **Invert**).

Always make a test: engrave the code on an offcut and read it with your phone before starting the part.

The Wi-Fi password is stored in clear in the code: anyone who reads it sees it. It is not kept in the
settings of the tool.
