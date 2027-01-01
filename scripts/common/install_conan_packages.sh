#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Installs the Conan packages of an image, listed in
# ${ASWF_INSTALL_PREFIX}/conanfile.txt, into ${ASWF_INSTALL_PREFIX} with the
# aswf_deploy deployer (packages/conan/settings/extensions/deployers), which
# also writes the image's SBOM to ${ASWF_INSTALL_PREFIX}/aswf/sbom.cdx.json.
# Run by the RUN of ci-image-dockerfile.jinja2 installing them, with the
# image's build ARGs in its environment.
#
# Usage: install_conan_packages.sh <image name> <SBOM name>
#   <image name>: the image's own package (e.g. openexr for ci-openexr), not
#                 installed, as the image is for building it (but its
#                 visible=False requirements are)
#   <SBOM name>:  the SBOM's subject, e.g. ci-openexr/2027.4

set -euo pipefail

image_name=$1
sbom_name=$2

# e.g. "--remote aswf", or "--no-remote" for local builds (see
# aswfdocker's utils.conan_remote_args()).
read -ra remote_args <<< "${ASWF_CONAN_REMOTE_ARGS}"

remote=true
if [[ "${ASWF_CONAN_REMOTE_ARGS}" == "--no-remote" ]]; then
    remote=false
fi

graph=$(mktemp --suffix=.json)
trap 'rm -f "${graph}"' EXIT
graph_info() {
    conan graph info "${ASWF_INSTALL_PREFIX}" \
        --profile:all "${ASWF_CONAN_PROFILE}" \
        "${remote_args[@]}" \
        --format=json > "${graph}"
}
graph_info

# Conan doesn't pass visible=False requirements on to the image's
# conanfile.txt, so we add the ones the image needs (see
# cmd_aswf_invisible_requires.py):
# - those of the package the image is for, needed to build it
#   (e.g. nanobind for openimageio)
# - those that are shared libraries, needed at runtime by the packages
#   the image installs (e.g. glew for opencolorio's tools)
invisible=$(conan aswf-invisible-requires "${graph}" --package "${image_name}")
if [[ -n "${invisible}" ]]; then
    printf '%s\n' "${invisible}" >> "${ASWF_INSTALL_PREFIX}/conanfile.txt"
    if [[ "${remote}" == true ]]; then
        graph_info
    fi
fi

# conan install doesn't download package metadata, which holds the build
# provenance aswf_deploy records in the image SBOM, so packages coming from
# a remote are first downloaded with it.
if [[ "${remote}" == true ]]; then
    conan aswf-download-metadata "${graph}" \
        "${remote_args[@]}" \
        --metadata aswf_provenance.json
fi

conan install "${ASWF_INSTALL_PREFIX}" \
    --profile:all "${ASWF_CONAN_PROFILE}" \
    "${remote_args[@]}" \
    --deployer aswf_deploy \
    --deployer-folder "${ASWF_INSTALL_PREFIX}" \
    --conf user.aswf:exclude_package="${image_name}" \
    --conf user.aswf:sbom_name="${sbom_name}"
