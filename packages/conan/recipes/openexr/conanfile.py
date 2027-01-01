# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get, rmdir, replace_in_file
from conan.tools.scm import Version
import os

required_conan_version = ">=2.0"


class OpenEXRConan(ConanFile):
    name = "openexr"
    description = "OpenEXR is a high dynamic-range (HDR) image file format developed by Industrial Light & " \
                  "Magic for use in computer imaging applications."
    license = "BSD-3-Clause"
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://github.com/AcademySoftwareFoundation/openexr"
    topics = ("openexr", "hdr", "image", "picture")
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

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def requirements(self):
        self.requires("zlib/[>=1.2.11 <2]")
        # Note: OpenEXR and Imath are versioned independently.
        self.requires("imath/[>=3.1.9 <4]", transitive_headers=True)
        if Version(self.version) >= "3.2": # ASWF: we still support pre-libdeflate 3.1.x
            self.requires("libdeflate/[>=1.19 <2]", transitive_libs=True) # ASWF: otherwise linked looks at system libdeflate
        if Version(self.version) >= "3.4": # ASWF: we still support pre-OpenJPH 3.1.x - 3.3.x
            self.requires("openjph/[>=0.32.0 <1]")
        if Version(self.version) >= "3.5": # ASWF: we still support pre-zstd 3.1.x - 3.4.x
            self.requires("zstd/[>=1.5 <1.6]")
        # ASWF: OpenEXR 3.2 adds Python bindings
        if Version(self.version) >= "3.2":
            self.requires("cpython/[>=3.0.0]", visible=False)
        # ASWF: Starting with 3.3 they use pybind11
        if Version(self.version) >= "3.3":
            self.requires("pybind11/[>=2.0.0]", visible=False)

    def validate_build(self):
        check_min_cppstd(self, 17)

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["OPENEXR_BUILD_PYTHON"] = True # ASWF Build Python bindings
        tc.variables["OPENEXR_INSTALL_EXAMPLES"] = False
        tc.variables["BUILD_TESTING"] = False
        tc.variables["BUILD_WEBSITE"] = False
        tc.variables["DOCS"] = False
        tc.generate()

        cd = CMakeDeps(self)
        cd.set_property("openjph", "cmake_target_name", "openjph")
        cd.generate()

    def _patch_sources(self):
        if Version(self.version) >= "3.2": # ASWF: 3.1.x has no website/src
            # Even with BUILD_WEBSITE = False, Website examples target is compiled in 3.2
            replace_in_file(self, os.path.join(self.source_folder, "CMakeLists.txt"),
                            "add_subdirectory(website/src)",
                            "#  add_subdirectory(website/src)")
        if Version(self.version) >= "3.2" and Version(self.version) < "3.4":
            # ASWF: use Python3 cmake namespace instead of unversioned Python so that
            # Conan's Python3Config.cmake (config mode) is used rather than FindPython.cmake
            # (module mode).  Config mode calls find_dependency for cpython's transitive
            # deps (EXPAT::EXPAT, ZLIB::ZLIB, etc.) before the targets file is included,
            # which avoids "target EXPAT::EXPAT not found" errors at cmake generate time.
            # 3.4.x already uses Python3 cmake symbols so no patching needed there.
            py_cmake = os.path.join(self.source_folder, "src", "wrappers", "python", "CMakeLists.txt")
            replace_in_file(self, py_cmake,
                            "find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)",
                            "find_package(Python3 COMPONENTS Interpreter Development.Module REQUIRED)")
            replace_in_file(self, py_cmake,
                            "python_add_library (",
                            "python3_add_library (")
            replace_in_file(self, py_cmake,
                            '"${Python_LIBRARIES}"',
                            '"${Python3_LIBRARIES}"')
        if Version(self.version) >= "3.2":
            # ASWF: Conan sets Python3_LIBRARIES to every library of the cpython package
            # (libpython, Tk, Tcl, ...), not just libpython. A Python module doesn't link
            # libpython anyway (the interpreter provides it): Python3_add_library(MODULE)
            # already links Python3::Module, which is all it needs
            replace_in_file(self, os.path.join(self.source_folder, "src", "wrappers", "python", "CMakeLists.txt"),
                            'PRIVATE "${Python3_LIBRARIES}" ',
                            'PRIVATE ')
        if Version(self.version) >= "3.2" and Version(self.version) < "3.5":
            # ASWF: before 3.5 the module goes to <prefix>/python/OpenEXR (meant for
            # scikit-build wheels), which isn't on sys.path: install it to site-packages
            # like 3.5 does
            replace_in_file(self, os.path.join(self.source_folder, "src", "wrappers", "python", "CMakeLists.txt"),
                            'set(PYTHON_INSTALL_DIR "python/OpenEXR")',
                            'execute_process(\n'
                            '    COMMAND "${Python3_EXECUTABLE}" -Esc\n'
                            '        "import sysconfig, os; print(os.path.relpath(sysconfig.get_path(\'platlib\'), sysconfig.get_path(\'data\')))"\n'
                            '    OUTPUT_VARIABLE PYTHON_INSTALL_DIR\n'
                            '    OUTPUT_STRIP_TRAILING_WHITESPACE\n'
                            ')')

    def build(self):
        self._patch_sources()
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE.md", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()
        rmdir(self, os.path.join(self.package_folder, "share"))
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))
        # rmdir(self, os.path.join(self.package_folder, "lib", "cmake")) # ASWF: keep cmake files

    @staticmethod
    def _conan_comp(name):
        return f"openexr_{name.lower()}"

    def _add_component(self, name):
        component = self.cpp_info.components[self._conan_comp(name)]
        component.set_property("cmake_target_name", f"OpenEXR::{name}")
        return component

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "OpenEXR")
        self.cpp_info.set_property("pkg_config_name", "OpenEXR")

        lib_suffix = ""
        if not self.options.shared or self.settings.os == "Windows":
            openexr_version = Version(self.version)
            lib_suffix += f"-{openexr_version.major}_{openexr_version.minor}"
        if self.settings.build_type == "Debug":
            lib_suffix += "_d"

        # OpenEXR::OpenEXRConfig
        OpenEXRConfig = self._add_component("OpenEXRConfig")
        OpenEXRConfig.includedirs.append(os.path.join("include", "OpenEXR"))

        # OpenEXR::IexConfig
        IexConfig = self._add_component("IexConfig")
        IexConfig.includedirs = OpenEXRConfig.includedirs

        # OpenEXR::IlmThreadConfig
        IlmThreadConfig = self._add_component("IlmThreadConfig")
        IlmThreadConfig.includedirs = OpenEXRConfig.includedirs

        # OpenEXR::Iex
        Iex = self._add_component("Iex")
        Iex.libs = [f"Iex{lib_suffix}"]
        Iex.requires = [self._conan_comp("IexConfig")]
        if self.settings.os in ["Linux", "FreeBSD"]:
            Iex.system_libs = ["m"]

        # OpenEXR::IlmThread
        IlmThread = self._add_component("IlmThread")
        IlmThread.libs = [f"IlmThread{lib_suffix}"]
        IlmThread.requires = [
            self._conan_comp("IlmThreadConfig"), self._conan_comp("Iex"),
        ]
        if self.settings.os in ["Linux", "FreeBSD"]:
            IlmThread.system_libs = ["pthread", "m"]

        # OpenEXR::OpenEXRCore
        OpenEXRCore = self._add_component("OpenEXRCore")
        OpenEXRCore.libs = [f"OpenEXRCore{lib_suffix}"]
        OpenEXRCore.requires = [self._conan_comp("OpenEXRConfig"), "zlib::zlib"]
        if Version(self.version) >= "3.2": # ASWF: we still support pre-libdeflate 3.1.x
            OpenEXRCore.requires.append("libdeflate::libdeflate")
        if Version(self.version) >= "3.4": # ASWF: we still support pre-OpenJPH 3.1.x - 3.3.x
            OpenEXRCore.requires.append("openjph::openjph")
        if Version(self.version) >= "3.5": # ASWF: we still support pre-zstd 3.1.x - 3.4.x
            OpenEXRCore.requires.append("zstd::zstdlib")
        if self.settings.os in ["Linux", "FreeBSD"]:
            OpenEXRCore.system_libs = ["m"]

        # OpenEXR::OpenEXR
        OpenEXR = self._add_component("OpenEXR")
        OpenEXR.libs = [f"OpenEXR{lib_suffix}"]
        OpenEXR.requires = [
            self._conan_comp("OpenEXRCore"), self._conan_comp("IlmThread"),
            self._conan_comp("Iex"), "imath::imath",
        ]
        if self.settings.os in ["Linux", "FreeBSD"]:
            OpenEXR.system_libs = ["m"]

        # OpenEXR::OpenEXRUtil
        OpenEXRUtil = self._add_component("OpenEXRUtil")
        OpenEXRUtil.libs = [f"OpenEXRUtil{lib_suffix}"]
        OpenEXRUtil.requires = [self._conan_comp("OpenEXR")]
        if self.settings.os in ["Linux", "FreeBSD"]:
            OpenEXRUtil.system_libs = ["m"]

        # ASWF: OpenEXR::Python — Python bindings (PyOpenEXR.so, installed to site-packages).
        # No libs or includes exposed to consumers; this component exists solely to satisfy
        # Conan's requirement that every visible direct requires() appears in package_info, and
        # to keep cpython out of the main OpenEXR::OpenEXR cmake link interface.
        # Conan rejects component requires on visible=False requirements: pybind11 never is
        # visible, cpython is when another requirement (imath's Boost.Python bindings) makes it so.
        if Version(self.version) >= "3.2":
            openexr_python = self.cpp_info.components["openexr_python"]
            openexr_python.set_property("cmake_target_name", "OpenEXR::Python")
            openexr_python.libs = []
            openexr_python.libdirs = []
            openexr_python.includedirs = []
            python_components = {"cpython": "cpython::python", "pybind11": "pybind11::pybind11"}
            openexr_python.requires = [python_components[req.ref.name]
                                       for req, _ in self.dependencies.host.items()
                                       if req.direct and req.visible and req.ref.name in python_components]

        # Add tools directory to PATH
        self.env_info.PATH.append(os.path.join(self.package_folder, "bin"))
