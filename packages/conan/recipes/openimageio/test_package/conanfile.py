# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.cmake import cmake_layout, CMake
from conan.tools.build import can_run
import os
from aswf_python_test import test_python_import  # ASWF: Python bindings test

class TestPackageConan(ConanFile):
    settings = "os", "compiler", "build_type", "arch"
    generators = "CMakeDeps", "CMakeToolchain", "VirtualRunEnv"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)
        # ASWF: cpython (not visible from the tested package) for the Python bindings test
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
            self.run(bin_path, env="conanrun")
            # ASWF: the Python bindings
            if self.dependencies["openimageio"].options.with_python:
                test_python_import(self, "openimageio", "OpenImageIO", "m.ImageSpec(4, 4, 3, m.FLOAT)")
