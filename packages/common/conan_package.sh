#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# The Conan steps of a package build, run by the RUNs of
# packages/common/Dockerfile in the ci-baseos-gl-conan image of the package's
# release, with the Conan cache, the Conan settings and the recipes mounted.
#
# Usage: conan_package.sh graph|create|upload|folder
#   graph   run ASWF_CONAN_GRAPH_SCRIPT (see buildorder.py), its output on stdout
#   create  conan create the package
#   upload  conan upload the package, if ASWF_CONAN_PUSH is set (else skipped)
#   folder  print the package's recipe folder
#
# Its inputs are environment variables: the ARGs of packages/common/Dockerfile
# (build ARGs are in the environment of RUNs), and the ENVs of the
# ci-baseos-gl-conan image (CCACHE_DIR, ASWF_DTS_PREFIX,
# ASWF_DTS_VERSION, ASWF_CUDA_VERSION, ASWF_PYTHON_MAJOR_MINOR_VERSION...),
# which the recipes and Conan read too.

set -euo pipefail

: "${ASWF_CONAN_HOME:?}"

# The Conan settings are mounted there, see packages/common/Dockerfile.
export CONAN_HOME=${ASWF_CONAN_HOME}/.conan2
export CONAN_NON_INTERACTIVE=1
# Where the DTS gcc lives, for clang's --gcc-install-dir and PySide's
# shiboken: their generate() methods don't see build/host environment
# variables set in the profile or on the conan command line.
export GCC_INSTALL_PREFIX=/opt/rh/${ASWF_DTS_PREFIX}-${ASWF_DTS_VERSION}/root/usr
export GCC_INSTALL_TRIPLET=${GCC_INSTALL_PREFIX}/lib/gcc/x86_64-redhat-linux/${ASWF_DTS_VERSION}

verbosity=-v${ASWF_CONAN_VERBOSITY:-status}

# Every action but graph builds one package (graph has no ASWF_PKG_*).
check_package_args() {
    : "${ASWF_PKG_NAME:?}" "${ASWF_PKG_VERSION:?}" "${ASWF_PKG_ORG:?}"
    : "${ASWF_CONAN_CHANNEL:?}" "${ASWF_CONAN_PROFILE:?}"
}

# The recipe folder: a Conan Center Index style config.yml maps each version
# to a subfolder.
recipe_folder() {
    local dir=${ASWF_CONAN_HOME}/recipes/${ASWF_PKG_NAME}
    if [[ -f ${dir}/config.yml ]]; then
        echo "${dir}/$(yq '.versions["'"${ASWF_PKG_VERSION}"'"].folder' "${dir}/config.yml")"
    else
        echo "${dir}"
    fi
}

case ${1:-} in
graph)
    # Built entirely in Python (buildorder.py), only ever run verbatim.
    eval "${ASWF_CONAN_GRAPH_SCRIPT:?}"
    ;;
create)
    check_package_args
    # shellcheck disable=SC2086 # Both hold several arguments, or none.
    conan create "${verbosity}" \
        ${ASWF_CONAN_BUILD_MISSING:-} \
        ${ASWF_CONAN_REMOTE_ARGS:-} \
        --profile:all "${CONAN_HOME}/profiles/${ASWF_CONAN_PROFILE}" \
        --name "${ASWF_PKG_NAME}" \
        --version "${ASWF_PKG_VERSION}" \
        --user "${ASWF_PKG_ORG}" \
        --channel "${ASWF_CONAN_CHANNEL}" \
        "$(recipe_folder)"
    ;;
upload)
    # Also run (skipped) after graph, the last step of the stage it exports.
    if [[ -n ${ASWF_CONAN_PUSH:-} ]]; then
        check_package_args
        conan upload "${verbosity}" --remote "${ASWF_PKG_ORG}" \
            "${ASWF_PKG_NAME}/${ASWF_PKG_VERSION}@${ASWF_PKG_ORG}/${ASWF_CONAN_CHANNEL}"
    else
        echo "conan upload of package ${ASWF_PKG_NAME:-} skipped"
    fi
    ;;
folder)
    check_package_args
    recipe_folder
    ;;
*)
    echo "Usage: $0 graph|create|upload|folder" >&2
    exit 2
    ;;
esac
