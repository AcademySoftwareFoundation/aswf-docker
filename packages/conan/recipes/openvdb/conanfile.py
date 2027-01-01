# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

import os
import re

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.env import VirtualBuildEnv
# ASWF: apply_conandata_patches/export_conandata_patches for our own CMake package config patches
from conan.tools.files import apply_conandata_patches, copy, export_conandata_patches, get, rm, replace_in_file
from conan.tools.microsoft import is_msvc
from conan.tools.scm import Version

required_conan_version = ">=1.53.0"


class OpenVDBConan(ConanFile):
    name = "openvdb"
    description = (
        "OpenVDB is an open source C++ library comprising a novel hierarchical data"
        "structure and a large suite of tools for the efficient storage and "
        "manipulation of sparse volumetric data discretized on three-dimensional grids."
    )
    # The license is defined in the config_options as it depends on the package version.
    # (openvdb < 12 is MPL-2.0 licensed, openvdb >= 12 is Apache-2 licensed.)
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://github.com/AcademySoftwareFoundation/openvdb"
    topics = ("voxel", "voxelizer", "volume-rendering", "fx", "vdb")

    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "build_ax": [True, False],
        "build_binaries": [True, False], # ASWF: build binaries to exercise additional dependencies
        "build_nanovdb": [True, False], # ASWF: build NanoVDB to exercise additional dependencies
        "build_python_module": [True, False], # ASWF: build the Python module to exercise additional dependencies
        "build_tests": [True, False], # ASWF: build tests to exercise additional dependencies
        "simd": [None, "SSE42", "AVX"],
        "use_colored_output": [True, False],
        "use_delayed_loading": [True, False],
        "use_explicit_instantiation": [True, False],
        "use_imath_half": [True, False],
        "with_blosc": [True, False],
        # Deprecated because EXR is only used when building executables, which the recipe does not support
        "with_exr": ["deprecated", True, False],
        "with_log4cplus": [True, False],
        "with_zlib": [True, False],
        "with_zstd": [True, False], # ASWF: Zstd compression support, new in 14.0.0
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "build_ax": True, # ASWF: OpenVDB
        "build_binaries": True, # ASWF: build binaries to exercise additional dependencies
        "build_nanovdb": True, # ASWF: nanovdb should be packaged separately in CCI - exercise it here
        # ASWF: default False -- OpenVDB's top-level CMakeLists.txt (>=12.1.0) calls
        # find_package(Python...) before add_subdirectory(openvdb/openvdb), which
        # triggers Boost's own find_dependency(Python3) (for Boost::python) a second
        # time with different COMPONENTS. The two resolutions land in different CMake
        # directory scopes, and the deferred property-setting for cpython's internal
        # "_hidden" interface target (registered by the first, premature pass) ends up
        # unable to see the lowercase expat::expat target created by the second pass
        # inside that subdirectory, failing CMake's Generate step.
        "build_python_module": False,
        "build_tests": True, # ASWF: build tests to exercise additional dependencies
        "simd": None,
        "use_colored_output": False,
        "use_delayed_loading": True, # ASWF: compatibility with Cycles / Hydra
        "use_explicit_instantiation": False,
        "use_imath_half": True,
        "with_blosc": True,
        "with_exr": "deprecated",
        "with_log4cplus": True,  # Disabled by default because it is not compatible with C++17 ASWF: version 2 is compatible
        "with_zlib": True,
        "with_zstd": True, # ASWF: upstream's USE_ZSTD default (14.0.0)
    }
    options_description = {
        "build_ax": "Build the OpenVDB AX library.",
        "build_binaries": "Build the OpenVDB standalone utilities.", # ASWF
        "build_nanovdb": "Build the NanoVDB library.", # ASWF
        "build_python_module": "Build the OpenVDB Python module.", # ASWF
        "simd": (
            "Choose whether to enable SIMD compiler flags or not. "
            "Although not required, it is strongly recommended to enable SIMD. AVX implies SSE42."
        ),
        "use_colored_output": "Always produce ANSI-colored output (GNU/Clang only).",
        "use_delayed_loading": "Build the core OpenVDB library with delayed-loading.",
        "use_explicit_instantiation": (
            "Use explicit instantiation for all supported classes and methods against a pre-defined "
            "list of OpenVDB trees. This makes the core library larger and slower to compile, but speeds up "
            "the compilation of all dependent code by bypassing the expensive template instantiation. "
            "Disabled by default in ConanCenter to avoid excessive memory usage during compilation."
        ),
        "use_imath_half": (
            "Use the definition of half-precision floating point types from the Imath library. "
            "If False, the embedded definition provided by OpenVDB is used. "
            "You may set this to on to force Imath half to be used if you know it to be required."
        ),
        "with_blosc": "Use Blosc for improved disk compression. Recommended.",
        "with_log4cplus": "Use log4cplus for improved OpenVDB Logging.",
        "with_zlib": "Use ZLib for disk serialization compression. ZLib can only be disabled if Blosc is also disabled.",
        "with_zstd": "Use Zstd for disk serialization compression (14.0.0 or newer).", # ASWF
    }

    # ASWF: export our own CMake-package-config patches (see conandata.yml)
    def export_sources(self):
        export_conandata_patches(self)

    @property
    def _min_cppstd(self):
        return 17

    @property
    def _compilers_min_version(self):
        # ASWF: 14.0.0 raised its minimum compilers (doc/dependencies.txt)
        if Version(self.version) >= "14.0.0":
            return {
                "msvc": "193.6",
                "gcc": "11.2.1",
                "clang": "5.0",
                "apple-clang": "12.0",
                "intel-cc": "19",
            }
        # https://github.com/AcademySoftwareFoundation/openvdb/blob/v10.0.1/doc/dependencies.txt#L56-L84
        return {
            "msvc": "192.8",
            "Visual Studio": "16",
            "gcc": "9.3.1",
            "clang": "5.0",
            "apple-clang": "12.0",
            "intel-cc": "19",
        }

    def config_options(self):
        # Setting license conditionally as OpenVDB 12.0.0 switched from MPL 2 to Apache 2.
        self.license = "Apache-2.0" if Version(self.version) >= "12.0" else "MPL-2.0"

        if self.settings.os == "Windows":
            del self.options.fPIC
        if is_msvc(self):
            # Supported by GCC and Clang only
            del self.options.use_colored_output

        # ASWF: support to build with clang/llvm 16 or newer only in 12.1.0 or newer
        if Version(self.version) < "12.1.0":
            self.options.build_ax = False

        # ASWF: remove options which no longer have any effect, so they don't
        # change the package_id. 13.2 removed OPENVDB_USE_DELAYED_LOADING (and
        # the delayed-loading API); 14.0.0 vendors its own Blosc (USE_BLOSC is
        # ignored) and dropped log4cplus (USE_LOG4CPLUS is ignored).
        if Version(self.version) >= "13.2.0":
            del self.options.use_delayed_loading
        if Version(self.version) >= "14.0.0":
            del self.options.with_blosc
            del self.options.with_log4cplus
        else:
            del self.options.with_zstd  # ASWF: Zstd support is new in 14.0.0

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def package_id(self):
        # with_exr is deprecated and has no effect
        del self.info.options.with_exr

    def requirements(self):
        # https://github.com/AcademySoftwareFoundation/openvdb/blob/v10.0.1/doc/dependencies.txt#L36-L84
        if Version(self.version) < "13.2.0":  # ASWF: 13.2 removed the Boost dependency
            self.requires("boost/1.84.0", transitive_headers=True)
        self.requires("onetbb/[>=2021.10.0 <2024]", transitive_headers=True, transitive_libs=True)
        if self.options.use_imath_half:
            # ASWF: 14.0.0 requires Imath 3.2
            imath_range = "[>=3.2 <4]" if Version(self.version) >= "14.0.0" else "[>=3.1.9 <4]"
            self.requires(f"imath/{imath_range}", transitive_headers=True, transitive_libs=True)
        if self.options.with_zlib:
            self.requires("zlib/[>=1.2.11 <2]")
        if self.options.get_safe("with_blosc"):  # ASWF: option removed for 14.0.0, which vendors Blosc
            self.requires("c-blosc/1.21.5")
        if self.options.get_safe("with_log4cplus"):  # ASWF: option removed for 14.0.0, which dropped log4cplus
            # log4cplus 2.x is not supported
            self.requires("log4cplus/1.2.2", transitive_headers=True, transitive_libs=True) # ASWF: without transitive_libs clients don't link
        if self.options.get_safe("with_zstd"):
            # ASWF: 14.0.0 can compress with Zstd (a private dependency, minimum 1.5.2)
            self.requires("zstd/[>=1.5.2 <2]")
        if self.options.build_ax:
            # ASWF: AX links the shared LLVM library, and its public headers include LLVM's
            self.requires(self.conf.get("user.aswf:openvdb_clang_ref", check_type=str), transitive_headers=True, transitive_libs=True)
        # ASWF: glfw, gtest, cpython and pybind11 are only for OpenVDB's own binaries, unit
        # tests and Python module, none of them in the OpenVDB libraries: not visible, so
        # that consumers of the libraries don't link GL, X11, gtest, libpython and
        # cpython's own requirements (Tk, OpenSSL, ...)
        if self.options.build_binaries:
            self.requires("glfw/3.4", visible=False) # ASWF: build binaries to exercise additional dependencies
        if self.options.build_tests:
            self.requires("gtest/1.17.0", visible=False) # ASWF: build tests to exercise additional dependencies
        if self.options.build_python_module: # ASWF: build Python bindings to exercise additional dependencies
            self.requires("cpython/[>=3.0.0]", visible=False)
            if Version(self.version) < "12.1.0":
                self.requires("pybind11/[>=2.0.0]", visible=False) # ASWF: Python bindings use pybind11 before 12.1.0
            else:
                # ASWF: 12.1.0+ uses nanobind. Unlike OIIO/rawtoaces, OpenVDB's own CMake does a
                # plain find_package(nanobind CONFIG) rather than shelling out to
                # `python -m nanobind --cmake_dir`, so we point CMake straight at nanobind's
                # package via nanobind_DIR in generate() instead. Its Conan package has
                # cmake_find_mode="none" (no generated target), so mark it invisible like
                # OpenEXR does for its own pybind11/cpython Python-binding deps.
                self.requires("nanobind/[>=2.8.0 <3.10]", visible=False)

    def _check_compiler_version(self):
        compiler = str(self.settings.compiler)
        minimum_version = self._compilers_min_version.get(compiler, False)
        if minimum_version and Version(self.settings.compiler.version) < minimum_version:
            raise ConanInvalidConfiguration(
                f"{self.name} requires a {compiler} version greater than {minimum_version}"
            )

    def validate(self):
        if self.settings.compiler.get_safe("cppstd"):
            check_min_cppstd(self, self._min_cppstd)
        if self.settings.arch not in ("x86", "x86_64"):
            if self.options.simd:
                raise ConanInvalidConfiguration("Only intel architectures support SSE4 or AVX.")
        self._check_compiler_version()
        if self.options.with_exr != "deprecated":
            self.output.warning("with_exr option is deprecated, do not use anymore.")

    @property
    def _settings_build(self):
        return getattr(self, "settings_build", self.settings)

    def build_requirements(self):
        # self.tool_requires("cmake/[>=3.20]")  # ASWF: 14.0.0 requires CMake 3.24
        self.tool_requires("cmake/[>=3.24]" if Version(self.version) >= "14.0.0" else "cmake/[>=3.20]")
        if self.options.build_ax:
            if self._settings_build.os == "Windows":
                self.tool_requires("winflexbison/2.5.25")
            else:
                self.tool_requires("bison/3.8.2")
                self.tool_requires("flex/2.6.4")

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        env = VirtualBuildEnv(self)
        env.generate()

        tc = CMakeToolchain(self)
        if Version(self.version) < "13.2.0":  # ASWF: no Boost dependency from 13.2
            tc.variables["Boost_USE_STATIC_LIBS"] = not self.dependencies["boost"].options.shared
        tc.variables["OPENVDB_BUILD_AX"] = self.options.build_ax
        tc.variables["OPENVDB_BUILD_BINARIES"] = self.options.build_binaries # ASWF
        tc.variables["OPENVDB_BUILD_UNITTESTS"] = self.options.build_tests # ASWF
        tc.variables["OPENVDB_BUILD_CORE"] = True
        tc.variables["OPENVDB_BUILD_DOCS"] = False
        tc.variables["OPENVDB_BUILD_HOUDINI_ABITESTS"] = False
        tc.variables["OPENVDB_BUILD_HOUDINI_PLUGIN"] = False
        tc.variables["OPENVDB_BUILD_MAYA_PLUGIN"] = False
        tc.variables["OPENVDB_BUILD_NANOVDB"] = self.options.build_nanovdb # ASWF: nanovdb should be packaged separately in CCI - exercise it here
        tc.variables["OPENVDB_BUILD_PYTHON_MODULE"] = self.options.build_python_module # ASWF
        tc.variables["OPENVDB_CORE_SHARED"] = self.options.shared
        tc.variables["OPENVDB_CORE_STATIC"] = not self.options.shared
        tc.variables["OPENVDB_CXX_STRICT"] = False
        tc.variables["OPENVDB_DISABLE_BOOST_IMPLICIT_LINKING"] = True
        tc.variables["OPENVDB_ENABLE_RPATH"] = True
        tc.variables["OPENVDB_ENABLE_UNINSTALL"] = False
        tc.variables["OPENVDB_FUTURE_DEPRECATION"] = True
        tc.variables["OPENVDB_INSTALL_CMAKE_MODULES"] = False
        tc.variables["OPENVDB_SIMD"] = self.options.simd
        tc.variables["OPENVDB_USE_DELAYED_LOADING"] = self.options.get_safe("use_delayed_loading", False)
        # ASWF: mirrors OPENVDB_BUILD_AX. USE_AX only matters to other subsystems built in
        # this same configure (it's also the default for OPENVDB_PYTHON_USE_AX, which exposes
        # AX wrapping in the Python module) -- it does not gate add_subdirectory(openvdb_ax),
        # so this cannot build anything AX doesn't already build via build_ax.
        tc.variables["USE_AX"] = self.options.build_ax
        tc.variables["USE_BLOSC"] = self.options.get_safe("with_blosc", False)  # ASWF: ignored by 14.0.0, which vendors Blosc
        tc.variables["USE_COLORED_OUTPUT"] = self.options.get_safe("use_colored_output", False)
        tc.variables["USE_EXPLICIT_INSTANTIATION"] = self.options.get_safe("use_explicit_instantiation", False)
        tc.variables["USE_EXR"] = False
        tc.variables["USE_HOUDINI"] = False
        tc.variables["USE_IMATH_HALF"] = self.options.get_safe("use_imath_half", False)
        tc.variables["USE_LOG4CPLUS"] = self.options.get_safe("with_log4cplus", False)  # ASWF: ignored by 14.0.0
        tc.variables["USE_MAYA"] = False
        tc.variables["USE_NANOVDB"] = self.options.build_nanovdb # ASWF: mirrors OPENVDB_BUILD_NANOVDB, see USE_AX above
        tc.variables["USE_PKGCONFIG"] = False
        tc.variables["USE_PNG"] = False
        tc.variables["USE_STATIC_DEPENDENCIES"] = False
        tc.variables["USE_TBB"] = True # Only affects the nanovdb component
        tc.variables["USE_ZLIB"] = self.options.with_zlib
        if Version(self.version) >= "14.0.0":
            tc.variables["USE_ZSTD"] = self.options.with_zstd  # ASWF: new in 14.0.0
        if self.options.build_python_module and Version(self.version) >= "12.1.0":
            # ASWF: point CMake's find_package(nanobind CONFIG) straight at the nanobind
            # Conan package's own vendored nanobind-config.cmake (no generated CMakeDeps
            # target to rely on, see requirements() above).
            tc.variables["nanobind_DIR"] = self.dependencies["nanobind"].cpp_info.builddirs[0]
        tc.generate()

        tc = CMakeDeps(self)
        tc.set_property("c-blosc", "cmake_file_name", "Blosc")
        tc.set_property("c-blosc", "cmake_target_name", "Blosc::blosc")
        tc.set_property("openexr", "cmake_file_name", "IlmBase")
        tc.set_property("openexr::ilmbase_half", "cmake_target_name", "IlmBase::Half")
        tc.set_property("log4cplus", "cmake_target_name", "Log4cplus::log4cplus")
        # ASWF: _patch_sources() removes 14.0.0's FindZstd.cmake, whose
        # find_package(Zstd) the build calls, expecting a Zstd::zstd target
        tc.set_property("zstd", "cmake_file_name", "Zstd")
        tc.set_property("zstd", "cmake_target_name", "Zstd::zstd")
        # ASWF: use LLVM's own LLVMConfig.cmake. The one Conan generates lacks variables which AX's
        # CMakeLists.txt reads, e.g. LLVM_DEFINITIONS and LLVM_ENABLE_ASSERTIONS.
        tc.set_property("clang", "cmake_find_mode", "none")
        tc.generate()

    def _patch_sources(self):
        apply_conandata_patches(self)  # ASWF: applies our own CMake package config patches
        # Remove FindXXX files from OpenVDB. Let Conan do the job
        rm(self, "Find*.cmake", os.path.join(self.source_folder, "cmake"), recursive=True)
        # Relax version checks in find_package(),
        # since the config/module files produced by CMakeDeps do not support gt major version checks
        cmakelists = self.source_path.joinpath("openvdb", "openvdb", "CMakeLists.txt")
        cmakelists.write_text(re.sub(r"\$\{MINIMUM_\S+_VERSION}", "", cmakelists.read_text()))
        replace_in_file(self, os.path.join(self.source_folder, "openvdb", "openvdb", "CMakeLists.txt"),
                        "OPENVDB_FUTURE_DEPRECATION", "FALSE")
        if Version(self.version) >= "14.0.0":
            # ASWF: 14.0.0's NanoVDB installs cmake/FindTBB.cmake next to its
            # NanoVDBConfig.cmake, regardless of OPENVDB_INSTALL_CMAKE_MODULES,
            # but it was removed above. Without it, the installed NanoVDBConfig's
            # find_package(TBB) uses onetbb's own TBBConfig.cmake, as the
            # installed OpenVDBConfig does. Reported upstream:
            # https://github.com/AcademySoftwareFoundation/openvdb/issues/2448
            replace_in_file(self, os.path.join(self.source_folder, "nanovdb", "nanovdb", "CMakeLists.txt"),
                            "list(APPEND NANOVDB_CMAKE_FILES ${CMAKE_CURRENT_LIST_DIR}/../../cmake/FindTBB.cmake)",
                            "")

    def build(self):
        self._patch_sources()
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", dst=os.path.join(self.package_folder, "licenses"), src=self.source_folder)
        cmake = CMake(self)
        cmake.install()

        # ASWF: libopenvdb_ax.a gets built even in shared lib mode. Only remove
        # OpenVDB's own static libraries: 14.0.0's NanoVDB installs a static
        # libnanovdb_blosc.a, which its interface target links even in shared
        # builds.
        if self.options.shared:
            rm(self, "libopenvdb*.a", os.path.join(self.package_folder, "lib"))

    @property
    def _public_defines(self):
        defines = []
        if self.options.shared:
            defines.append("OPENVDB_DLL")
        else:
            defines.append("OPENVDB_STATICLIB")
        if self.settings.os == "Windows":
            defines.append("_WIN32")
            defines.append("NOMINMAX")
        if self.options.get_safe("with_log4cplus"):  # ASWF: option removed for 14.0.0
            defines.append("OPENVDB_USE_LOG4CPLUS")
        return defines

    def package_info(self):
        self.cpp_info.set_property("cmake_find_mode", "both")
        self.cpp_info.set_property("cmake_file_name", "OpenVDB")
        # self.cpp_info.set_property("cmake_target_name", "OpenVDB::openvdb")
        # ASWF: this target has every component, AX included, which links LLVM. With the same name
        # as the core library's target below, everything using OpenVDB::openvdb linked LLVM too.
        self.cpp_info.set_property("cmake_target_name", "OpenVDB::openvdb_all_do_not_use")

        # TODO: back to global scope in conan v2 once cmake_find_package_* generators removed
        main_component = self.cpp_info.components["openvdb-core"]
        lib_prefix = "lib" if is_msvc(self) and not self.options.shared else ""
        main_component.libs = [lib_prefix + "openvdb"]
        main_component.defines = self._public_defines
        if self.settings.os in ("Linux", "FreeBSD"):
            main_component.system_libs = ["pthread"]

        main_component.requires = [
            # "boost::iostreams",  # ASWF: added below, only before 13.2
            # "boost::system", # ASWF: has been header only since 1.69.0, stub is gone in 1.89.0
            "onetbb::libtbb",
        ]
        # ASWF: 13.2 removed the Boost dependency. Test the version, as in
        # requirements(): self.dependencies also has the build requirements'
        # dependencies, which can include Boost.
        if Version(self.version) < "13.2.0":
            main_component.requires.append("boost::iostreams")
            if Version(self.dependencies["boost"].ref.version) < "1.89.0":
                main_component.requires.append("boost::system")
            if self.settings.os == "Windows":
                main_component.requires.append("boost::disable_autolinking")
        if self.options.with_zlib:
            main_component.requires.append("zlib::zlib")
        if self.options.get_safe("with_blosc"):  # ASWF: option removed for 14.0.0
            main_component.requires.append("c-blosc::c-blosc")
        if self.options.get_safe("with_log4cplus"):  # ASWF: option removed for 14.0.0
            main_component.requires.append("log4cplus::log4cplus")
        if self.options.get_safe("with_zstd"):  # ASWF: new in 14.0.0
            main_component.requires.append("zstd::zstdlib")
        if self.options.use_imath_half:
            main_component.requires.append("imath::imath")
        # ASWF: glfw and gtest are not visible, see requirements()
        # if self.options.build_binaries:
        #     main_component.requires.append("glfw::glfw")
        # if self.options.build_tests:
        #     main_component.requires.append("gtest::gtest")

        main_component.set_property("cmake_target_name", "OpenVDB::openvdb")

        # ASWF: expose the libraries/module produced by the optional build_ax,
        # build_nanovdb and build_python_module options as their own components,
        # matching the namespacing upstream's own cmake/FindOpenVDB.cmake documents
        # (OpenVDB::openvdb_ax, OpenVDB::nanovdb) for non-Conan consumers.
        if self.options.build_ax:
            ax_component = self.cpp_info.components["openvdb-ax"]
            ax_component.set_property("cmake_target_name", "OpenVDB::openvdb_ax")
            ax_component.libs = ["openvdb_ax"]
            ax_component.requires = ["openvdb-core", "clang::clang"]

        if self.options.build_nanovdb:
            nanovdb_component = self.cpp_info.components["nanovdb"]
            nanovdb_component.set_property("cmake_target_name", "OpenVDB::nanovdb")
            # nanovdb is an INTERFACE (header-only) CMake target, so there are no libs to list.
            nanovdb_component.requires = ["onetbb::libtbb"]
            if self.options.get_safe("with_blosc"):
                nanovdb_component.requires.append("c-blosc::c-blosc")
            if Version(self.version) >= "14.0.0":
                # ASWF: 14.0.0's NanoVDB links its own static copy of Blosc
                # (NANOVDB_USE_BLOSC, on by default) into its interface target
                nanovdb_component.libs = ["nanovdb_blosc"]
                nanovdb_component.defines = ["NANOVDB_USE_BLOSC"]
            if self.options.with_zlib:
                nanovdb_component.requires.append("zlib::zlib")

        if self.options.build_python_module:
            python_component = self.cpp_info.components["python"]
            # ASWF: the Python module is a loadable extension, not something C++ code
            # links against -- no .libs, just model its runtime deps and where it lands.
            python_component.set_property("cmake_target_name", "OpenVDB::openvdb_python")
            # python_component.requires = ["openvdb-core", "cpython::cpython"]
            # ASWF: cpython and pybind11 are not visible, see requirements(). cpython is
            # visible to us when Boost (before 13.2) makes it so: Conan then wants a
            # component to require it, and a module only needs cpython's headers, not
            # libpython and cpython's own requirements (like OpenEXR::Python).
            python_component.requires = ["openvdb-core"]
            if any(req.direct and req.visible and req.ref.name == "cpython"
                   for req, _ in self.dependencies.host.items()):
                python_component.requires.append("cpython::python")
            if self.options.build_ax:
                python_component.requires.append("openvdb-ax")
            # if Version(self.version) < "12.1.0":
            #     python_component.requires.append("pybind11::pybind11")
            py_version = str(self.dependencies["cpython"].ref.version)
            major_minor = ".".join(py_version.split(".")[:2])
            site_pkg_dir = os.path.join("lib", f"python{major_minor}", "site-packages")
            python_component.bindirs = []
            python_component.libdirs = [site_pkg_dir]
            self.runenv_info.prepend_path("PYTHONPATH", os.path.join(self.package_folder, site_pkg_dir))
