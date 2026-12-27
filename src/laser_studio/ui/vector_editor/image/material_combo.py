""""Matière" (material) list of the settings of a canvas image."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox

from laser_studio.i18n import tr
from laser_studio.models.image_materials import BUILTIN, USER_PREFIX


class MaterialComboBox(QComboBox):
    """Material: the supplied materials, then those of the user (key "user:<name>"). As long as none is chosen, the
    list shows a prompt text (no "without material" entry).

    It only chooses; bound to the ImageSettings model (material), which sets the settings of the material when
    the user chooses it (ImageSettings.choose_material; the fields remain editable).

        combo = MaterialComboBox()
        combo.activated.connect(lambda _i: settings.choose_material(combo.material(),
        library.get(combo.material())))
        combo.set_materials(["Mon bois"])
    """

    # Chosen material: its key.
    material_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        # The labels are long (material examples: 62 characters in
        # French, 85 in German). By default, a drop-down list takes
        # the width of its LONGEST item as minimum width. So we
        # set a short minimum width; the open list, however,
        # stays wide enough to read everything.
        self.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.setMinimumContentsLength(12)
        self.setPlaceholderText(tr("img.material_placeholder"))
        self.set_materials(())
        self.setToolTip(tr("img.material_bg_tooltip"))
        self.currentIndexChanged.connect(
            lambda _index: self.material_changed.emit(self.material())
        )

    def set_materials(self, user_names):
        """Fill the list again: supplied materials, then the materials `user_names` of the user. Without signal; the
        displayed material is kept if it still exists, otherwise the prompt text comes back.

        Args:
            user_names: names of the materials of the user.
        """
        current = self.currentData()
        blocked = self.blockSignals(True)
        self.clear()
        for key in BUILTIN:
            self.addItem(tr(f"img.mat.{key}"), key)
        if user_names:
            self.insertSeparator(self.count())
            for name in user_names:
                self.addItem(name, USER_PREFIX + name)
        for i in range(self.count()):
            if self.itemData(i) is not None:
                self.setItemData(i, self.itemText(i), Qt.ItemDataRole.ToolTipRole)
        index = self.findData(current) if current is not None else -1
        self.setCurrentIndex(index)                  # -1: prompt text
        self.view().setMinimumWidth(self.view().sizeHintForColumn(0) + 24)
        self.blockSignals(blocked)

    def material(self):
        """Key of the chosen material ("" if none).

        Returns:
            The key of the chosen material (user materials are prefixed by `USER_PREFIX`), "" if none.
        """
        return self.currentData() or ""
