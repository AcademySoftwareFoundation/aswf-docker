// Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

#include <tiffio.h>

int main()
{
    TIFF* tif = TIFFOpen("foo.tif", "w");
    TIFFClose(tif);
    return 0;
}
