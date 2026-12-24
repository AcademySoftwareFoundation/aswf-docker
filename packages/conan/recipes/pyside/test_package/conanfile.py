# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

import os

from conan import ConanFile
from conan.tools.build import can_run
from conan.tools.env import Environment
from conan.tools.layout import basic_layout
from conan.tools.scm import Version


class PySideTestConan(ConanFile):
    settings = "os", "compiler", "build_type", "arch"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)

    def layout(self):
        basic_layout(self)

    @property
    def _python_version(self):
        return Version(self.dependencies["cpython"].ref.version)

    def generate(self):
        # The pyside package doesn't add its site-packages to PYTHONPATH itself
        py = self._python_version
        site_packages = os.path.join(self.dependencies["pyside"].package_folder, "lib",
                                     f"python{py.major}.{py.minor}", "site-packages")
        env = Environment()
        env.prepend_path("PYTHONPATH", site_packages)
        env.vars(self, scope="run").save_script("pyside_pythonpath")

    def test(self):
        if can_run(self):
            py = self._python_version
            python = os.path.join(self.dependencies["cpython"].package_folder, "bin",
                                  f"python{py.major}.{py.minor}")
            script = os.path.join(self.source_folder, "test_package.py")
            pyside = self.dependencies["pyside"].ref.version
            qt = self.dependencies["qt"].ref.version
            self.run(f'"{python}" "{script}" {pyside} {qt}', env="conanrun")
