/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <OpenColorIO/OpenColorIO.h>
#include <iostream>

int main()
{
    std::cout << "OpenColorIO " << OCIO_NAMESPACE::GetVersion() << "\n";
    return 0;
}
