# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""ASWF Conan hook: strips RPATH/RUNPATH entries that aren't $ORIGIN-relative.

Many projects' build systems write absolute install RPATHs into their
binaries (CMAKE_INSTALL_RPATH_USE_LINK_PATH, CMAKE_INSTALL_RPATH set to the
install prefix, libtool), which in a Conan build means paths into the Conan
cache. Our images deploy every package into /usr/local and find libraries
through LD_LIBRARY_PATH, where those paths are dead at best, and they make
packages depend on where the cache was. Only $ORIGIN-relative entries are
useful (Qt plugins, PySide's Python modules), so this hook keeps those and
removes every other entry from the ELF executables and shared libraries in
the package folder, rather than each recipe fighting its project's build
system.

It runs in post_package, before Conan computes the package manifest and
revision, so the stripped binaries are what gets uploaded. Linking against
a stripped shared library no longer finds that library's own dependencies
through its RUNPATH: global.conf sets tools.build:add_rpath_link instead.

Needs patchelf and readelf (both in the package builder image). Like the
other hooks, this module must stay import-free of the `aswfdocker` pip
package: it runs inside the build container, where only Conan is installed.
"""

import os
import re
import shutil
import stat
import subprocess
import sys

from conan.errors import ConanException

ELF_MAGIC = b"\x7fELF"
# e_type values of files the dynamic loader reads RPATH/RUNPATH from
ET_EXEC = 2
ET_DYN = 3

DYNAMIC_RE = re.compile(r"\((RPATH|RUNPATH)\)\s+Library (?:rpath|runpath): \[(.*)\]")


def _is_dynamic_elf(path):
    """True for ELF executables and shared libraries (not objects or archives)."""
    try:
        with open(path, "rb") as f:
            header = f.read(18)
    except OSError:
        return False
    if len(header) < 18 or header[:4] != ELF_MAGIC:
        return False
    byteorder = "little" if header[5] == 1 else "big"
    return int.from_bytes(header[16:18], byteorder) in (ET_EXEC, ET_DYN)


def _read_rpath(readelf, path):
    """Returns (tag, value) for the file's RPATH or RUNPATH, or None."""
    result = subprocess.run(
        [readelf, "-dW", path], capture_output=True, text=True, check=False
    )
    for line in result.stdout.splitlines():
        m = DYNAMIC_RE.search(line)
        if m:
            return m.group(1), m.group(2)
    return None


def _keep(entry):
    return entry.startswith("$ORIGIN") or entry.startswith("${ORIGIN}")


def _strip(readelf, patchelf, path):
    """Strips path's entries that aren't $ORIGIN-relative.

    Returns (tag, old value, new value), or None if nothing changed.
    """
    found = _read_rpath(readelf, path)
    if not found:
        return None
    tag, value = found
    kept = [e for e in value.split(":") if e and _keep(e)]
    new_value = ":".join(kept)
    if new_value == value:
        return None
    if kept:
        # --set-rpath turns an RPATH into a RUNPATH unless forced
        cmd = [patchelf, "--set-rpath", new_value]
        if tag == "RPATH":
            cmd.append("--force-rpath")
    else:
        cmd = [patchelf, "--remove-rpath"]
    # installed files may be read-only (e.g. 0555)
    mode = os.stat(path).st_mode
    if not mode & stat.S_IWUSR:
        os.chmod(path, mode | stat.S_IWUSR)
    try:
        subprocess.run([*cmd, path], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise ConanException(
            f"hook_aswf_rpath: {' '.join(cmd)} {path} failed: {e.stderr.strip()}"
        ) from e
    finally:
        os.chmod(path, mode)
    return tag, value, new_value


def post_package(conanfile):
    if not sys.platform.startswith("linux"):
        return
    readelf = shutil.which("readelf")
    patchelf = shutil.which("patchelf")
    if not readelf or not patchelf:
        raise ConanException("hook_aswf_rpath: needs readelf and patchelf")
    changed = 0
    for dirpath, _, filenames in os.walk(conanfile.package_folder):
        for filename in filenames:
            path = os.path.join(dirpath, filename)
            if os.path.islink(path) or not _is_dynamic_elf(path):
                continue
            result = _strip(readelf, patchelf, path)
            if result:
                tag, value, new_value = result
                rel = os.path.relpath(path, conanfile.package_folder)
                conanfile.output.verbose(
                    f"{rel}: {tag} {value} -> {new_value or '(removed)'}"
                )
                changed += 1
    if changed:
        conanfile.output.info(
            f"Stripped RPATH/RUNPATH entries that aren't $ORIGIN-relative from {changed} file(s)"
            " (-vverbose lists them)"
        )
