# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
# ASWF: not from Conan Center Index. Identical copies of this file are in the
# test_package of every recipe building Python bindings (the aswfdocker unit tests
# check that they stay identical): Conan loads it from the conanfile.py's folder.

"""Python bindings test, for test_package/conanfile.py."""

import os
import shlex

from conan.errors import ConanException
from conan.tools.files import save
from conan.tools.scm import Version

# Imports Python bindings the way an image does, from the package's own
# lib/pythonX.Y/site-packages (/usr/local/lib/pythonX.Y/site-packages in an image), with
# cpython's interpreter: an import error or a wrong install location fails the test
_PYTHON_IMPORT_TEST = """\
import importlib, os, site, sys
tested, module, check = sys.argv[1:4]
for directory in sys.argv[4:]:
    site.addsitedir(directory)
m = importlib.import_module(module)
where = os.path.realpath(m.__file__)
if not where.startswith(os.path.realpath(tested) + os.sep):
    sys.exit(f"{module} loaded from {where}, not from the package in {tested}")
exec(check, {"m": m})
print(f"{module} loaded from {where}")
"""


def test_python_import(conanfile, package, module, check="pass"):
    """Imports module from package's site-packages, then runs check (m is the module).

    conanfile requires cpython, which the tested package's requirement doesn't make
    visible.
    """
    cpython = conanfile.dependencies.host["cpython"]
    version = Version(cpython.ref.version)
    site_packages = os.path.join("lib", f"python{version.major}.{version.minor}", "site-packages")
    tested = conanfile.dependencies.host[package].package_folder
    if not os.path.isdir(os.path.join(tested, site_packages)):
        raise ConanException(f"{package} has no {site_packages}")
    # The tested package's first, then its dependencies' (e.g. OpenImageIO's for oslquery)
    folders = [tested] + [d.package_folder for d in conanfile.dependencies.host.values()
                          if d.package_folder and d.package_folder != tested]
    site_dirs = [os.path.join(f, site_packages) for f in folders if os.path.isdir(os.path.join(f, site_packages))]
    script = os.path.join(conanfile.build_folder, "test_python_import.py")
    save(conanfile, script, _PYTHON_IMPORT_TEST)
    python = os.path.join(cpython.package_folder, cpython.cpp_info.bindirs[0], "python")
    conanfile.run(shlex.join([python, "-I", script, tested, module, check] + site_dirs), env="conanrun")
