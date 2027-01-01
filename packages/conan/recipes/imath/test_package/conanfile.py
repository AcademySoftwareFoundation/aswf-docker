# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.build import can_run
from conan.tools.cmake import CMake, cmake_layout
import os
from aswf_python_test import test_python_import  # ASWF: Python bindings test


class TestPackageConan(ConanFile):
    settings = "os", "arch", "compiler", "build_type"
    generators = "CMakeToolchain", "CMakeDeps", "VirtualRunEnv"
    test_type = "explicit"

    def layout(self):
        cmake_layout(self)

    def requirements(self):
        self.requires(self.tested_reference_str)
        # ASWF: cpython (not visible from the tested package) for the Python bindings test
        self.requires("cpython/[>=3.0.0]")
        # ASWF: PyImath links Boost.Python, not visible from imath either
        self.requires("boost/[>=1.80]")

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def test(self):
        if can_run(self):
            bin_path = os.path.join(self.cpp.build.bindirs[0], "test_package")
            self.run(bin_path, env="conanrun")
            # ASWF: the Python bindings
            test_python_import(self, "imath", "imath", "assert m.V3f(1, 2, 3).length() > 3")
            test_python_import(self, "imath", "imathnumpy")
