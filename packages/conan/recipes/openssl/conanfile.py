# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

from conan import ConanFile
from conan.tools.files import load
import re


class SystemOpenSSLConan(ConanFile):
    name = "openssl"
    # Not "shared-library" (which the "shared" option would make it): Conan passes the
    # system_libs of a shared library on to every package downstream, even those that
    # don't link it. Only the packages requiring openssl link OpenSSL.
    package_type = "unknown"

    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
    }
    default_options = {
        "shared": True,
    }

    def set_version(self):
        content = load(self, "/usr/lib64/pkgconfig/openssl.pc")
        match = re.search(r"^Version:\s*(.+)$", content, re.MULTILINE)
        self.version = match.group(1).strip()

    def package_info(self):
        self.cpp_info.set_property("cmake_find_mode", "both")
        self.cpp_info.set_property("cmake_file_name", "OpenSSL")
        self.cpp_info.set_property("pkg_config_name", "openssl")
        # The variables CMake's FindOpenSSL sets, which some projects test instead of the
        # targets (e.g. minizip-ng: OPENSSL_FOUND). The Conan-generated config files only
        # set OpenSSL_FOUND.
        self.cpp_info.set_property("cmake_extra_variables", {
            "OPENSSL_FOUND": "TRUE",
            "OPENSSL_VERSION": str(self.version),
            "OPENSSL_INCLUDE_DIR": "/usr/include",
            "OPENSSL_CRYPTO_LIBRARY": "/usr/lib64/libcrypto.so",
            "OPENSSL_CRYPTO_LIBRARIES": "OpenSSL::Crypto",
            "OPENSSL_SSL_LIBRARY": "/usr/lib64/libssl.so",
            "OPENSSL_SSL_LIBRARIES": "OpenSSL::SSL",
            "OPENSSL_LIBRARIES": "OpenSSL::SSL;OpenSSL::Crypto",
        })

        # Point to system OpenSSL
        self.cpp_info.includedirs = ["/usr/include"]
        self.cpp_info.libdirs = [] # in standard search path

        # Component: Crypto
        self.cpp_info.components["crypto"].set_property("cmake_target_name", "OpenSSL::Crypto")
        self.cpp_info.components["crypto"].includedirs = ["/usr/include"]
        self.cpp_info.components["crypto"].libdirs = [] # in standard search path
        self.cpp_info.components["crypto"].system_libs = ["crypto", "dl", "pthread"]

        # Component: SSL
        self.cpp_info.components["ssl"].set_property("cmake_target_name", "OpenSSL::SSL")
        self.cpp_info.components["ssl"].system_libs = ["ssl"]
        self.cpp_info.components["ssl"].includedirs = ["/usr/include"]
        self.cpp_info.components["ssl"].libdirs = [] # in standard search path
        self.cpp_info.components["ssl"].requires = ["crypto"]
