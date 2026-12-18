# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

import conan_test_package

assert conan_test_package.add(2, 3) == 5
print("Test passed: conan_test_package.add(2, 3) == 5")
