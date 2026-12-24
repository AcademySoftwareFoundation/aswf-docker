# SPDX-License-Identifier: Apache-2.0
# Copyright 2023 The Foundry Visionmongers Ltd

import os
import sys
import platform

from conan import ConanFile
from conan.tools.env import Environment
from conan.tools.scm import Version
from conan.errors import ConanException
from conan.tools.files import copy, get, export_conandata_patches, apply_conandata_patches


class PySide6Conan(ConanFile):
    name = "pyside"
    license = "LGPL-3.0"
    author = "The Qt Company"
    url = "git://code.qt.io/pyside/pyside-setup.git"
    description = "PySide6 is the official Python module from the 'Qt for Python project', which provides access to the complete Qt 6+ framework"
    settings = "os", "compiler", "build_type", "arch"
    options = {
        "shared": [True],
        "python_version": [os.environ["ASWF_PYTHON_MAJOR_MINOR_VERSION"]],
    }
    # revision_mode = 'scm'
    package_originator = "External"
    package_exportable = True

    default_options = {
        "shared": True,
        "python_version": os.environ["ASWF_PYTHON_MAJOR_MINOR_VERSION"],
    }
    no_copy_source = True
    short_paths = True

    executables = [
        "shiboken",
        "lupdate",
    ]

    @property
    def _useOpenGLBackend(self):
        return self.options.GLBackend == "OpenGL"

    def requirements(self):
        # Conan profile provides real versions
        self.requires("cpython/[>=3.0.0]")
        self.requires("qt/[>=5.0.0]")
        self.requires("md4c/[>=0.0.0]")
        self.requires("freetype/[>=2.0.0]")
        self.requires("libjpeg-turbo/[>=1.0.0]")
        self.requires("libiconv/[>=1.0.0]")
        self.requires("harfbuzz/8.3.0")

    def build_requirements(self):
        self.tool_requires("ninja/[>=1.0.0]")

        # Assume already installed
        # if self.settings.os == "Linux":
        #    self.build_requires("patchelf")

        # Windows needs separate shiboken package built in release mode due to a stack overflow
        # when running shiboken built in Debug from source (also related to libclang)
        if self.settings.os == "Windows":
            self.tool_requires(f"pyside-shiboken/{self.version}")

        if Version(self.version) < "6.0":
            self.tool_requires("cpython/[>=3.0.0]")
            self.tool_requires("qt/[>=5.0.0]")
        # Only the shiboken generator links libclang, the Qt bindings don't. In
        # requirements(), packages which only use the bindings would get clang as
        # a dependency too: OpenUSD's would conflict with OSL's clang version.
        # By default Conan doesn't rebuild a package when one of its tools changes:
        # full_mode makes it rebuild PySide when clang does.
        self.tool_requires(
            self.conf.get("user.aswf:pyside_clang_ref", check_type=str),
            package_id_mode="full_mode",
        )

    def export_sources(self):
        export_conandata_patches(self)

    def configure(self):
        # self.options["qt"].with_webengine = False
        # self.options["qt"].with_vulkan = True
        pass

    @property
    def _checkout_folder(self):
        return "{}_src".format(self.name)

    def source(self):
        destination = os.path.join(self.source_folder, self._checkout_folder)
        if platform.system() == "Windows":
            # Don't use os.path.join, or it removes the \\?\ prefix, which enables long paths
            destination = rf"\\?\{self.source_folder}"
        get(
            self,
            **self.conan_data["sources"][self.version],
            strip_root=True,
            destination=destination,
        )

        # patching in source method because of no_copy_source attribute
        apply_conandata_patches(self)

    @property
    def pythonLocalRoot(self):
        # Windows uses a local copy of the Python libs, see import() for details
        return os.path.join(self.install_folder, "python")

    def imports(self):
        if self.settings.os == "Windows":
            # Windows uses a local copy of the Python library.
            # This copy has the "Python*.zip" file removed. If this is not removed, a number of systems
            # try to load and/or modify file from this ZIP file, and fail.
            # To avoid this, we copy the Python conan package into the install directory and use it.
            self.copy(
                pattern="*",
                root_package="python",
                dst=self.pythonLocalRoot,
                excludes="Python*.zip",
            )

    def _set_r_paths(self, binaries, rpath=""):
        if self.settings.os == "Linux":
            if rpath != "":
                rpath = "/" + rpath
            # Assume installed on system
            # patchelfPath = os.path.join(self.dependencies["patchelf"].cpp_info.bin_paths[0], "patchelf")
            patchelfPath = "/usr/bin/patchelf"
            for bin in binaries:
                self.run(f"{patchelfPath} --set-rpath \$ORIGIN{rpath} {bin}")
        if self.settings.os == "Macos":
            for bin in binaries:
                self.run(f"install_name_tool -add_rpath {rpath} {bin}")

    def _usePythonUserBase(self, env):
        # The build-time Python modules go in a Python user site in the build folder,
        # never in the cpython package itself: that would make local builds depend on
        # the state of the Conan cache (a cpython package downloaded from the remote
        # doesn't have them). Unlike a venv, this leaves sys.prefix and the
        # VIRTUAL_ENV-based name of PySide's build directory (see _installDir) as is.
        # Don't unset VIRTUAL_ENV: Conan's env.vars().apply() sets unset variables to "",
        # and PySide 5.15 would then name its install directory "3_install".
        env.define("PYTHONUSERBASE", os.path.join(self.build_folder, "pyuserbase"))
        env.unset("PYTHONNOUSERSITE")  # set to "", which Python treats as unset

    def _buildCommand(self, pythonBinPath, srcDir, qmakePath):
        # TODO Skip some modules, RemoteObjects was added by KDAB.
        # Will anyone care if these are missing?
        skipModules = ["RemoteObjects"]

        # see https://bugreports.qt.io/browse/PYSIDE-1385 for the version choice of wheel
        # index_url = "https://an_artifactory_url/artifactory/api/pypi/PyPI_Virtual/simple"
        index_url = "https://pypi.org/simple"
        # --user: into the Python user site in the build folder, see _usePythonUserBase()
        self.run(
            f"{pythonBinPath} -m pip install -qq --user wheel==0.34.2 packaging setuptools --index-url {index_url}"
        )

        qmakeArg = "--qtpaths" if Version(self.version) >= "6.0" else "--qmake"
        args = [
            pythonBinPath,
            os.path.join(srcDir, "setup.py"),
            "build",
            qmakeArg,
            qmakePath,
            "--verbose-build",
            "--skip-modules",
            ",".join(skipModules),
            "--parallel",
            str(os.cpu_count()),
            "--ignore-git",
            # --reuse-build let a stale copy of Qt tool binaries (e.g.
            # qmlls) bundled from an earlier build survive into a fresh
            # package, since _installDir's staging path is keyed only on
            # qt's version string (not its package_id/revision) and is
            # shared across builds via no_copy_source -- causing collisions
            # in aswf_deploy.py against the current qt package's own copies.
            # Every Conan package build should be a clean, reproducible
            # reflection of the current dependency graph.
        ]
        if Version(self.version) >= "6.0":
            args.extend([
                "--make-spec",
                "ninja",
            ])
        if self.settings.build_type == "Debug":
            args.append("--debug")
        return " ".join(args)

    def _buildLinux(self, srcDir):
        qtInfo = self.dependencies["qt"]
        qtBinPath = qtInfo.cpp_info.bindirs[0]
        qtpathName = "qtpaths6" if Version(self.version) >= "6.0" else "qmake"
        qmakePath = os.path.join(qtBinPath, qtpathName)

        llvmInfo = self.dependencies.build["clang"]

        pythonInfo = self.dependencies["cpython"]
        pythonBinPath = os.path.join(
            pythonInfo.package_folder,
            pythonInfo.cpp_info.bindirs[0],
            "python"
        )

        # Shiboken finds the C++ includes from gcc-toolset but fails to add C includes,
        # so cstddef doesn't find stddef.h for instance.
        # This is not elegant but not clear how to do it differetly.

        env = Environment()
        self._usePythonUserBase(env)
        env.define("LLVM_INSTALL_DIR", llvmInfo.package_folder)
        env.define("LD_LIBRARY_PATH", pythonInfo.cpp_info.libdirs[0])
        # Something in Qt depends on md4c, freetype, libjpeg-turbo and harfbuzz. This should be fixed in Qt package.
        md4cInfo = self.dependencies["md4c"]
        env.append("LD_LIBRARY_PATH", md4cInfo.cpp_info.libdirs[0],separator=':')
        freetypeInfo = self.dependencies["freetype"]
        env.append("LD_LIBRARY_PATH", freetypeInfo.cpp_info.libdirs[0],separator=':')
        libjpegTurboInfo = self.dependencies["libjpeg-turbo"]
        env.append("LD_LIBRARY_PATH", libjpegTurboInfo.cpp_info.libdirs[0],separator=':')
        harfbuzzInfo = self.dependencies["harfbuzz"]
        env.append("LD_LIBRARY_PATH", harfbuzzInfo.cpp_info.libdirs[0],separator=':')
        # cpython's pyexpat needs our expat, found through LD_LIBRARY_PATH: the system
        # libexpat on Rocky 9 lacks symbols from our newer expat, breaking pip ("No module
        # named 'pip._internal.operations.install.wheel'").
        expatInfo = self.dependencies["expat"]
        env.append("LD_LIBRARY_PATH", expatInfo.cpp_info.aggregated_components().libdirs[0],separator=':')
        env.define("CMAKE_PREFIX_PATH", f"{qtInfo.package_folder}:{llvmInfo.package_folder}")
        env.define("CPATH", f"/opt/rh/gcc-toolset-{os.environ['ASWF_DTS_VERSION']}/root/usr/lib/gcc/x86_64-redhat-linux/{os.environ['ASWF_DTS_VERSION']}/include")
        env_vars = env.vars(self)

        with env_vars.apply():
            buildCmd = self._buildCommand(pythonBinPath, srcDir, qmakePath)
            self.run(buildCmd)

            installBinDir = os.path.join(self._installDir, "bin")

            # self._set_r_paths([os.path.join(installBinDir, exe) for exe in self.executables])

            # Copy the shared libraries shiboken needs to be able to run into the package
            for lib in ("Core", "Gui", "Network", "OpenGL", "Widgets", "Xml"):
                copy(self, f"libQt6{lib}.so*", os.path.join(qtInfo.package_folder, "lib"), installBinDir)
            copy(self, "libclang.so*", os.path.join(llvmInfo.package_folder, "lib"), installBinDir,)

    def _buildMac(self, srcDir):
        qtInfo = self.dependencies["qt"]
        qtBinPath = qtInfo.cpp_info.bin_paths[0]
        qtpathName = "qtpaths6" if Version(self.version) >= "6.0" else "qmake"
        qmakePath = os.path.join(qtBinPath, qtpatName)

        llvmInfo = self.dependencies.build["clang"]

        pythonInfo = self.dependencies["cpython"]
        pythonBinPath = os.path.join(
            pythonInfo.cpp_info.bin_paths[0], self.dependencies["cpython"].conf_info.python_interp
        )

        env = Environment()
        self._usePythonUserBase(env)
        env.define("LLVM_INSTALL_DIR", llvmInfo.package_folder)
        env.define("CMAKE_PREFIX_PATH", f"{qtInfo.package_folder}:{llvmInfo.package_folder}")
        env.define("CXXFLAGS", f"-I{pythonInfo.cpp_info.includedirs[0]}")
        env_vars = env.vars(self)

        with env_vars.apply():
            buildCmd = self._buildCommand(pythonBinPath, srcDir, qmakePath)
            self.run(buildCmd)

    def _buildWindows(self, srcDir):
        qtInfo = self.dependencies["qt"]
        qtBinPath = qtInfo.cpp_info.bin_paths[0]
        qtpathName = "qtpaths6.exe" if Version(self.version) >= "6.0" else "qmake.exe"
        qmakePath = os.path.join(qtBinPath, qtpathName)

        llvmInfo = self.dependencies.build["clang"]

        pythonBinPath = os.path.join(
            self.pythonLocalRoot, "bin", self.dependencies["cpython"].conf_info.python_interp
        )

        # from Python 3.8 DLL loading is more restrictive, disallowing PATH, see https://bugs.python.org/issue43173
        # use os.add_dll_directory to ensure Qt6.dll is available.
        os.add_dll_directory(qtBinPath)
        os.environ["PATH"] += os.pathsep + qtBinPath

        env = Environment()
        self._usePythonUserBase(env)
        env.define("LLVM_INSTALL_DIR", llvmInfo.package_folder)
        env.define("CMAKE_PREFIX_PATH", f"{qtInfo.package_folder}:{llvmInfo.package_folder}")
        env.define("CC", "cl.exe")  # pic up MSVC rather than clang from LLVM
        env.define("CXX", "cl.exe")
        env_vars = env.vars(self)

        with env_vars.apply():
            # don't run the full build in one go, as that fails in Debug builds due to a stack overflow
            # in (Debug) libclang while running shiboken - bring in a release build of shiboken to build PySide6
            # seems to be related to https://bugreports.qt.io/browse/PYSIDE-739

            buildCmd = self._buildCommand(pythonBinPath, srcDir, qmakePath)
            self.run(buildCmd + " --build-type=shiboken")

            shibokenInfo = self.dependencies["pyside-shiboken"]
            installBinDir = os.path.join(self._installDir, "bin")
            copy(self, "*", os.path.join(shibokenInfo.package_folder, "bin"), installBinDir)

            self.run(buildCmd + " --build-type=pyside")

    def build(self):
        srcDir = os.path.join(self.source_folder, self._checkout_folder)
        if self.settings.os == "Linux":
            self._buildLinux(srcDir)
        elif self.settings.os == "Macos":
            self._buildMac(srcDir)
        elif self.settings.os == "Windows":
            self._buildWindows(srcDir)
        else:
            raise RuntimeError("Recipe not implemented for this OS")

    @property
    def _installDir(self):
        pythonVersion = Version(self.dependencies["cpython"].ref.version)
        pythonVersionMajorMinor = f"{pythonVersion.major}.{pythonVersion.minor}"
        qtVersion = self.dependencies["qt"].ref.version

        src_dir = os.path.join(self.source_folder, self._checkout_folder)

        if Version(self.version) >= "6.0":
            # pyside is using the venv name to contain the install dir.
            # see https://a_gitlab_url/libraries/conan/thirdparty/pyside/pyside/-/commit/0a40ebb1
            # venv_name = os.path.basename(sys.prefix)
            # Not sure what's the best way to do this, but this is unlikely to be it
            venv_name = f"qfp-py{pythonVersionMajorMinor}-qt{qtVersion}-64bit-"
        else:
            venv_name = f"py{pythonVersionMajorMinor}-qt{qtVersion}-64bit-"
        if self.settings.build_type == "Debug":
            venv_name += "debug"
        else:
            venv_name += "release"

        if Version(self.version) >= "6.0":
            install_dir = os.path.join(src_dir, "build", venv_name, "install")
        else:
            install_dir = os.path.join(src_dir, "pyside3_install", venv_name)
        if not os.path.isdir(install_dir):
            raise ConanException(f"Could not find the install directory {install_dir}")

        return install_dir

    def _configure_package_mac(self):
        # self._set_r_paths(
        #    [os.path.join(self.package_folder, 'bin', exe) for exe in self.executables],
        #    '@executable_path'
        # )

        # Copy the DLLs shiboken needs to be able to run into the package
        for lib in ("Core", "Gui", "Network", "OpenGL", "Qml", "Widgets", "Xml"):
            framework = f"Qt{lib}.framework"
            self.copy(
                src=os.path.join(self.dependencies["qt"].cpp_info.lib_paths[0], framework),
                pattern="*",
                dst=f"bin/{framework}",
            )
            self.copy(
                src=os.path.join(self.dependencies["qt"].cpp_info.lib_paths[0], framework),
                pattern="*",
                dst=f"lib/{framework}",
            )

        self.copy(
            src=os.path.join(self.dependencies.build["clang"].package_folder, "lib"),
            pattern="libclang.dylib",
            dst="bin",
        )

        def _getFilesByExt(searchDir, ext):
            files = []
            for file in os.listdir(searchDir):
                fullFilePath = os.path.join(searchDir, file)
                if not os.path.islink(fullFilePath) and file.endswith(ext):
                    files.append(fullFilePath)
            return files

        libDir = os.path.join(self.package_folder, "lib")
        libs = _getFilesByExt(libDir, ".dylib")
        # self._set_r_paths(libs, '@loader_path/../bin')

        v = Version(self.dependencies["cpython"].ref.version)
        sitePkgDir = os.path.join(
            self.package_folder, f"lib/python{v.major}.{v.minor}/site-packages"
        )

        libDir = os.path.join(self.package_folder, sitePkgDir, "shiboken")
        libs = _getFilesByExt(libDir, ".so")
        # self._set_r_paths(libs, '@loader_path/../../../')

        libDir = os.path.join(self.package_folder, sitePkgDir, "PySide")
        libs = _getFilesByExt(libDir, ".so")
        # self._set_r_paths(libs, '@loader_path/../../../')
        # self._set_r_paths(libs, '@loader_path/../../../../bin')

    def package(self):
        if Version(self.version) >= "6.0":
            copy(self,pattern="*", src=self._installDir, dst=self.package_folder )
        else:
            pythonInfo = self.dependencies["cpython"]
            pythonBinPath = os.path.join(
                pythonInfo.package_folder,
                pythonInfo.cpp_info.bindirs[0],
                "python"
            )
            self.run(
                f"{pythonBinPath} setup.py install --prefix {self.package_folder}",
                cwd=os.path.join(self.source_folder, self._checkout_folder)
            )

        if self.settings.os == "Macos":
            self._configure_package_mac()

        # Shiboken needs LLVM available on Linux to be able to determine
        # system include paths while parsing. For simplicity, just copying
        # the whole package into this one.
        #
        # Let's not do that as it hugely increases the size of the package,
        # let Conan install the right dependencies
        #
        # if self.settings.os == "Linux":
        #     copy(self,pattern="*", src=self.deps_cpp_info["clang"].package_folder, dst="clang")

    def package_info(self):
        v = Version(self.dependencies["cpython"].ref.version)
        if self.settings.os == "Windows":
            self.user_info.site_package = os.path.join(
                self.package_folder, "lib/site-packages"
            )
        else:
            self.user_info.site_package = os.path.join(
                self.package_folder, f"lib/python{v.major}.{v.minor}/site-packages"
            )
        self.cpp_info.bindirs = ["bin"]

        if Version(self.version) < "6.0":
            # pyside2-uic is a Python script, clients need PYTHONPATH
            self.buildenv_info.prepend_path("PYTHONPATH", self.user_info.site_package)
