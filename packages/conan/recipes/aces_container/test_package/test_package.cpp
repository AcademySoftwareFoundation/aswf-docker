// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

// Writes a small ACES container file (SMPTE ST 2065-4) with aces_Writer,
// then checks that it was written as an OpenEXR file with the ACES
// container flag.

#include <aces/aces_Writer.h>

#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <vector>

int main(int argc, char** argv)
{
    const std::string dir = argc > 1 ? argv[1] : ".";
    const std::string filename = dir + "/test_package.exr";
    const uint32 width = 4;
    const uint32 height = 2;

    aces_Writer writer;

    MetaWriteClip clip;
    clip.duration = 1;
    clip.outputRows = height;
    clip.outputCols = width;
    clip.hi = writer.getDefaultHeaderInfo();  // B, G, R half channels
    clip.outputFilenames.push_back(filename);
    if (writer.configure(clip) != 0) {
        std::cerr << "aces_Writer::configure() failed" << std::endl;
        return 1;
    }

    DynamicMetadata frame;
    frame.imageIndex = 0;
    frame.imageCounter = 0;
    if (writer.newImageObject(frame) != 0) {
        std::cerr << "aces_Writer::newImageObject() failed" << std::endl;
        return 1;
    }

    // Interleaved RGB half floats: 1.0 (0x3C00), 0.5 (0x3800), 0.0
    std::vector<halfBytes> row;
    for (uint32 x = 0; x < width; ++x) {
        row.push_back(0x3C00);
        row.push_back(0x3800);
        row.push_back(0x0000);
    }
    for (uint32 y = 0; y < height; ++y) {
        if (writer.storeHalfRow(row.data(), y) != 0) {
            std::cerr << "aces_Writer::storeHalfRow() failed" << std::endl;
            return 1;
        }
    }
    if (writer.saveImageObject() != 0) {
        std::cerr << "aces_Writer::saveImageObject() failed" << std::endl;
        return 1;
    }

    std::ifstream in(filename.c_str(), std::ios::binary);
    const std::string data((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    const std::string exrMagic("\x76\x2f\x31\x01", 4);
    if (data.compare(0, 4, exrMagic) != 0) {
        std::cerr << filename << " is not an OpenEXR file" << std::endl;
        return 1;
    }
    if (data.find("acesImageContainerFlag") == std::string::npos) {
        std::cerr << filename << " has no acesImageContainerFlag attribute" << std::endl;
        return 1;
    }
    std::cout << "Wrote " << width << "x" << height << " ACES container file "
              << filename << " (" << data.size() << " bytes): OK" << std::endl;
    return 0;
}
