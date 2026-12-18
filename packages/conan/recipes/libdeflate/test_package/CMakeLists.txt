# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

cmake_minimum_required(VERSION 3.15)
project(test_package LANGUAGES C)

find_package(libdeflate REQUIRED CONFIG)

add_executable(${PROJECT_NAME} test_package.c)
if(TARGET libdeflate::libdeflate_static)
    target_link_libraries(${PROJECT_NAME} PRIVATE libdeflate::libdeflate_static)
else()
    target_link_libraries(${PROJECT_NAME} PRIVATE libdeflate::libdeflate_shared)
endif()
