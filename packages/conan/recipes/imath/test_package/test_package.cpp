/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <Imath/half.h>
#include <iostream>

int main()
{
    std::cout << Imath::half(1.0) << "\n";
    return 0;
}
