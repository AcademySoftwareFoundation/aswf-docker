# syntax=docker/dockerfile:1.10
# check=skip=InvalidDefaultArgInFrom
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# "Global" ARGs
ARG ASWF_ORG
ARG ASWF_CCACHE_VERSION
ARG ASWF_CONAN_VERSION
ARG ASWF_CONAN_REMOTE
ARG ASWF_CONAN_PYTHON_VERSION
ARG ASWF_VFXPLATFORM_VERSION
ARG ASWF_VFXPLATFORM_MINOR_VERSION
ARG ASWF_CLANG_VERSION
ARG ASWF_CUDA_VERSION
ARG ASWF_OPTIX_VERSION
ARG ASWF_DTS_VERSION
ARG ASWF_DTS_PREFIX
ARG ASWF_NINJA_VERSION
ARG ASWF_BASEOS_VERSION
ARG ASWF_BASEOS_IMAGE

#################### ci-conan-package-builder ####################
# Packages are built in the ci-baseos-gl-conan image of the release they
# belong to (e.g. 2027.4), never a previous release's.
FROM ${ASWF_ORG}/ci-baseos-gl-conan:${ASWF_VFXPLATFORM_VERSION}.${ASWF_VFXPLATFORM_MINOR_VERSION} AS ci-conan-package-builder

ARG ASWF_ORG
ARG ASWF_CCACHE_VERSION
ARG ASWF_CONAN_PROFILE
ARG ASWF_CONAN_CHANNEL
ARG ASWF_CONAN_VERSION
ARG ASWF_CONAN_REMOTE
ARG ASWF_CONAN_PYTHON_VERSION
ARG ASWF_CONAN_BUILD_MISSING
# Conan remote policy for conan create, e.g. "--no-remote" (local builds:
# local Conan cache only) or "--remote aswf" (GitHub Actions) -- see
# utils.resolve_conan_remote().
ARG ASWF_CONAN_REMOTE_ARGS
ARG ASWF_CONAN_PUSH
# When set, the build runs this script instead of `conan create` below, and
# writes its stdout to /aswf-build-order.json for ci-conan-graph-output to
# pick up -- see buildorder.py. Built entirely in Python (a `conan
# aswf-export` of every recipe the profile can reach + a single `conan graph
# build-order` call); the Dockerfile only ever runs it verbatim, never
# constructs it.
ARG ASWF_CONAN_GRAPH_SCRIPT
# Unique per run (set by both buildorder.py and builder.py), so BuildKit never
# replays a cached result of the RUNs below. Its layer cache keys a RUN on its
# command, ARGs and bind-mounted sources -- never on --mount=type=cache
# contents -- so with unchanged recipes/settings it would otherwise replay:
# a stale build order after the Conan cache changed, or a `conan create` the
# build plan decided must run (--force-rebuild after a system library change,
# packages missing from an evicted cache). A changed ARG value forces the RUNs
# to execute; don't use --no-cache/no-cache-filter for this instead, since
# that also gives the RUN fresh, empty cache mounts that replace the shared
# aswf-conan-cache and aswf-ccache, discarding every locally built package.
ARG ASWF_CONAN_NONCE
# Conan's -v level for conan create/upload (see buildlog.resolve_conan_verbosity()):
# "notice" on GitHub Actions keeps the log short enough for its live view, while
# still showing compiler and build system output.
ARG ASWF_CONAN_VERBOSITY
# The git state this build comes from (utils.git_provenance()), which the
# hook_aswf_provenance Conan hook records in each built package's metadata
# (not its package_id), for the SBOMs aswf_deploy writes into images. Read by
# the hook from the RUN environment, so ARGs are enough: nothing needs them
# as ENV.
ARG ASWF_GIT_SHA
ARG ASWF_GIT_DIRTY
ARG ASWF_GIT_DIFF_HASH
ARG ASWF_CUDA_VERSION
ENV ASWF_CUDA_VERSION=${ASWF_CUDA_VERSION}
ARG ASWF_OPTIX_VERSION
ENV ASWF_OPTIX_VERSION=${ASWF_OPTIX_VERSION}
ARG ASWF_DTS_VERSION
ENV ASWF_DTS_VERSION=${ASWF_DTS_VERSION}
ARG ASWF_DTS_PREFIX
ENV ASWF_DTS_PREFIX=${ASWF_DTS_PREFIX}
ARG ASWF_CONAN_HOME
ARG ASWF_PKG_NAME
ARG ASWF_PKG_ORG
ARG ASWF_PKG_VERSION
ARG ASWF_NINJA_VERSION
ENV ASWF_NINJA_VERSION=${ASWF_NINJA_VERSION}
ARG ASWF_CLANG_VERSION
ENV ASWF_CLANG_VERSION=${ASWF_CLANG_VERSION}
ARG ASWF_CPYTHON_VERSION
ENV ASWF_CPYTHON_VERSION=${ASWF_CPYTHON_VERSION}
ARG ASWF_PYTHON_MAJOR_MINOR_VERSION
ENV ASWF_PYTHON_MAJOR_MINOR_VERSION=${ASWF_PYTHON_MAJOR_MINOR_VERSION}
ARG ASWF_NUMPY_VERSION
ENV ASWF_NUMPY_VERSION=${ASWF_NUMPY_VERSION}
ARG ASWF_CMAKE_VERSION
ENV ASWF_CMAKE_VERSION=${ASWF_CMAKE_VERSION}
ARG ASWF_CCACHE_VERSION
ENV ASWF_CCACHE_VERSION=${ASWF_CCACHE_VERSION}
ARG ASWF_PYBIND11_VERSION
ENV ASWF_PYBIND11_VERSION=${ASWF_PYBIND11_VERSION}
ARG ASWF_BOOST_VERSION
ENV ASWF_BOOST_VERSION=${ASWF_BOOST_VERSION}
ARG ASWF_QT_VERSION
ENV ASWF_QT_VERSION=${ASWF_QT_VERSION}
ARG ASWF_BLOSC_VERSION
ENV ASWF_BLOSC_VERSION=${ASWF_BLOSC_VERSION}
ARG ASWF_GLEW_VERSION
ENV ASWF_GLEW_VERSION=${ASWF_GLEW_VERSION}
ARG ASWF_GLFW_VERSION
ENV ASWF_GLFW_VERSION=${ASWF_GLFW_VERSION}
ARG ASWF_ONETBB_VERSION
ENV ASWF_ONETBB_VERSION=${ASWF_ONETBB_VERSION}
ARG ASWF_MD4C_VERSION
ENV ASWF_MD4C_VERSION=${ASWF_MD4C_VERSION}
ARG ASWF_FREETYPE_VERSION
ENV ASWF_FREETYPE_VERSION=${ASWF_FREETYPE_VERSION}

