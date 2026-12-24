"""Faux widgets Qt (PyQt6.QtWidgets factice) : une fenêtre s'exécute sans QApplication, ce qui détecte les fautes
de frappe et les attributs manquants et vérifie sa logique (fenêtre de l'imbrication, test_nesting_apply.py).
Toute méthode Qt non définie ici est sans effet."""
import types


class Sig:
    def connect(self, fn):
        pass


class W:
    """Widget factice : toute méthode Qt non définie ici est sans effet."""
    def __init__(self, *a, **k):
        self._text = a[0] if a and isinstance(a[0], str) else ""
        self._enabled = True

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        if name.endswith(("Changed", "changed", "clicked", "toggled", "accepted", "rejected")):
            return Sig()
        return lambda *a, **k: W()

    def setText(self, t): self._text = t
    def text(self): return self._text
    def setEnabled(self, flag): self._enabled = flag


class Dialog(W):
    def __init__(self, parent=None):
        super().__init__()


class Spin(W):
    def __init__(self, *a, **k):
        super().__init__()
        self._v, self._lo, self._hi = 0.0, -1e9, 1e9

    def setRange(self, lo, hi): self._lo, self._hi = lo, hi
    def setValue(self, v): self._v = min(max(float(v), self._lo), self._hi)
    def value(self): return self._v


class IntSpin(Spin):
    def value(self): return int(self._v)


class Combo(W):
    def __init__(self, *a, **k):
        super().__init__()
        self.items, self._i = [], 0

    def addItem(self, text, data=None): self.items.append((text, data))
    def clear(self): self.items, self._i = [], 0
    def findData(self, d):
        return next((i for i, it in enumerate(self.items) if it[1] == d), -1)
    def currentIndex(self): return self._i
    def setCurrentIndex(self, i): self._i = max(0, min(i, len(self.items) - 1))
    def currentData(self): return self.items[self._i][1] if self.items else None
    def currentText(self): return self.items[self._i][0] if self.items else ""
    def setSpecialValueText(self, t): pass


class FontCombo(Combo):
    def currentFont(self):
        return types.SimpleNamespace(family=lambda: "DejaVu Sans")


class Check(W):
    def __init__(self, *a, **k):
        super().__init__(*a)
        self._c = False

    def setChecked(self, c): self._c = bool(c)
    def isChecked(self): return self._c


class Line(W):
    pass


class Item(W):
    def __init__(self, text=""):
        super().__init__(text)
        self._data = {}

    def setData(self, role, value): self._data[role] = value
    def data(self, role): return self._data.get(role)


class ListW(W):
    def __init__(self, *a, **k):
        super().__init__()
        self.items, self._row = [], -1

    def addItem(self, item):
        self.items.append(item)
        self._row = len(self.items) - 1

    def count(self): return len(self.items)
    def item(self, i): return self.items[i]
    def currentRow(self): return self._row
    def takeItem(self, i):
        self._row = -1
        return self.items.pop(i)


class ButtonBox(W):
    class StandardButton:
        Ok = 1
        Cancel = 2

    def __init__(self, *a, **k):
        super().__init__()
        self._buttons = {}

    def button(self, kind):
        return self._buttons.setdefault(kind, W())


def fake_widgets_module():
    m = types.ModuleType("PyQt6.QtWidgets")
    for name in ("QFormLayout", "QGroupBox", "QHBoxLayout", "QLabel", "QPushButton", "QScrollArea",
                 "QStackedWidget", "QTabWidget", "QVBoxLayout", "QWidget"):
        setattr(m, name, type(name, (W,), {}))
    m.QDialog = Dialog
    m.QDoubleSpinBox = Spin
    m.QSlider = IntSpin
    m.QSpinBox = IntSpin
    m.QComboBox = Combo
    m.QFontComboBox = FontCombo
    m.QCheckBox = Check
    m.QLineEdit = Line
    m.QListWidget = ListW
    m.QListWidgetItem = Item
    m.QDialogButtonBox = ButtonBox
    m.QFileDialog = type("QFileDialog", (W,), {"getOpenFileName": staticmethod(lambda *a, **k: ("/tmp/x.svg", ""))})
    return m
