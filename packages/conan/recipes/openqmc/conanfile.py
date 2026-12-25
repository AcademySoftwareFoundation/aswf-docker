# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get
import os

required_conan_version = ">=2.1"


class OpenQMCConan(ConanFile):
    name = "openqmc"
    description = "Library for sampling high quality Quasi-Monte Carlo points and generating Blue Noise"
    license = "Apache-2.0"
    url = "https://github.com/AcademySoftwareFoundation/aswf-docker"
    homepage = "https://github.com/AcademySoftwareFoundation/openqmc"
    topics = ("quasi-monte-carlo", "blue-noise", "sampling", "rendering")
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        # OpenQMC's CMake defaults to header-only. False (our default, to build as much of
        # OpenQMC as possible) builds the blue noise tables into a library
        # (OPENQMC_ENABLE_BINARY), which reduces the binary size of consumers.
        "header_only": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "header_only": False,
    }
    implements = ["auto_shared_fpic", "auto_header_only"]

    def layout(self):
        cmake_layout(self, src_folder="src")

    def validate(self):
        check_min_cppstd(self, 14)

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = CMakeToolchain(self)
        # Scalar, OpenQMC's CMake default, forces scalar code in consumers
        # (OQMC_FORCE_SCALAR). Any other CPU value lets the headers pick SSE, AVX or
        # NEON code from the consumer's own compiler flags: only OpenQMC's tools
        # are compiled with -msse2 or -mavx2.
        tc.cache_variables["OPENQMC_ARCH_TYPE"] = "ARM" if str(self.settings.arch).startswith("armv8") else "SSE"
        tc.cache_variables["OPENQMC_ENABLE_BINARY"] = not self.options.header_only
        tc.cache_variables["OPENQMC_SHARED_LIB"] = bool(self.options.get_safe("shared"))
        tc.cache_variables["OPENQMC_FORCE_PIC"] = bool(self.options.get_safe("fPIC"))
        # The tools need TBB and glm, the tests GoogleTest and hypothesis: ci-openqmc
        # has them all for OpenQMC's own CI
        tc.cache_variables["OPENQMC_BUILD_TOOLS"] = False
        tc.cache_variables["OPENQMC_BUILD_TESTING"] = False
        tc.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE*", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "OpenQMC")
        self.cpp_info.set_property("cmake_target_name", "OpenQMC::OpenQMC")
        if self.options.header_only:
            self.cpp_info.bindirs = []
            self.cpp_info.libdirs = []
        else:
            self.cpp_info.libs = ["OpenQMC"]
            self.cpp_info.defines = ["OQMC_ENABLE_BINARY"]
