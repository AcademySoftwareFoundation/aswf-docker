#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# MoonRay itself can't be built here yet: it is being restructured from
# multiple repositories into one. Until then, check that each dependency
# installed in ci-moonray (as listed in the moonray Conan recipe) can be found
# from CMake, and that a test program links against it, so the imported
# library paths are checked too. Every check runs, failures are listed at the
# end.

# The CMake snippets passed to check() are single quoted on purpose: their
# ${...} are CMake variables, not shell ones.
# shellcheck disable=SC2016

set -ex

ASWF_INSTALL_PREFIX=${ASWF_INSTALL_PREFIX:-/usr/local}

WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

cat << 'EOF' > "$WORK_DIR/main.cpp"
int main() { return 0; }
EOF

FAILED=()

check() {
    # check <name> <cmake_lists_body>: configures and builds a CMake project
    # whose test_<name> executable is built from main.cpp.
    local name=$1 body=$2
    mkdir "$WORK_DIR/$name"
    cat << EOF > "$WORK_DIR/$name/CMakeLists.txt"
# 3.15+: FindPython3 picks the first Python found, not the newest one.
cmake_minimum_required(VERSION 3.20)
project(moonray_$name C CXX)
add_executable(test_$name ../main.cpp)
$body
EOF
    if cmake -S "$WORK_DIR/$name" -B "$WORK_DIR/$name/build" \
            -DCMAKE_PREFIX_PATH="${ASWF_INSTALL_PREFIX}" \
        && cmake --build "$WORK_DIR/$name/build"; then
        echo "=== $name: OK"
    else
        echo "=== $name: FAILED"
        FAILED+=("$name")
    fi
}

# USD through its full pxrConfig.cmake.
check pxr '
find_package(pxr CONFIG REQUIRED)
target_link_libraries(test_pxr PRIVATE tf usd usdGeom hd usdImaging)'

# USD's pxrTargets.cmake on its own, with the targets pxrConfig.cmake would
# normally define first stubbed out. Configure only: the stubs can't link.
mkdir "$WORK_DIR/pxr_targets"
cat << EOF > "$WORK_DIR/pxr_targets/CMakeLists.txt"
cmake_minimum_required(VERSION 3.20)
project(moonray_pxr_targets CXX)
add_library(TBB::tbb INTERFACE IMPORTED)
add_library(Python3::Python INTERFACE IMPORTED)
add_library(Boost::python INTERFACE IMPORTED)
include(${ASWF_INSTALL_PREFIX}/cmake/pxrTargets.cmake)
add_executable(test_pxr_targets ../main.cpp)
target_link_libraries(test_pxr_targets PRIVATE tf)
EOF
if cmake -S "$WORK_DIR/pxr_targets" -B "$WORK_DIR/pxr_targets/build"; then
    echo "=== pxr_targets: OK"
else
    echo "=== pxr_targets: FAILED"
    FAILED+=(pxr_targets)
fi

check python '
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)
target_link_libraries(test_python PRIVATE Python3::Python)'

check boost '
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)
set(boost_python python${Python3_VERSION_MAJOR}${Python3_VERSION_MINOR})
find_package(Boost CONFIG REQUIRED COMPONENTS ${boost_python} filesystem program_options)
# Boost.Python leaves linking libpython to whoever embeds Python.
target_link_libraries(test_boost PRIVATE Boost::${boost_python} Python3::Python
    Boost::filesystem Boost::program_options)'

check tbb '
find_package(TBB CONFIG REQUIRED)
target_link_libraries(test_tbb PRIVATE TBB::tbb)'

check imath '
find_package(Imath CONFIG REQUIRED)
target_link_libraries(test_imath PRIVATE Imath::Imath)'

check openexr '
find_package(OpenEXR CONFIG REQUIRED)
target_link_libraries(test_openexr PRIVATE OpenEXR::OpenEXR)'

check ocio '
find_package(OpenColorIO CONFIG REQUIRED)
target_link_libraries(test_ocio PRIVATE OpenColorIO::OpenColorIO)'

check oiio '
find_package(OpenImageIO CONFIG REQUIRED)
target_link_libraries(test_oiio PRIVATE OpenImageIO::OpenImageIO)'