# These are a bit of a circular dependency, but ci-conan-package-builder
# is also used to build vfx packages

ARG ASWF_IMATH_VERSION
ENV ASWF_IMATH_VERSION=${ASWF_IMATH_VERSION}
ARG ASWF_OPENEXR_VERSION
ENV ASWF_OPENEXR_VERSION=${ASWF_OPENEXR_VERSION}
ARG ASWF_OPENSUBDIV_VERSION
ENV ASWF_OPENSUBDIV_VERSION=${ASWF_OPENSUBDIV_VERSION}
ARG ASWF_PARTIO_VERSION
ENV ASWF_PARTIO_VERSION=${ASWF_PARTIO_VERSION}
ARG ASWF_PTEX_VERSION
ENV ASWF_PTEX_VERSION=${ASWF_PTEX_VERSION}
ARG ASWF_OIIO_VERSION
ENV ASWF_OIIO_VERSION=${ASWF_OIIO_VERSION}

ARG ASWF_EXPAT_VERSION
ENV ASWF_EXPAT_VERSION=${ASWF_EXPAT_VERSION}

ENV ASWF_CONAN_ROOT=/opt/conan \
    CCACHE_DIR=/tmp/ccache \
    CONAN_NON_INTERACTIVE=1

# Clang needs to know where DTS gcc lives, with newer Conan generators
# the generate() method doesn't seem to have access to build/host env vars
# set in profile or on the conan command line.
ENV GCC_INSTALL_PREFIX=/opt/rh/${ASWF_DTS_PREFIX}-${ASWF_DTS_VERSION}/root/usr
# Different version for --gcc-install-dir
ENV GCC_INSTALL_TRIPLET=${GCC_INSTALL_PREFIX}/lib/gcc/x86_64-redhat-linux/${ASWF_DTS_VERSION}

# With "conan create --profile" we no longer need to set a default profile
ENV CONAN_HOME=${ASWF_CONAN_HOME}/.conan2

# In case we have a Conan Center Index style config.yaml to support different
# recipes per package.
ENV ASWF_PKG_DIR=${ASWF_CONAN_HOME}/recipes/${ASWF_PKG_NAME}
ENV ASWF_PKG_YML=${ASWF_PKG_DIR}/config.yml

