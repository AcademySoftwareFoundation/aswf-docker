/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

// The usage example from OpenQMC's README: blue noise samples (using the blue noise
// tables, built into the library when not header-only) to estimate the area of a
// quarter disk
#include <oqmc/pmjbn.h>

#include <cmath>
#include <cstdlib>
#include <iostream>

int main()
{
    constexpr int resolution = 16;
    constexpr int nSamples = 16;

    auto cache = new char[oqmc::PmjBnSampler::cacheSize];
    oqmc::PmjBnSampler::initialiseCache(cache);

    double area = 0.0;
    for (int x = 0; x < resolution; ++x) {
        for (int y = 0; y < resolution; ++y) {
            for (int index = 0; index < nSamples; ++index) {
                const auto domain = oqmc::PmjBnSampler(x, y, 0, index, cache);
                float sample[2];
                domain.drawSample<2>(sample);
                const auto xOffset = x + sample[0];
                const auto yOffset = y + sample[1];
                if (xOffset * xOffset + yOffset * yOffset < resolution * resolution) {
                    area += 1.0 / nSamples;
                }
            }
        }
    }
    delete[] cache;

    // A quarter disk covers pi/4 of the square
    const double expected = M_PI / 4 * resolution * resolution;
    std::cout << "quarter disk area: " << area << " (expected " << expected << ")" << std::endl;
    if (std::abs(area - expected) > 0.01 * expected) {
        std::cerr << "unexpected area" << std::endl;
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