check opensubdiv '
find_package(OpenSubdiv CONFIG REQUIRED)
target_link_libraries(test_opensubdiv PRIVATE OpenSubdiv::osdCPU)'

check openvdb '
find_package(OpenVDB CONFIG REQUIRED)
# OpenVDB::openvdb only exists in newer releases, OpenVDB::openvdb_shared in all.
target_link_libraries(test_openvdb PRIVATE OpenVDB::openvdb_shared)'

check embree '
find_package(embree 4 CONFIG REQUIRED)
target_link_libraries(test_embree PRIVATE embree)'

check oidn '
find_package(OpenImageDenoise CONFIG REQUIRED)
target_link_libraries(test_oidn PRIVATE OpenImageDenoise)'

check jsoncpp '
find_package(jsoncpp CONFIG REQUIRED)
target_link_libraries(test_jsoncpp PRIVATE JsonCpp::JsonCpp)'

check log4cplus '
find_package(log4cplus CONFIG REQUIRED)
target_link_libraries(test_log4cplus PRIVATE log4cplus::log4cplus)'

check glfw '
find_package(glfw3 CONFIG REQUIRED)
target_link_libraries(test_glfw PRIVATE glfw)'

check freetype '
find_package(Freetype REQUIRED)
target_link_libraries(test_freetype PRIVATE Freetype::Freetype)'

check jpeg '
find_package(JPEG REQUIRED)
target_link_libraries(test_jpeg PRIVATE JPEG::JPEG)'

check zlib '
find_package(ZLIB REQUIRED)
target_link_libraries(test_zlib PRIVATE ZLIB::ZLIB)'

check blosc '
find_package(Blosc CONFIG REQUIRED)
target_link_libraries(test_blosc PRIVATE Blosc::blosc_shared)'

check openssl '
find_package(OpenSSL REQUIRED)
target_link_libraries(test_openssl PRIVATE OpenSSL::SSL)'

check opengl '
find_package(OpenGL REQUIRED)
target_link_libraries(test_opengl PRIVATE OpenGL::GL)'

check lua '
find_package(Lua REQUIRED)
target_include_directories(test_lua PRIVATE ${LUA_INCLUDE_DIR})
target_link_libraries(test_lua PRIVATE ${LUA_LIBRARIES})'

# No CMake config or find module for the rest.
check random123 '
find_path(RANDOM123_INCLUDE_DIR Random123/philox.h REQUIRED)
target_include_directories(test_random123 PRIVATE ${RANDOM123_INCLUDE_DIR})'

check cppunit '
find_path(CPPUNIT_INCLUDE_DIR cppunit/TestCase.h REQUIRED)
find_library(CPPUNIT_LIBRARY cppunit REQUIRED)
target_include_directories(test_cppunit PRIVATE ${CPPUNIT_INCLUDE_DIR})
target_link_libraries(test_cppunit PRIVATE ${CPPUNIT_LIBRARY})'

check microhttpd '
find_path(MICROHTTPD_INCLUDE_DIR microhttpd.h REQUIRED)
find_library(MICROHTTPD_LIBRARY microhttpd REQUIRED)
target_include_directories(test_microhttpd PRIVATE ${MICROHTTPD_INCLUDE_DIR})
target_link_libraries(test_microhttpd PRIVATE ${MICROHTTPD_LIBRARY})'

check libcgroup '
find_path(LIBCGROUP_INCLUDE_DIR libcgroup.h REQUIRED)
find_library(LIBCGROUP_LIBRARY cgroup REQUIRED)
target_include_directories(test_libcgroup PRIVATE ${LIBCGROUP_INCLUDE_DIR})
target_link_libraries(test_libcgroup PRIVATE ${LIBCGROUP_LIBRARY})'

check ispc '
find_program(ISPC_EXECUTABLE ispc REQUIRED)
execute_process(COMMAND "${ISPC_EXECUTABLE}" --version COMMAND_ERROR_IS_FATAL ANY)'

set +x
if [[ ${#FAILED[@]} -gt 0 ]]; then
    echo "=== MoonRay dependency checks failed: ${FAILED[*]}"
    exit 1
fi
echo "=== All MoonRay dependency checks passed"
