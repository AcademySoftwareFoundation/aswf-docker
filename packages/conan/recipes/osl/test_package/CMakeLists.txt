# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

cmake_minimum_required(VERSION 3.15)
project(test_package CXX)

find_package(OSL REQUIRED CONFIG)

add_executable(${PROJECT_NAME} test_package.cpp)
# Only the shader compiler and query libraries: nothing that JITs shaders with LLVM or needs CUDA
target_link_libraries(${PROJECT_NAME} PRIVATE OSL::oslcomp OSL::oslquery)
target_compile_features(${PROJECT_NAME} PRIVATE cxx_std_17)
