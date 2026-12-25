#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

if [[ ! -f "$DOWNLOADS_DIR/openqmc-${ASWF_OPENQMC_VERSION}.tar.gz" ]]; then
    curl --proto '=https' --location "https://github.com/AcademySoftwareFoundation/openqmc/archive/refs/tags/v${ASWF_OPENQMC_VERSION}.tar.gz" -o "$DOWNLOADS_DIR/openqmc-${ASWF_OPENQMC_VERSION}.tar.gz"
fi

tar xf "$DOWNLOADS_DIR/openqmc-${ASWF_OPENQMC_VERSION}.tar.gz"
cd "openqmc-${ASWF_OPENQMC_VERSION}"

mkdir build
cd build
# The tools use oneTBB 2021+ (<oneapi/tbb.h>): VFX Platform 2023 and 2024 pin
# TBB 2020.3, so only build the library there
if [[ -f "${ASWF_INSTALL_PREFIX}/include/oneapi/tbb.h" ]]; then
    BUILD_TOOLS=ON
else
    BUILD_TOOLS=OFF
fi
# The tools need TBB and glm: OpenQMC only downloads them (FetchContent) when
# find_package() can't find them, which FETCHCONTENT_FULLY_DISCONNECTED turns
# into an error, to check that the image has them
cmake \
    -DCMAKE_INSTALL_PREFIX="${ASWF_INSTALL_PREFIX}" \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENQMC_ARCH_TYPE=SSE \
    -DOPENQMC_ENABLE_BINARY=ON \
    -DOPENQMC_SHARED_LIB=ON \
    -DOPENQMC_BUILD_TOOLS="${BUILD_TOOLS}" \
    -DOPENQMC_BUILD_TESTING=OFF \
    -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
    ..
cmake --build . -j"$(nproc)" --verbose
cmake --install .

cd ../..
rm -rf "openqmc-${ASWF_OPENQMC_VERSION}"
