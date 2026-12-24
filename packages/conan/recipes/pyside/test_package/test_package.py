# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

"""Imports PySide and Shiboken, checks their versions and Qt's, and runs a
QCoreApplication (no display needed)."""

import importlib
import sys

pyside_version, qt_version = sys.argv[1:3]
major = pyside_version.split(".")[0]
suffix = "2" if major == "5" else major

pyside = importlib.import_module(f"PySide{suffix}")
shiboken = importlib.import_module(f"shiboken{suffix}")
QtCore = importlib.import_module(f"PySide{suffix}.QtCore")

print(f"PySide{suffix} {pyside.__version__}, shiboken{suffix} {shiboken.__version__}, Qt {QtCore.qVersion()}")

app = QtCore.QCoreApplication([])
QtCore.QTimer.singleShot(0, app.quit)
app.exec_() if suffix == "2" else app.exec()

errors = []
if pyside.__version__ != pyside_version:
    errors.append(f"PySide version {pyside.__version__}, expected {pyside_version}")
if shiboken.__version__ != pyside_version:
    errors.append(f"shiboken version {shiboken.__version__}, expected {pyside_version}")
if QtCore.qVersion() != qt_version:
    errors.append(f"Qt version {QtCore.qVersion()}, expected {qt_version}")
if errors:
    sys.exit("\n".join(errors))
