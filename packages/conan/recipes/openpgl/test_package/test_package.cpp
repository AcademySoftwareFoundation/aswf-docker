/*
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
*/

// Trains a guiding field on a few synthetic samples, which runs OpenPGL's
// TBB-parallel kd-tree and distribution fitting
#include <openpgl/cpp/OpenPGL.h>
#include <openpgl/version.h>

#include <cstdlib>
#include <iostream>

int main()
{
    std::cout << "OpenPGL " << OPENPGL_VERSION << std::endl;

    openpgl::cpp::Device device(PGL_DEVICE_TYPE_CPU_4);

    openpgl::cpp::FieldConfig config;
    config.Init(PGL_SPATIAL_STRUCTURE_KDTREE, PGL_DIRECTIONAL_DISTRIBUTION_PARALLAX_AWARE_VMM);
    openpgl::cpp::Field field(&device, config);

    pgl_box3f bounds;
    pglBox3f(bounds, 0.f, 0.f, 0.f, 1.f, 1.f, 1.f);
    field.SetSceneBounds(bounds);

    openpgl::cpp::SampleStorage storage;
    for (int i = 0; i < 1000; ++i) {
        openpgl::cpp::SampleData sample{};
        pglPoint3f(sample.position, (i % 10) / 10.f, ((i / 10) % 10) / 10.f, (i / 100) / 10.f);
        pglVec3f(sample.direction, 0.f, 0.f, 1.f);
        sample.weight = 1.f;
        sample.pdf = 1.f;
        sample.distance = 1.f;
        storage.AddSample(sample);
    }

    field.Update(storage);
    const bool valid = field.Validate();
    std::cout << "field iteration " << field.GetIteration() << ", valid: " << valid << std::endl;
    return valid && field.GetIteration() == 1 ? EXIT_SUCCESS : EXIT_FAILURE;
}
