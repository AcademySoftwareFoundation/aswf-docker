# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

cmake_minimum_required(VERSION 3.15)
project(test_package CXX)

find_package(OpenVDB REQUIRED CONFIG)

add_executable(${PROJECT_NAME} test_package.cpp)
target_link_libraries(${PROJECT_NAME} PRIVATE OpenVDB::openvdb)
if (OpenVDB_VERSION VERSION_GREATER_EQUAL "10.0.0")
    target_compile_features(${PROJECT_NAME} PRIVATE cxx_std_17)
else()
    target_compile_features(${PROJECT_NAME} PRIVATE cxx_std_14)
endif()

# ASWF: OpenVDB::openvdb is only the core library, test OpenVDB AX separately
if (TARGET OpenVDB::openvdb_ax)
    add_executable(test_ax test_ax.cpp)
    target_link_libraries(test_ax PRIVATE OpenVDB::openvdb_ax)
    target_compile_features(test_ax PRIVATE cxx_std_17)
endif()
