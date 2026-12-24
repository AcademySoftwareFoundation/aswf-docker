#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

pip3 install jinja2 PyOpenGL

if [[ ! -f "$DOWNLOADS_DIR/usd-${ASWF_OPENUSD_VERSION}.tar.gz" ]]; then
    # For VFX Platform 2025, we need a somewhat newer release of USD than the latest 25.05a tag to
    # get MaterialX 1.39.3 compatibility.
    if [[ $ASWF_OPENUSD_VERSION == 25.02a.eae7e67 ]]; then
        curl --proto '=https' --location "https://github.com/PixarAnimationStudios/OpenUSD/archive/eae7e678473eb78794a3a27287ff121af322d583.tar.gz" -o "$DOWNLOADS_DIR/usd-${ASWF_OPENUSD_VERSION}.tar.gz"
    else
        curl --proto '=https' --location "https://github.com/PixarAnimationStudios/OpenUSD/archive/v${ASWF_OPENUSD_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/usd-${ASWF_OPENUSD_VERSION}.tar.gz"
    fi
fi

tar -zxf "$DOWNLOADS_DIR/usd-${ASWF_OPENUSD_VERSION}.tar.gz"
cd "OpenUSD-${ASWF_OPENUSD_VERSION}"

if [[ $ASWF_OPENUSD_VERSION == 23.05 && $ASWF_MATERIALX_VERSION == 1.38.7 ]]; then
    # Apply patch from https://github.com/PixarAnimationStudios/USD/pull/2402
    curl --proto '=https' --location "https://patch-diff.githubusercontent.com/raw/PixarAnimationStudios/USD/pull/2402.diff" | patch -p1
fi 

if [[ $ASWF_OPENUSD_VERSION == 23.08 ]]; then

cat << 'EOF' | patch -p0
diff --git cmake/defaults/CXXDefaults.cmake cmake/defaults/CXXDefaults.cmake
index d99dd79ac..bfda2778a 100644
--- cmake/defaults/CXXDefaults.cmake
+++ cmake/defaults/CXXDefaults.cmake
@@ -26,7 +26,7 @@
 include(Options)

 # Require C++14
-set(CMAKE_CXX_STANDARD 14)
+set(CMAKE_CXX_STANDARD 17)
 set(CMAKE_CXX_STANDARD_REQUIRED ON)
 set(CMAKE_CXX_EXTENSIONS OFF)
EOF

fi

if [[ $ASWF_OPENUSD_VERSION == 24.08 ]]; then
    # Apply patch from https://github.com/PixarAnimationStudios/USD/pull/3159
    curl --proto '=https' --location "https://patch-diff.githubusercontent.com/raw/PixarAnimationStudios/OpenUSD/pull/3159.diff" | patch -p1
fi

if [[ $ASWF_OPENUSD_VERSION == 26.05 ]]; then

cat << 'EOF' | patch -p0
diff --git pxr/base/work/workTBB/dispatcher_impl.h pxr/base/work/workTBB/dispatcher_impl.h
index d99dd79ac..bfda2778a 100644
--- pxr/base/work/workTBB/dispatcher_impl.h
+++ pxr/base/work/workTBB/dispatcher_impl.h
@@ -12,6 +12,7 @@

 // Blocked range is not used in this file, but this header happens to pull in
 // the TBB version header in a way that works in all TBB versions.
+#include <tbb/version.h>
 #include <tbb/blocked_range.h>
 #include <tbb/concurrent_vector.h>
 #if TBB_INTERFACE_VERSION_MAJOR >= 12
EOF

fi

mkdir build
cd build

# Build the Python bindings against the Python installed in ${ASWF_INSTALL_PREFIX},
# whatever its version
PYTHON="${ASWF_INSTALL_PREFIX}/bin/python3"
# USD_EXTRA_ARGS holds any extra cmake arguments, left unquoted on purpose
# shellcheck disable=SC2086
cmake \
     -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
     -DPXR_BUILD_ALEMBIC_PLUGIN=ON \
     -DPXR_ENABLE_HDF5_SUPPORT=ON \
     -DPXR_BUILD_GPU_SUPPORT=ON \
     -DPXR_ENABLE_GL_SUPPORT=ON \
     -DPXR_ENABLE_METAL_SUPPORT=OFF \
     -DPXR_ENABLE_VULKAN_SUPPORT=OFF \
     -DMATERIALX_STDLIB_DIR="${ASWF_INSTALL_PREFIX}/share/MaterialX" \
     -DPXR_ENABLE_MATERIALX_SUPPORT=ON \
     -DPXR_BUILD_OPENCOLORIO_PLUGIN=ON \
     -DPXR_BUILD_OPENIMAGEIO_PLUGIN=ON \
     -DPXR_ENABLE_OPENVDB_SUPPORT=ON \
     -DPXR_ENABLE_OSL_SUPPORT=ON \
     -DPXR_ENABLE_PTEX_SUPPORT=ON \
     -DPXR_ENABLE_PYTHON_SUPPORT=ON \
     -DPXR_BUILD_TESTS=OFF \
     -DUSD_ROOT_DIR="${ASWF_INSTALL_PREFIX}" \
     -DPXR_BUILD_MAYA_PLUGIN=FALSE \
     -DPXR_BUILD_USDVIEW=ON \
     -DPYSIDEUICBINARY="${ASWF_INSTALL_PREFIX}/bin/uic" \
     ${USD_EXTRA_ARGS} \
     -DPython3_EXECUTABLE="${PYTHON}" \
     ..
cmake --build . -j"$(nproc)"
cmake --install .

cd ../..

rm -rf "OpenUSD-${ASWF_OPENUSD_VERSION}"
