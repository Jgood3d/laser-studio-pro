# pyqtgraph for EPEL 10, built in the alemorvan/laser-studio-pro Copr only (see packaging/fedora/README.md).
#
# Derived from the Fedora package (python-pyqtgraph 0.14.0-2), trimmed because EPEL 10 lacks pyopengl
# and pytest-xvfb: no documentation, no upstream test suite, and PyQt6 instead of PyQt5 + pyopengl
# (Laser Studio Pro only uses the 2D widgets with PyQt6; pyqtgraph.opengl needs pyopengl, not installed).
# shortcut: Copr-only stopgap, drop it once python-pyqtgraph has an epel10 branch.

%global srcname pyqtgraph

Name:           python-pyqtgraph
Version:        0.14.0
Release:        0.1%{?dist}
Summary:        Scientific Graphics and GUI Library for Python
License:        MIT
URL:            https://www.pyqtgraph.org/
Source:         https://github.com/pyqtgraph/pyqtgraph/archive/refs/tags/pyqtgraph-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
# Smoke test in %%check.
BuildRequires:  python3-pyqt6
BuildRequires:  python3-numpy

%global _description %{expand:
PyQtGraph is a pure-python graphics and GUI library built on PyQt / PySide and
numpy. It is intended for use in mathematics / scientific / engineering
applications.}

%description %_description


%package -n python3-pyqtgraph
Summary:        %{summary}
Requires:       python3-pyqt6
Requires:       python3-numpy

%description -n python3-pyqtgraph %_description


%prep
%autosetup -n %{srcname}-%{srcname}-%{version}


%generate_buildrequires
%pyproject_buildrequires


%build
%pyproject_wheel


%install
%pyproject_install
%pyproject_save_files -l pyqtgraph


%check
# The 2D plot widget with PyQt6, as Laser Studio Pro uses it.
export QT_QPA_PLATFORM=offscreen
%{py3_test_envvars} %{python3} -c '
from PyQt6.QtWidgets import QApplication
import pyqtgraph as pg
app = QApplication([])
w = pg.PlotWidget()
w.plot([0, 1, 2], [2, 0, 1])
assert pg.Qt.QT_LIB == "PyQt6", pg.Qt.QT_LIB
'


%files -n python3-pyqtgraph -f %{pyproject_files}
%doc CHANGELOG README.md


%changelog
* Sun Dec 06 2026 Antoine Le Morvan <antoine@le-morvan.com> - 0.14.0-0.1
- EPEL 10 build for the laser-studio-pro Copr, from Fedora's 0.14.0-2:
  no docs, no upstream tests, PyQt6 instead of PyQt5 and pyopengl
