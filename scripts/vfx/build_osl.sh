#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

if [[ ! -f "$DOWNLOADS_DIR/osl-${ASWF_OSL_VERSION}.tar.gz" ]]; then
    curl --proto '=https' --location "https://github.com/AcademySoftwareFoundation/OpenShadingLanguage/archive/refs/tags/v${ASWF_OSL_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/osl-${ASWF_OSL_VERSION}.tar.gz"
fi

tar -zxf "$DOWNLOADS_DIR/osl-${ASWF_OSL_VERSION}.tar.gz"
cd "OpenShadingLanguage-${ASWF_OSL_VERSION}"

if [[ $ASWF_OSL_VERSION == 1.13.11.0 ]]; then
# Serialize CUDA builds to avoid race condition

cat << 'EOF' | patch -p1
diff --git a/src/testshade/CMakeLists.txt b/src/testshade/CMakeLists.txt
index d99dd79ac..bfda2778a 100644
--- a/src/testshade/CMakeLists.txt
+++ b/src/testshade/CMakeLists.txt
@@ -80,6 +80,9 @@
 target_link_libraries (testshade
                        PRIVATE
                            oslexec oslquery)
+if (OSL_USE_OPTIX)
+    add_dependencies(testshade testshade_ptx)
+endif ()

 install (TARGETS testshade RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR} )

@@ -96,6 +99,7 @@
 if (NOT CODECOV)
     # The 'libtestshade' library
     add_library ( "libtestshade" ${testshade_srcs} )
+    add_dependencies(libtestshade testshade)

     set_target_properties (libtestshade
                            PROPERTIES
diff --git src/testrender/CMakeLists.txt src/testrender/CMakeLists.txt
index d99dd79ac..bfda2778a 100644
--- a/src/testrender/CMakeLists.txt
+++ b/src/testrender/CMakeLists.txt
@@ -71,6 +71,10 @@
         oslexec oslquery
         pugixml::pugixml)

+if (OSL_USE_OPTIX)
+    add_dependencies(testrender testrender_ptx)
+endif ()
+
 osl_optix_target (testrender)

 install ( TARGETS testrender RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR} )
EOF

fi

cuda_ptx_args=()
if [[ ${ASWF_CUDA_VERSION%%.*} -ge 13 ]]; then
    CUDA_TARGET_ARCH=sm_75
    # OSL 1.16+ pins the PTX ISA version to match its sm_60 default, sm_75 needs PTX 6.3+
    # (older OSL versions ignore this variable)
    cuda_ptx_args=(-DCUDA_PTX_MIN_VERSION=63)
else
    CUDA_TARGET_ARCH=sm_50
fi

mkdir build
cd build

# Build the Python bindings against the Python installed in ${ASWF_INSTALL_PREFIX},
# whatever its version
PYTHON="${ASWF_INSTALL_PREFIX}/bin/python3"
PYTHON_VERSION=$("${PYTHON}" -c 'import platform; print(platform.python_version())')
cmake -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
      -DBoost_USE_STATIC_LIBS=OFF \
      -DBUILD_SHARED_LIBS=ON \
      -DCMAKE_CXX_STANDARD="$ASWF_CXX_STANDARD" \
      -Dpybind11_DIR="${ASWF_INSTALL_PREFIX}/lib/cmake/pybind11" \
      -DOSL_USE_OPTIX=ON \
      -DOPTIX_VERSION="${ASWF_OPTIX_VERSION}" \
      -DOPTIXHOME="${ASWF_INSTALL_PREFIX}/NVIDIA-OptiX-SDK-${ASWF_OPTIX_VERSION}" \
      -DCUDA_TARGET_ARCH=${CUDA_TARGET_ARCH} \
      "${cuda_ptx_args[@]}" \
      -DPYTHON_VERSION="${PYTHON_VERSION}" \
      -DPython_EXECUTABLE="${PYTHON}" \
      -DPython3_EXECUTABLE="${PYTHON}" \
      ../.
cmake --build . -j"$(nproc)"
cmake --install .

cd ../..
rm -rf "OpenShadingLanguage-${ASWF_OSL_VERSION}"
