#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

if [[ ! -f "$DOWNLOADS_DIR/openvdb-${ASWF_OPENVDB_VERSION}.tar.gz" ]]; then
     curl --proto '=https' --location "https://github.com/AcademySoftwareFoundation/openvdb/archive/v${ASWF_OPENVDB_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/openvdb-${ASWF_OPENVDB_VERSION}.tar.gz"
fi

tar -zxf "$DOWNLOADS_DIR/openvdb-${ASWF_OPENVDB_VERSION}.tar.gz"
cd "openvdb-${ASWF_OPENVDB_VERSION}"

if [[ $ASWF_OPENVDB_VERSION == 13.0.0 ]]; then

cat <<EOF | patch -p0
diff -ur openvdb/openvdb/thread/Threading.h openvdb/openvdb/thread/Threading.h
--- openvdb/openvdb/thread/Threading.h
+++ openvdb/openvdb/thread/Threading.h
@@ -22,6 +22,7 @@
 ///   software doesn't need to provide compile time defines.
 #include <tbb/blocked_range.h>
 #include <tbb/task.h>
+#include <tbb/task_arena.h>
 #include <tbb/task_group.h>

 namespace openvdb {
EOF
fi

mkdir build
cd build

cmake \
    -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
    -DOPENEXR_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DCPPUNIT_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DBLOSC_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DTBB_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DILMBASE_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DGLFW3_LOCATION="${ASWF_INSTALL_PREFIX}" \
    -DUSE_GLFW3=ON \
    -DGLFW3_USE_STATIC_LIBS=ON \
    -DOPENVDB_BUILD_UNITTESTS=ON \
    -DOPENVDB_BUILD_VDB_LOD=ON \
    -DOPENVDB_BUILD_VDB_RENDER=ON \
    -DOPENVDB_BUILD_VDB_VIEW=ON \
    ..
cmake --build . -j"$(nproc)"
cmake --install .

cd ../..
rm -rf "openvdb-${ASWF_OPENVDB_VERSION}"