# When you want to delete a specific package from the cache, use * for all packages
#RUN --mount=type=cache,id=aswf-conan-cache,sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=cache,id=aswf-ccache,sharing=locked,target=${CCACHE_DIR} \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
#    conan cache clean "fmt/*"  --source --build --download --temp --backup-sources && \
#    conan remove --confirm "fmt/*"

# When you want to list the package versions found in the cache
#RUN --mount=type=cache,id=aswf-conan-cache,sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=cache,id=aswf-ccache,sharing=locked,target=${CCACHE_DIR} \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
#    conan list

# When you want to generate an HTML dependency graph
#RUN --mount=type=cache,id=aswf-conan-cache,sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=cache,id=aswf-ccache,sharing=locked,target=${CCACHE_DIR} \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
#    conan graph info \
#      --profile:all "${ASWF_CONAN_HOME}"/.conan2/profiles/"${ASWF_CONAN_PROFILE}" \
#      --name "${ASWF_PKG_NAME}" \
#      --version "${ASWF_PKG_VERSION}" \
#      --user "${ASWF_PKG_ORG}" \
#      --channel "${ASWF_CONAN_CHANNEL}" \
#      --format html \
#      --out-file ${ASWF_CONAN_HOME}/d/${ASWF_PKG_NAME}_conandeps.html \
#      "${ASWF_PKG_DIR}"/$(if [[ -f "${ASWF_PKG_YML}" ]] ; then yq '.versions["'"${ASWF_PKG_VERSION}"'"].folder' "${ASWF_PKG_YML}" ; fi)

RUN --mount=type=cache,id=aswf-conan-cache,sharing=locked,target=${ASWF_CONAN_HOME}/d \
    --mount=type=cache,id=aswf-ccache,sharing=locked,target=${CCACHE_DIR} \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
    if [ -n "${ASWF_CONAN_GRAPH_SCRIPT}" ] ; then \
      eval "${ASWF_CONAN_GRAPH_SCRIPT}" > /aswf-build-order.json ; \
    else \
      conan create \
        -v"${ASWF_CONAN_VERBOSITY:-status}" \
        ${ASWF_CONAN_BUILD_MISSING} \
        ${ASWF_CONAN_REMOTE_ARGS} \
        --profile:all "${ASWF_CONAN_HOME}"/.conan2/profiles/"${ASWF_CONAN_PROFILE}" \
        --name "${ASWF_PKG_NAME}" \
        --version "${ASWF_PKG_VERSION}" \
        --user "${ASWF_PKG_ORG}" \
        --channel "${ASWF_CONAN_CHANNEL}" \
        "${ASWF_PKG_DIR}"/$(if [[ -f "${ASWF_PKG_YML}" ]] ; then yq '.versions["'"${ASWF_PKG_VERSION}"'"].folder' "${ASWF_PKG_YML}" ; fi) ; \
    fi

# Upload build to repository if called for. Only this step gets the Artifactory
# credentials: downloads are anonymous, so the recipes and upstream build systems
# run by conan create above never see them.
RUN --mount=type=cache,id=aswf-conan-cache,sharing=locked,target=${ASWF_CONAN_HOME}/d \
    --mount=type=cache,id=aswf-ccache,sharing=locked,target=${CCACHE_DIR} \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
    --mount=type=secret,id=conan_login_username,env=CONAN_LOGIN_USERNAME \
    --mount=type=secret,id=conan_password,env=CONAN_PASSWORD \
    if [ -n "${ASWF_CONAN_PUSH}" ] ; then \
      conan upload -v"${ASWF_CONAN_VERBOSITY:-status}" --remote "${ASWF_PKG_ORG}" "${ASWF_PKG_NAME}"/"${ASWF_PKG_VERSION}"@"${ASWF_PKG_ORG}"/"${ASWF_CONAN_CHANNEL}" ;\
    else \
      echo "conan upload of package ${ASWF_PKG_NAME} skipped" ; \
    fi

#################### ci-conan-graph-output ####################
# Extracts the JSON file produced by ci-conan-package-builder's
# ASWF_CONAN_GRAPH_SCRIPT branch above, for `docker buildx bake
# --set=*.target=ci-conan-graph-output --set=*.output=type=local,dest=...`
# to copy onto the host (see buildorder.py). type=local exports a stage's
# entire final filesystem, so this stays a minimal scratch stage rather
# than exporting ci-conan-package-builder's whole rootfs. Never built for
# a normal `conan create` bake call, since that targets
# ci-conan-package-builder directly and this stage isn't in its dependency
# chain.
FROM scratch AS ci-conan-graph-output
COPY --from=ci-conan-package-builder /aswf-build-order.json /aswf-build-order.json
