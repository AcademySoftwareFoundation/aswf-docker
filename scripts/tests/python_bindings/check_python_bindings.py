# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Runs in a ci-vfxall image: imports the Python bindings of every package
whose recipe builds them, with the image's python3 and default environment
(no PYTHONPATH), as a user would. Which packages and versions the image has
comes from its SBOM (/usr/local/aswf/sbom.cdx.json), so the expected
bindings follow versions.yaml without being listed per year here.

Each import runs in its own python3 process (a crash or a hang only fails
that check). For each check it prints:
  RESULT <check> PASS|FAIL|SKIP
  INFO <check> <where the module was loaded from, its version, or the error>
A check fails if the import fails, if the module isn't loaded from under
/usr/local, or if the version the module reports doesn't match the SBOM's.
Exits 1 if a check failed.
"""

import json
import subprocess
import sys

SBOM = "/usr/local/aswf/sbom.cdx.json"
PREFIX = "/usr/local/"
TIMEOUT = 300


def version_tuple(version):
    return tuple(int(part) for part in version.split(".") if part.isdigit())


# check name -> (package in the SBOM, first version with bindings or None,
# code run by python3 -c: it must print "<module file> <version or ->")
CHECKS = {
    "cpython-stdlib": (
        "cpython",
        None,
        # C extension modules which build against Conan packages
        "import ssl, sqlite3, ctypes, lzma, bz2, zlib, decimal, uuid, hashlib, "
        "pyexpat, _tkinter, readline, curses, dbm.gnu, sys; "
        "print(ssl.__file__, '.'.join(map(str, sys.version_info[:3])))",
    ),
    "numpy": (
        "cpython",
        None,
        "import numpy; print(numpy.__file__, '-')",
    ),
    "imath": (
        "imath",
        None,
        "import imath; v = imath.V3f(1, 2, 3); assert v.length() > 3; print(imath.__file__, '-')",
    ),
    "imathnumpy": (
        "imath",
        None,
        "import imath, imathnumpy; print(imathnumpy.__file__, '-')",
    ),
    "OpenEXR": (
        "openexr",
        "3.2",
        "import OpenEXR; print(OpenEXR.__file__, getattr(OpenEXR, '__version__', '-'))",
    ),
    "PyOpenColorIO": (
        "opencolorio",
        None,
        "import PyOpenColorIO as ocio; ocio.Config.CreateRaw(); print(ocio.__file__, ocio.__version__)",
    ),
    "OpenImageIO": (
        "openimageio",
        None,
        "import OpenImageIO as oiio; oiio.ImageSpec(4, 4, 3, oiio.FLOAT); "
        "print(oiio.__file__, oiio.VERSION_STRING)",
    ),
    "oslquery": (
        "osl",
        None,
        "import oslquery; print(oslquery.__file__, '-')",
    ),
    "MaterialX": (
        "materialx",
        None,
        # with the data libraries the Python package finds by itself
        "import MaterialX as mx; lib = mx.createDocument(); "
        "mx.loadLibraries(mx.getDefaultDataLibraryFolders(), mx.getDefaultDataSearchPath(), lib); "
        "assert lib.getNodeDefs(), 'no node definitions'; print(mx.__file__, mx.getVersionString())",
    ),
    "pxr": (
        "openusd",
        None,
        "from pxr import Usd, Sdf, Tf, UsdGeom; "
        "stage = Usd.Stage.CreateInMemory(); UsdGeom.Xform.Define(stage, '/root'); "
        "v = Usd.GetVersion(); print(Usd.__file__, f'{v[1]}.{v[2]:02d}')",
    ),
    "rawtoaces": (
        "rawtoaces",
        None,
        "import rawtoaces; print(rawtoaces.__file__, '-')",
    ),
    "PySide": (
        "pyside",
        None,
        None,  # set below from the Qt major version
    ),
}

PYSIDE_CODE = (
    "import PySide{major}, shiboken{major}; "
    "from PySide{major} import QtCore, QtGui, QtWidgets; "
    "print(PySide{major}.__file__, PySide{major}.__version__)"
)


def run(code):
    """Runs `code` in a new python3 process: (ok, output's last line)."""
    try:
        proc = subprocess.run(
            ["python3", "-c", code],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"timed out after {TIMEOUT}s"
    out = (proc.stdout + proc.stderr).strip().splitlines()
    last = out[-1] if out else ""
    if proc.returncode != 0:
        return False, f"exit {proc.returncode}: {last}"
    return True, last


def versions_match(reported, packaged):
    """The module's version matches the package's on as many components as
    the module reports (OpenImageIO 2.4.17 for package 2.4.17.0)."""
    reported_parts = version_tuple(reported)
    return (
        bool(reported_parts)
        and reported_parts == version_tuple(packaged)[: len(reported_parts)]
    )


def main():
    with open(SBOM, encoding="utf-8") as f:
        packages = {c["name"]: c["version"] for c in json.load(f).get("components", [])}
    failed = False
    for check, (package, since, code) in CHECKS.items():
        version = packages.get(package)
        if version is None:
            print(f"RESULT {check} SKIP")
            print(f"INFO {check} no {package} package in the image")
            continue
        if since is not None and version_tuple(version) < version_tuple(since):
            print(f"RESULT {check} SKIP")
            print(
                f"INFO {check} {package} {version} has no Python bindings (from {since})"
            )
            continue
        script = code
        if check == "PySide":
            # Qt 5's is PySide2, Qt 6's PySide6
            script = PYSIDE_CODE.format(major="2" if version.startswith("5.") else "6")
        ok, line = run(script)
        if ok:
            where, _, reported = line.partition(" ")
            if not where.startswith(PREFIX):
                ok, line = False, f"loaded from {where}, not from under {PREFIX}"
            elif reported not in ("", "-") and not versions_match(reported, version):
                ok, line = (
                    False,
                    f"version {reported}, but the image has {package} {version}",
                )
            else:
                line = f"{where} ({package} {version})"
        failed = failed or not ok
        print(f"RESULT {check} {'PASS' if ok else 'FAIL'}")
        print(f"INFO {check} {line}")
        sys.stdout.flush()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
