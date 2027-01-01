# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

import os

from conan import ConanFile
from conan.tools.build import can_run
from conan.tools.cmake import CMake, cmake_layout
from aswf_python_test import test_python_import


class OSLTestConan(ConanFile):
    settings = "os", "compiler", "build_type", "arch"
    generators = "CMakeDeps", "CMakeToolchain"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)
        # cpython (not visible from the tested package) for the Python bindings test
        self.requires("cpython/[>=3.0.0]")

    def layout(self):
        cmake_layout(self)

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def test(self):
        if can_run(self):
            bin_path = os.path.join(self.cpp.build.bindir, "test_package")
            # stdosl.h, which every shader includes, is installed with the standard shaders
            stdosl = os.path.join(self.dependencies["osl"].package_folder, "share", "OSL", "shaders", "stdosl.h")
            self.run(f'"{bin_path}" "{stdosl}"', env="conanrun")
            # The Python bindings
            if self.dependencies["osl"].options.with_python:
                test_python_import(self, "osl", "oslquery")
