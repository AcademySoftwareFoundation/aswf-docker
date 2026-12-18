/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <libdeflate.h>

int main () {
    struct libdeflate_compressor *c;
    c = libdeflate_alloc_compressor(12);
    libdeflate_free_compressor(c);
    return 0;
}
