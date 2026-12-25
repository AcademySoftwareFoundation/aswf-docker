#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

# Uploaded release tarball, not GitHub's generated tag archive
if [[ ! -f "$DOWNLOADS_DIR/openapv-${ASWF_OPENAPV_VERSION}.tar.gz" ]]; then
    curl --proto '=https' --location "https://github.com/AcademySoftwareFoundation/openapv/releases/download/v${ASWF_OPENAPV_VERSION}/openapv-${ASWF_OPENAPV_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/openapv-${ASWF_OPENAPV_VERSION}.tar.gz"
fi

tar xf "$DOWNLOADS_DIR/openapv-${ASWF_OPENAPV_VERSION}.tar.gz"
cd "openapv-${ASWF_OPENAPV_VERSION}"

mkdir build
cd build
cmake \
    -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
    -DOAPV_BUILD_SHARED_LIB=ON \
    -DOAPV_BUILD_STATIC_LIB=OFF \
    -DOAPV_APP_STATIC_BUILD=OFF \
    -DENABLE_TESTS=OFF \
    ..
cmake --build . -j"$(nproc)" --verbose
cmake --install .

cd ../..
rm -rf "openapv-${ASWF_OPENAPV_VERSION}"
