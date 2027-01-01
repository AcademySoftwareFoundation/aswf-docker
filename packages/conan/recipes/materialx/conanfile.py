# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import apply_conandata_patches, copy, export_conandata_patches, get, rename, rm, rmdir, replace_in_file
from conan.tools.scm import Version
import os

required_conan_version = ">=2"

class MaterialXConan(ConanFile):
    name = "materialx"
    description = "MaterialX is an open standard for the exchange of rich material and look-development content across applications and renderers."
    license = "Apache-2.0"
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://github.com/AcademySoftwareFoundation/MaterialX"
    topics = ("vfx", "3d", "graphics", "aswf")
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "with_openimageio": [True, False],
        "build_gen_msl": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "with_openimageio": True, # ASWF: exercise dependency
        "build_gen_msl": True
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
        if self.options.with_openimageio:
            self.requires("openimageio/[>=2.5.14.0 <4]")
        # ASWF: cpython and pybind11 for the Python bindings, a module rather than a library
        # to link: not visible, so that consumers of the MaterialX libraries don't link
        # libpython and cpython's own requirements (Tk, OpenSSL, ...)
        self.requires("cpython/[>=3.0.0]", visible=False)
        # ASWF: Comment out to use vendored pybind11
        self.requires("pybind11/[>=2.0.0]", visible=False)
        if self.settings.os in ["Linux", "FreeBSD"]:
            self.requires("xorg/system")
            self.requires("opengl/system")

    def validate(self):
        check_min_cppstd(self, 17)

    def build_requirements(self):
        self.tool_requires("cmake/[>=3.26]")

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["MATERIALX_BUILD_TESTS"] = False
        tc.variables["MATERIALX_TEST_RENDER"] = False
        tc.variables["MATERIALX_BUILD_PYTHON"] = "ON"
        if self.options.with_openimageio:
          tc.variables["MATERIALX_BUILD_OIIO"] = "ON" # ASWF: tell MaterialX to build against OIIO
        tc.variables["MATERIALX_PYTHON_VERSION"] = self.dependencies["cpython"].ref.version
        tc.variables["MATERIALX_BUILD_SHARED_LIBS"] = self.options.shared
        tc.variables["MATERIALX_BUILD_GEN_MSL"] = self.options.build_gen_msl
        tc.variables["MATERIALX_INSTALL_STDLIB_PATH"] = os.path.join("share", "MaterialX", "libraries") # ASWF: otherwise end up in /usr/local
        tc.variables["MATERIALX_INSTALL_RESOURCES_PATH"] = os.path.join("share", "MaterialX", "resources") # ASWF: otherwise end  up in /usr/local
        # ASWF: the Python package goes to site-packages/MaterialX, where Python finds it
        # (from 1.39, with our cmake-libraries patch: 1.38 is moved there by package())
        tc.variables["MATERIALX_PYTHON_FOLDER_NAME"] = self._python_package_dir
        # ASWF: no "pip install" / "setup.py install" of the package into the cpython
        # package at install time (MaterialXConfig.cmake's MATERIALX_PYTHON_DIR goes too)
        tc.variables["MATERIALX_INSTALL_PYTHON"] = False
        tc.variables["MATERIALX_BUILD_USE_CCACHE"] = False
        tc.generate()

        tc = CMakeDeps(self)
        tc.generate()

    @property
    def _python_package_dir(self):
        # ASWF: site-packages/MaterialX, relative to the package folder
        version = Version(self.dependencies["cpython"].ref.version)
        return os.path.join("lib", f"python{version.major}.{version.minor}", "site-packages", "MaterialX")

    def _patch_sources(self):
        apply_conandata_patches(self) # ASWF: we have external patches
        replace_in_file(self, os.path.join(self.source_folder, "CMakeLists.txt"),
                        "set(CMAKE_CXX_STANDARD",
                        "# set(CMAKE_CXX_STANDARD")
        replace_in_file(self, os.path.join(self.source_folder, "CMakeLists.txt"),
                        "set(CMAKE_POSITION_INDEPENDENT_CODE",
                        "# set(CMAKE_POSITION_INDEPENDENT_CODE")

    def build(self):

        self._patch_sources() # ASWF: don't forget to patch sources
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        copy(self, "LICENSE", self.source_folder, os.path.join(self.package_folder, "licenses"))
        cmake = CMake(self)
        cmake.install()

        # rmdir(self, os.path.join(self.package_folder, "resources")) # ASWF: keep resources
        # rmdir(self, os.path.join(self.package_folder, "libraries")) # ASWF: keep libraries
        # rmdir(self, os.path.join(self.package_folder, "lib", "cmake")) # ASWF: keep cmake files
        rm(self, "README.md", self.package_folder)
        rm(self, "CHANGELOG.md", self.package_folder)
        rm(self, "THIRD-PARTY.md", self.package_folder)
        rm(self, "LICENSE", self.package_folder)
        rm(self, "*.la", os.path.join(self.package_folder, "lib"))
        rm(self, "*.pdb", os.path.join(self.package_folder, "lib"))
        rm(self, "*.pdb", os.path.join(self.package_folder, "bin"))
        if Version(self.version) < "1.39":
            # ASWF: 1.38 installs its Python package to python/MaterialX, hard-coded: move
            # it to site-packages (see generate()), laid out as our 1.39 patches do: the
            # scripts in _scripts, its copy of the data libraries in libraries, where
            # getDefaultDataLibraryFolders() looks
            python_dir = os.path.join(self.package_folder, "python")
            package_dir = os.path.join(self.package_folder, self._python_package_dir)
            os.makedirs(os.path.dirname(package_dir), exist_ok=True)
            rename(self, os.path.join(python_dir, "MaterialX"), package_dir)
            rename(self, os.path.join(python_dir, "Scripts"), os.path.join(package_dir, "_scripts"))
            rm(self, "README.md", os.path.join(package_dir, "_scripts"))
            rename(self, os.path.join(package_dir, "share", "MaterialX", "libraries"), os.path.join(package_dir, "libraries"))
            rmdir(self, os.path.join(package_dir, "share"))
            rmdir(self, python_dir)

    def _add_component(self, name):
        # ASWF: Conan doesn't derive component target names from the root
        # cmake_file_name/cmake_target_name (see CMakeDeps' get_component_alias()),
        # so each component needs its own explicit override to get the
        # MaterialX:: namespace matching upstream's real project() name,
        # instead of Conan's default materialx:: (from the Conan package name).
        component = self.cpp_info.components[name]
        component.set_property("cmake_target_name", f"MaterialX::{name}")
        return component

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "MaterialX")
        # ASWF: cpython and pybind11 are not visible, see requirements()
        # self.cpp_info.requires.append("cpython::cpython")
        # You can try uncommenting the following to use vendored pybind11
        # instead of Conan dependency
        # self.cpp_info.requires.append("pybind11::pybind11")
        #self.env_info.PYTHONPATH.append(os.path.join(self.package_folder, "python"))

        if self.settings.os in ["Linux", "FreeBSD"]:
            self.cpp_info.system_libs.append("m")
            self.cpp_info.system_libs.append("dl")

        self._add_component("MaterialXCore").libs = ["MaterialXCore"]

        materialx_format = self._add_component("MaterialXFormat")
        materialx_format.libs = ["MaterialXFormat"]
        materialx_format.requires = ["MaterialXCore"]

        materialx_gen_glsl = self._add_component("MaterialXGenGlsl")
        materialx_gen_glsl.libs = ["MaterialXGenGlsl"]
        materialx_gen_glsl.requires = ["MaterialXCore", "MaterialXGenShader"]

        materialx_gen_mdl = self._add_component("MaterialXGenMdl")
        materialx_gen_mdl.libs = ["MaterialXGenMdl"]
        materialx_gen_mdl.requires = ["MaterialXCore", "MaterialXGenShader"]

        if self.options.build_gen_msl:
            materialx_gen_msl = self._add_component("MaterialXGenMsl")
            materialx_gen_msl.libs = ["MaterialXGenMsl"]
            materialx_gen_msl.requires = ["MaterialXCore", "MaterialXGenShader"]

        materialx_gen_osl = self._add_component("MaterialXGenOsl")
        materialx_gen_osl.libs = ["MaterialXGenOsl"]
        materialx_gen_osl.requires = ["MaterialXCore", "MaterialXGenShader"]

        materialx_gen_shader = self._add_component("MaterialXGenShader")
        materialx_gen_shader.libs = ["MaterialXGenShader"]
        materialx_gen_shader.requires = ["MaterialXCore", "MaterialXFormat"]

        materialx_render = self._add_component("MaterialXRender")
        materialx_render.libs = ["MaterialXRender"]
        materialx_render.requires = ["MaterialXGenShader"]
        if self.options.with_openimageio:
            materialx_render.requires.append("openimageio::openimageio")
            materialx_render.defines.append("MATERIALX_BUILD_OIIO")

        materialx_render_glsl = self._add_component("MaterialXRenderGlsl")
        materialx_render_glsl.libs = ["MaterialXRenderGlsl"]
        materialx_render_glsl.requires = ["MaterialXRenderHw", "MaterialXGenGlsl"]
        if self.settings.os in ["Linux", "FreeBSD"]:
            materialx_render_glsl.requires.append("opengl::opengl")
        elif self.settings.os in ["Macos", "iOS"]:
            self.cpp_info.frameworks.extend(["Foundation", "Cocoa", "OpenGL"])
            if self.settings.os == "Macos":
                self.cpp_info.includedirs.extend(["include/compat/osx"])
            else:
                self.cpp_info.includedirs.extend(["include/compat/ios"])
        elif self.settings.os == "Windows":
            self.cpp_info.system_libs.append("opengl32")

        materialx_render_hw = self._add_component("MaterialXRenderHw")
        materialx_render_hw.libs = ["MaterialXRenderHw"]
        materialx_render_hw.requires = ["MaterialXRender"]
        if self.settings.os in ["Linux", "FreeBSD"]:
            materialx_render_hw.requires.append("xorg::xorg")
        elif self.settings.os in ["Macos", "iOS"]:
            self.cpp_info.frameworks.extend(["Foundation", "Cocoa", "AppKit", "Metal"])
            if self.settings.os == "Macos":
                self.cpp_info.includedirs.extend(["include/compat/osx"])
            else:
                self.cpp_info.includedirs.extend(["include/compat/ios"])

        materialx_render_osl = self._add_component("MaterialXRenderOsl")
        materialx_render_osl.libs = ["MaterialXRenderOsl"]
        materialx_render_osl.requires = ["MaterialXRender"]

        # ASWF: cpython isn't visible (see requirements()), unless another requirement makes
        # it so (Boost, through OpenImageIO or OpenVDB): Conan then wants a component
        # to require it, which only needs cpython's headers (like OpenEXR::Python)
        python_visible = any(req.direct and req.visible and req.ref.name == "cpython"
                             for req, _ in self.dependencies.host.items())
        if python_visible:
            self._add_component("python").requires = ["cpython::python"]

        if self.options.build_gen_msl and self.settings.os == "Macos":
            materialx_render_msl = self._add_component("MaterialXRenderMsl")
            materialx_render_msl.libs = ["MaterialXRenderMsl"]
            materialx_render_msl.requires = ["MaterialXRenderHw", "MaterialXGenMsl"]
            self.cpp_info.frameworks.extend(["CoreFoundation", "OpenGL", "AppKit", "Metal", "MetalPerformanceShaders"])
            if self.settings.os == "Macos":
                self.cpp_info.includedirs.extend(["include/compat/osx"])
            else:
                self.cpp_info.includedirs.extend(["include/compat/ios"])
