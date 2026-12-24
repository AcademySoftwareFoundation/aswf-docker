// Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
// SPDX-License-Identifier: MIT

// ASWF: checks that OpenVDB AX can compile and run an expression with its LLVM

#include <openvdb/openvdb.h>
#include <openvdb_ax/ax.h>
#include <iostream>
int main()
{
    openvdb::initialize();
    openvdb::ax::initialize();
    openvdb::FloatGrid::Ptr grid = openvdb::FloatGrid::create();
    grid->setName("density");
    openvdb::Coord xyz(1, 2, 3);
    grid->tree().setValueOn(xyz, 1.0f);
    openvdb::ax::run("@density = @density * 2.0f + 1.0f;", *grid);
    std::cout << "AX: " << grid->tree().getValue(xyz) << std::endl;
    return grid->tree().getValue(xyz) == 3.0f ? 0 : 1;
}
