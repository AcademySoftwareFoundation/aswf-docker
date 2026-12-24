// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

// Creates a few particles, writes them to a gzip-compressed BGEO file (which
// exercises partio's zlib dependency) and checks that they read back intact.

#include <Partio.h>

#include <cstdio>
#include <string>

int main(int argc, char** argv)
{
    const std::string path = std::string(argc > 1 ? argv[1] : ".") + "/test_package.bgeo.gz";
    const int count = 3;

    Partio::ParticlesDataMutable* out = Partio::create();
    const Partio::ParticleAttribute outPos = out->addAttribute("position", Partio::VECTOR, 3);
    const Partio::ParticleAttribute outId = out->addAttribute("id", Partio::INT, 1);
    for (int i = 0; i < count; ++i) {
        const Partio::ParticleIndex index = out->addParticle();
        float* pos = out->dataWrite<float>(outPos, index);
        pos[0] = 1.0f * i;
        pos[1] = 2.0f * i;
        pos[2] = 3.0f * i;
        out->dataWrite<int>(outId, index)[0] = 100 + i;
    }
    Partio::write(path.c_str(), *out);
    out->release();

    Partio::ParticlesDataMutable* in = Partio::read(path.c_str());
    if (!in) {
        std::fprintf(stderr, "partio: could not read back %s\n", path.c_str());
        return 1;
    }
    Partio::ParticleAttribute inPos, inId;
    bool ok = in->numParticles() == count && in->attributeInfo("position", inPos)
              && in->attributeInfo("id", inId);
    for (int i = 0; ok && i < count; ++i) {
        const float* pos = in->data<float>(inPos, i);
        ok = pos[0] == 1.0f * i && pos[1] == 2.0f * i && pos[2] == 3.0f * i
             && in->data<int>(inId, i)[0] == 100 + i;
    }
    std::printf("partio: %d particles read back from %s: %s\n", in->numParticles(), path.c_str(),
                ok ? "OK" : "MISMATCH");
    in->release();
    return ok ? 0 : 1;
}
