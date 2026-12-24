#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

set -ex

# Conan package builds run on Python 3.11 (see install_yumpackages.sh): on
# EL 9 "python3" is still the system Python 3.9 here, as /opt/aswfbuilder/bin
# isn't on PATH yet, so name Python 3.11 explicitly. QtWebEngine silently
# skips itself when html5lib is missing from the Python it finds.
python3.11 -m ensurepip --upgrade

# There is a package called python3-html5lib through yum/dnf but it installs
# for the system Python - which is not the same one that it used by downstream projects.
python3.11 -m pip install html5lib
