/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <stdio.h>
#include <string.h>
#include <hb.h>

int main() {
    const char *version = hb_version_string();
    printf("harfbuzz version: %s\n", version);
    return 0;
}
