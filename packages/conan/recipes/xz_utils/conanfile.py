# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
#
# From: https://github.com/conan-io/conan-center-index/blob/4622ac85d1cec8cb7a2fcc8a1796d4b73bff285e/recipes/xz_utils/all/conanfile.py

from conan import ConanFile
from conan.tools.files import load
import os
import re

class SystemXZUtilsConan(ConanFile):
    name = "xz_utils"
    version = "system"
    package_type = "unknown"

    settings = "os", "arch", "compiler", "build_type"
   
    def package_info(self):
        self.cpp_info.includedirs = []
        self.cpp_info.system_libs = ["lzma"]
        
        self.cpp_info.set_property("cmake_file_name", "LibLZMA")
        self.cpp_info.set_property("cmake_target_name", "LibLZMA::LibLZMA")

        # The variables CMake's FindLibLZMA sets, which some projects test instead of the
        # target (e.g. minizip-ng: LIBLZMA_FOUND). The Conan-generated config files only set
        # LibLZMA_FOUND.
        variables = {
            "LIBLZMA_FOUND": "TRUE",
            "LIBLZMA_INCLUDE_DIR": "/usr/include",
            "LIBLZMA_INCLUDE_DIRS": "/usr/include",
            "LIBLZMA_LIBRARY": "/usr/lib64/liblzma.so",
            "LIBLZMA_LIBRARIES": "LibLZMA::LibLZMA",
            "LIBLZMA_HAS_AUTO_DECODER": "TRUE",
            "LIBLZMA_HAS_EASY_ENCODER": "TRUE",
            "LIBLZMA_HAS_LZMA_PRESET": "TRUE",
        }
        # The package version stays "system": the distro's version, from pkg-config
        pc = "/usr/lib64/pkgconfig/liblzma.pc"
        match = re.search(r"^Version:\s*(\d+)\.(\d+)\.(\d+)", load(self, pc), re.MULTILINE) if os.path.isfile(pc) else None
        if match:
            major, minor, patch = match.groups()
            version = f"{major}.{minor}.{patch}"
            variables.update({
                "LIBLZMA_VERSION": version,
                "LIBLZMA_VERSION_STRING": version,
                "LIBLZMA_VERSION_MAJOR": major,
                "LIBLZMA_VERSION_MINOR": minor,
                "LIBLZMA_VERSION_PATCH": patch,
            })
        self.cpp_info.set_property("cmake_extra_variables", variables)
