# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT

cmake_minimum_required(VERSION 3.15)
project(PackageTest CXX)

# rawtoaces-config.cmake unconditionally emits find_dependency(nanobind).
# nanobind's own (unpatched) upstream cmake config never calls
# find_package(Python) itself: it requires the Python::Module target and,
# since nanobind 2.13, the Python::Interpreter target too, and reads the
# Python_EXECUTABLE/Python_VERSION variables. Like rawtoaces' own
# configure.cmake, call find_package(Python) to provide all of them before
# find_package(rawtoaces) below triggers the nanobind cascade.
# find_package(Python3) first loads Conan's cpython CMake integration, which
# points Python_EXECUTABLE at the Conan cpython (and pre-creates
# Python::Module, which FindPython keeps as is).
find_package(Python3 COMPONENTS Interpreter REQUIRED)
find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)

find_package(rawtoaces CONFIG REQUIRED)

add_executable(test_package test_package.cpp)
target_link_libraries(test_package PUBLIC rawtoaces::rawtoaces_core)
