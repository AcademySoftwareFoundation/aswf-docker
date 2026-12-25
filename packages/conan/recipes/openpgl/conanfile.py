# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get
import os

required_conan_version = ">=2.0"


class OpenPGLConan(ConanFile):
    name = "openpgl"
    description = "Open Path Guiding Library: path guiding for CPU-based Monte Carlo renderers"
    license = "Apache-2.0"
    url = "https://github.com/AcademySoftwareFoundation/aswf-docker"
    homepage = "https://github.com/OpenPathGuidingLibrary/openpgl"
    topics = ("path-guiding", "rendering", "ray-tracing", "monte-carlo")
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        # Experimental features, on by default to build as much of OpenPGL as possible.
        # The image space guiding buffer adds API (ImageSpaceGuidingBuffer) and needs
        # OpenImageDenoise. The radiance caches change existing API: they add members
        # to PGLSampleData, so a different ABI from a default OpenPGL build.
        "with_image_space_guiding_buffer": [True, False],
        "with_radiance_caches": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "with_image_space_guiding_buffer": True,
        "with_radiance_caches": True,
    }
    implements = ["auto_shared_fpic"]

    def layout(self):
        cmake_layout(self, src_folder="src")

    def requirements(self):
        # Only used internally (not in the public headers). Supports TBB 2020 and
        # oneTBB 2021+ (TBB_INTERFACE_VERSION checks). Version set per year by the profile.
        self.requires("onetbb/2021.12.0")
        if self.options.with_image_space_guiding_buffer:
            # 2.2.0 or later (OpenPGL's find_package()). Version set per year by the profile.
            self.requires("openimagedenoise/2.3.3")

    def validate(self):
        check_min_cppstd(self, 11)

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.cache_variables["OPENPGL_BUILD_STATIC"] = not self.options.shared
        tc.cache_variables["OPENPGL_BUILD_TOOLS"] = False
        tc.cache_variables["OPENPGL_EF_IMAGE_SPACE_GUIDING_BUFFER"] = bool(self.options.with_image_space_guiding_buffer)
        tc.cache_variables["OPENPGL_EF_RADIANCE_CACHES"] = bool(self.options.with_radiance_caches)
        # OpenPGL's CMake defaults for the rest: no direction or radiance compression (they
        # change data representations, not features), no AVX-512
        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE.txt", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        # Licenses of the code OpenPGL bundles (from Embree, oneTBB, ISPC, OIDN)
        copy(self, "third-party-programs*.txt", src=self.source_folder, dst=os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "openpgl")
        self.cpp_info.set_property("cmake_target_name", "openpgl::openpgl")
        self.cpp_info.libs = ["openpgl"]
        self.cpp_info.requires = ["onetbb::libtbb"]
        if self.options.with_image_space_guiding_buffer:
            self.cpp_info.requires.append("openimagedenoise::openimagedenoise")
        if self.settings.os in ["Linux", "FreeBSD"]:
            self.cpp_info.system_libs = ["m", "pthread", "dl"]
