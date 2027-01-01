# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
#

from conan import ConanFile
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import apply_conandata_patches, copy, export_conandata_patches, get, replace_in_file, rmdir
from conan.tools.scm import Version
from conan.tools.env import Environment
import os

required_conan_version = ">=2"


class RawtoacesConan(ConanFile):
    name = "rawtoaces"
    license = "Apache-2.0"
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://github.com/AcademySoftwareFoundation/rawtoaces"
    description = "rawtoaces converts digital camera RAW files to ACES container files."
    topics = ("image", "photography", "raw")

    package_type = "application"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
    }

    def export_sources(self):
        export_conandata_patches(self)

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def requirements(self):
        # Conan environment overrides
        self.requires("ceres-solver/2.2.0")
        # 2.0.0 drops imath, boost, libraw, aces_container
        # adds OpenImageIO, nlohman_json and nanobind
        if Version(self.version) < 2:
            self.requires("imath/3.1.12")
            self.requires("boost/1.88.0")
            self.requires("libraw/0.21.4")
            self.requires("aces_container/1.0.2")
        else:
            self.requires("openimageio/3.0.7.0")
            self.requires("nlohmann_json/3.12.0")
            self.requires("cpython/[>=3.0.0]")
            self.requires("nanobind/2.11.0")
            if Version(self.version) >= "2.1":
                self.requires("lensfun/0.3.4")

    def build_requirements(self):
        # tool_requires() dependencies are not transitive, nanobind needs this
        if Version(self.version) >= 2:
            self.tool_requires("cpython/[>=3.0.0]")

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = CMakeToolchain(self)
        if Version(self.version) >= 2:
            tc.cache_variables["RTA_ENABLE_LENSFUN"] = True
            tc.cache_variables["RTA_ENABLE_EIGEN"] = True
        tc.cache_variables["RTA_BUILD_PYTHON_BINDINGS"] = True
        tc.cache_variables["RTA_PYTHON_VERSION"] = str(self.dependencies["cpython"].ref.version)
        tc.cache_variables["RTA_BUILD_TESTS"] = True
        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def build(self):
        apply_conandata_patches(self)
        if Version(self.version) >= 2:
            # The Python module goes to lib/ by default, where Python doesn't look:
            # install it to site-packages instead
            bindings = "src/cpp/bindings" if Version(self.version) >= "2.3" else "src/bindings"
            python_version = Version(self.dependencies["cpython"].ref.version)
            replace_in_file(self, os.path.join(self.source_folder, bindings, "CMakeLists.txt"),
                            "LIBRARY DESTINATION ${INSTALL_LIB_DIR}",
                            f"LIBRARY DESTINATION lib/python{python_version.major}.{python_version.minor}/site-packages")
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "rawtoaces")

        # Expose rawtoaces_core as a proper component so downstream
        # consumers (and this recipe's own test_package) can compile/link
        # against it directly; upstream's own CMake export has no
        # namespace, but we follow this project's cmake_target_name
        # convention. ceres/nlohmann_json/eigen are private implementation
        # details of rawtoaces_core (not referenced by its public headers),
        # so they are intentionally not listed here.
        core = self.cpp_info.components["rawtoaces_core"]
        core.libs = ["rawtoaces_core"]
        core.set_property("cmake_target_name", "rawtoaces::rawtoaces_core")

