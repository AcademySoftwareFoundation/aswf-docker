/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

#include <hypothesis/hypothesis.h>

#include <cmath>
#include <cstdlib>
#include <iostream>

int main()
{
    // The standard normal CDF is 0.5 at 0 and about 0.975 at 1.96, the Chi^2 CDF
    // with 1 degree of freedom about 0.95 at 3.841 (through the cephes routines)
    const double at0 = hypothesis::stdnormal_cdf(0.0);
    const double at196 = hypothesis::stdnormal_cdf(1.96);
    const double chi2 = hypothesis::chi2_cdf(3.841, 1);
    std::cout << "stdnormal_cdf(0) = " << at0 << ", stdnormal_cdf(1.96) = " << at196
              << ", chi2_cdf(3.841, 1) = " << chi2 << std::endl;
    if (std::abs(at0 - 0.5) > 1e-6 || std::abs(at196 - 0.975) > 1e-3 || std::abs(chi2 - 0.95) > 1e-3) {
        std::cerr << "unexpected values" << std::endl;
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
