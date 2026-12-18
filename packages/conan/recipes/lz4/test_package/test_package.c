/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

// LZ4 trivial example : print Library version number
// Copyright : Takayuki Matsuoka & Yann Collet


#include <stdio.h>
#include "lz4.h"

int main(int argc, char** argv)
{
	(void)argc; (void)argv;
    printf("Hello World ! LZ4 Library version = %d\n", LZ4_versionNumber());
    return 0;
}
