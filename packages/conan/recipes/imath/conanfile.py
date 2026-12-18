# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get, replace_in_file, rmdir  # ASWF: replace_in_file for boost_python
from conan.tools.microsoft import is_msvc
from conan.tools.scm import Version
import os

required_conan_version = ">=2.0"


class ImathConan(ConanFile):
    name = "imath"
    description = (
        "Imath is a C++ and python library of 2D and 3D vector, matrix, and "
        "math operations for computer graphics."
    )
    license = "BSD-3-Clause"
    topics = ("computer-graphics", "matrix", "openexr", "3d-vector")
    homepage = "https://github.com/AcademySoftwareFoundation/Imath"
    url = "https://github.com/conan-io/conan-center-index"

    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
    }

    implements = ["auto_shared_fpic"]

    def layout(self):
        cmake_layout(self, src_folder="src")

    def validate(self):
        check_min_cppstd(self, 11)

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    # ASWF: the Python bindings (PyImath) need Python and boost_python
    def requirements(self):
        self.requires("cpython/3.13.3")
        self.requires("boost/1.88.0")

    def generate(self):
        tc = CMakeToolchain(self)
        tc.cache_variables["BUILD_TESTING"] = False
        if is_msvc(self) and self.settings.compiler.get_safe("cppstd"):
            # when msvc is working with a C++ standard level higher
            # than the default, we need the __cplusplus macro to be correct
            tc.variables["CMAKE_CXX_FLAGS"] = "/Zc:__cplusplus"
        # ASWF: ImathSetup.cmake forces CMAKE_INSTALL_RPATH_USE_LINK_PATH and an
        # absolute install RPATH, which put Conan cache paths in the installed
        # libraries; our libraries are found via the system/LD_LIBRARY_PATH instead
        tc.cache_variables["CMAKE_SKIP_INSTALL_RPATH"] = True
        # ASWF: build the Boost.Python bindings (PyImath); the pybind11 ones
        # (PYBIND11) are still experimental upstream
        tc.variables["PYTHON"] = "ON"
        tc.variables["PYBIND11"] = "OFF"
        # ASWF: imath does not use CMakeDeps, so cpython's use_conan_python.cmake
        # build module never runs. Set Python finder hints directly so
        # FindPython(3) resolves to the Conan Python rather than a system Python
        # that lacks development headers.
        cpython_info = self.dependencies["cpython"]
        py_version = Version(cpython_info.ref.version)
        py_exe = os.path.join(cpython_info.package_folder, "bin", f"python{py_version.major}.{py_version.minor}")
        tc.variables["Python_EXECUTABLE"] = py_exe
        tc.variables["Python3_EXECUTABLE"] = py_exe
        tc.variables["Python_ROOT_DIR"] = cpython_info.package_folder
        tc.variables["Python3_ROOT_DIR"] = cpython_info.package_folder
        tc.generate()

    def build(self):
        # ASWF: since 3.2, src/python/CMakeLists.txt calls
        # find_package(Boost CONFIG REQUIRED COMPONENTS python), but our
        # boost_python has the Python version in its component name (e.g.
        # Boost::python313), and CONFIG mode doesn't find our Boost
        if Version(self.version) >= "3.2.0":
            python_version = Version(self.dependencies["cpython"].ref.version)
            boost_component = f"python{python_version.major}{python_version.minor}"
            replace_in_file(self, os.path.join(self.source_folder, "src", "python", "CMakeLists.txt"),
                "find_package(Boost CONFIG REQUIRED COMPONENTS python)",
                f"find_package(Boost REQUIRED COMPONENTS {boost_component})")
            for d in ["PyImath", "PyImathNumpy", "PyImathTest"]:
                replace_in_file(self, os.path.join(self.source_folder, "src", "python", d, "CMakeLists.txt"),
                    "Boost::python",
                    f"Boost::{boost_component}")
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE.md", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()
        # rmdir(self, os.path.join(self.package_folder, "cmake"))  # ASWF: keep CMake files for builds outside Conan
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))
        # rmdir(self, os.path.join(self.package_folder, "lib", "cmake"))  # ASWF: keep CMake files for builds outside Conan

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "Imath")
        self.cpp_info.set_property("cmake_target_name", "Imath::Imath")
        self.cpp_info.set_property("pkg_config_name", "Imath")

        # Imath::ImathConfig - header only library
        imath_config = self.cpp_info.components["imath_config"]
        imath_config.set_property("cmake_target_name", "Imath::ImathConfig")
        imath_config.includedirs.append(os.path.join("include", "Imath"))

        # Imath::Imath - linkable library
        suffix = f"-{Version(self.version).major}_{Version(self.version).minor}"
        if self.settings.build_type == "Debug":
            suffix += "_d"
        imath_lib = self.cpp_info.components["imath_lib"]
        imath_lib.set_property("cmake_target_name", "Imath::Imath")
        imath_lib.set_property("pkg_config_name", "Imath")
        imath_lib.libs = [f"Imath{suffix}"]
        imath_lib.requires = ["imath_config"]
        # ASWF: PyImath is not a separate component, so its requirements are listed here
        imath_lib.requires.extend(["boost::python", "cpython::cpython"])
        if self.settings.os == "Windows" and self.options.shared:
            imath_lib.defines.append("IMATH_DLL")
        elif self.settings.os in ["Linux", "FreeBSD"]:
            imath_lib.system_libs.append("m")
