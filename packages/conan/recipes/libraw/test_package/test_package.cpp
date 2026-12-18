/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <libraw/libraw.h>
#include <iostream>

int main()
{
    std::cout << libraw_version() << "\n";
    return 0;
}
