# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
#
# From: https://github.com/conan-io/conan-center-index/blob/4622ac85d1cec8cb7a2fcc8a1796d4b73bff285e/recipes/tk/all/conanfile.py

import os

from conan import ConanFile

class SystemTkConan(ConanFile):
    name = "tk"
    version = "system"
    # Not a library type (which the "shared" option would make it): Conan passes the
    # system_libs of a library on to every package downstream, even those that don't link
    # it (Tk, Tcl and X11 everywhere). Only the packages requiring tk link Tk.
    package_type = "unknown"
    
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
    }
    default_options = {
        "shared": False,
    }

    def requirements(self):
      # Conan profile provides real versions
      self.requires("tcl/[>=1.0.0]", transitive_headers=True, transitive_libs=True)
   
    def package_info(self):
        self.cpp_info.includedirs = []
        self.cpp_info.system_libs = ["tk"]
        self.cpp_info.requires = ["tcl::tcl"]
        
        self.cpp_info.set_property("cmake_file_name", "TK")
        self.cpp_info.set_property("cmake_target_name", "TK::TK")
