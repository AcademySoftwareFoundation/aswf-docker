// Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

#include <stdio.h>
#include <string.h>

#include "spng.h"

int main(void) {
  fprintf(stderr, " Compiled with libspng %s.\n", spng_version_string());

  return 0;
}
