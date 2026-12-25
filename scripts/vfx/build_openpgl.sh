#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

if [[ ! -f "$DOWNLOADS_DIR/openpgl-${ASWF_OPENPGL_VERSION}.tar.gz" ]]; then
    curl --proto '=https' --location "https://github.com/OpenPathGuidingLibrary/openpgl/archive/refs/tags/v${ASWF_OPENPGL_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/openpgl-${ASWF_OPENPGL_VERSION}.tar.gz"
fi

tar xf "$DOWNLOADS_DIR/openpgl-${ASWF_OPENPGL_VERSION}.tar.gz"
cd "openpgl-${ASWF_OPENPGL_VERSION}"

mkdir build
cd build
# Also builds the tools, and the experimental image space guiding buffer (which
# needs OpenImageDenoise) and radiance caches, as the Conan package does
cmake \
    -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENPGL_BUILD_TOOLS=ON \
    -DOPENPGL_BUILD_CHECK_TOOL=ON \
    -DOPENPGL_EF_IMAGE_SPACE_GUIDING_BUFFER=ON \
    -DOPENPGL_EF_RADIANCE_CACHES=ON \
    ..
cmake --build . -j"$(nproc)" --verbose
cmake --install .

cd ../..
rm -rf "openpgl-${ASWF_OPENPGL_VERSION}"
