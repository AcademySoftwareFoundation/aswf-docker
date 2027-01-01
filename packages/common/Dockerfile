# syntax=docker/dockerfile:1.10
# check=skip=InvalidDefaultArgInFrom
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Builds a Conan package. The Conan steps are in conan_package.sh: this
# Dockerfile only provides the build environment, the ci-baseos-gl-conan image
# of the package's release, and mounts the Conan cache, settings and recipes.
# Versions come from the image's ENVs (DTS, CUDA, Python...) and the Conan
# profile (packages), not from ARGs here, so they can't drift apart.

ARG ASWF_ORG
ARG ASWF_VFXPLATFORM_VERSION
ARG ASWF_VFXPLATFORM_MINOR_VERSION

#################### ci-conan-package-builder ####################
# Packages are built in the ci-baseos-gl-conan image of the release they
# belong to (e.g. 2027.4), never a previous release's.
FROM ${ASWF_ORG}/ci-baseos-gl-conan:${ASWF_VFXPLATFORM_VERSION}.${ASWF_VFXPLATFORM_MINOR_VERSION} AS ci-conan-package-builder

# Each VFX Platform year has a Conan cache of its own, the cache mount with
# id=aswf-conan-cache-<year> (e.g. aswf-conan-cache-2027) in the RUNs below:
# Conan's SQLite database of a cache can't be used by more than one Conan
# process at once, which sharing=locked ensures, so builds for different
# years don't have to wait for each other (issue #345). Packages are never
# shared between years anyway, each release having its own Conan channel.
# The ccache cache (id=aswf-ccache) is shared by all years, and by builds
# running at the same time (sharing=shared): ccache is made for concurrent
# use, by the parallel compiles of a build.
ARG ASWF_VFXPLATFORM_VERSION
# Where the Conan cache, settings and recipes are mounted.
ARG ASWF_CONAN_HOME

# The package to build (not set for ASWF_CONAN_GRAPH_SCRIPT runs), and the
# Conan profile and channel of its release.
ARG ASWF_PKG_NAME
ARG ASWF_PKG_VERSION
# Also read by the Conan profiles.
ARG ASWF_PKG_ORG
ARG ASWF_CONAN_PROFILE
ARG ASWF_CONAN_CHANNEL
ARG ASWF_CONAN_BUILD_MISSING
# Conan remote policy for conan create, e.g. "--no-remote" (local builds:
# local Conan cache only) or "--remote aswf" (GitHub Actions) -- see
# utils.resolve_conan_remote().
ARG ASWF_CONAN_REMOTE_ARGS
ARG ASWF_CONAN_PUSH
# Conan's -v level for conan create/upload (see buildlog.resolve_conan_verbosity()):
# "notice" on GitHub Actions keeps the log short enough for its live view, while
# still showing compiler and build system output.
ARG ASWF_CONAN_VERBOSITY
# When set, the build runs this script instead of `conan create`, and writes
# its stdout to /aswf-build-order.json for ci-conan-graph-output to pick up --
# see buildorder.py. Built entirely in Python (a `conan aswf-export` of every
# recipe the profile can reach + a single `conan graph build-order` call);
# conan_package.sh only ever runs it verbatim, never constructs it.
ARG ASWF_CONAN_GRAPH_SCRIPT
# Unique per run (set by both buildorder.py and builder.py), so BuildKit never
# replays a cached result of the RUNs below. Its layer cache keys a RUN on its
# command, ARGs and bind-mounted sources -- never on --mount=type=cache
# contents -- so with unchanged recipes/settings it would otherwise replay:
# a stale build order after the Conan cache changed, or a `conan create` the
# build plan decided must run (--force-rebuild after a system library change,
# packages missing from an evicted cache). A changed ARG value forces the RUNs
# to execute; don't use --no-cache/no-cache-filter for this instead, since
# that also gives the RUN fresh, empty cache mounts that replace the year's
# aswf-conan-cache-<year> and the shared aswf-ccache, discarding every
# locally built package of the year.
ARG ASWF_CONAN_NONCE
# The git state this build comes from (utils.git_provenance()), which the
# hook_aswf_provenance Conan hook records in each built package's metadata
# (not its package_id), for the SBOMs aswf_deploy writes into images.
ARG ASWF_GIT_SHA
ARG ASWF_GIT_DIRTY
ARG ASWF_GIT_DIFF_HASH

# Build ARGs are in the environment of RUNs, where conan_package.sh, Conan,
# the recipes and the hooks read them: none needs to be an ENV.

# When you want to delete a specific package from the cache, use * for all packages
#RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    CONAN_HOME=${ASWF_CONAN_HOME}/.conan2 conan cache clean "fmt/*" --source --build --download --temp --backup-sources && \
#    CONAN_HOME=${ASWF_CONAN_HOME}/.conan2 conan remove --confirm "fmt/*"

# When you want to list the package versions found in the cache
#RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    CONAN_HOME=${ASWF_CONAN_HOME}/.conan2 conan list

# When you want to generate an HTML dependency graph
#RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=${ASWF_CONAN_HOME}/d \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
#    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
#    --mount=type=bind,target=/tmp/conan_package.sh,source=packages/common/conan_package.sh \
#    CONAN_HOME=${ASWF_CONAN_HOME}/.conan2 conan graph info \
#      --profile:all "${ASWF_CONAN_HOME}"/.conan2/profiles/"${ASWF_CONAN_PROFILE}" \
#      --name "${ASWF_PKG_NAME}" \
#      --version "${ASWF_PKG_VERSION}" \
#      --user "${ASWF_PKG_ORG}" \
#      --channel "${ASWF_CONAN_CHANNEL}" \
#      --format html \
#      --out-file ${ASWF_CONAN_HOME}/d/${ASWF_PKG_NAME}_conandeps.html \
#      "$(/tmp/conan_package.sh folder)"

RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=${ASWF_CONAN_HOME}/d \
    --mount=type=cache,id=aswf-ccache,sharing=shared,target=${CCACHE_DIR} \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/recipes,source=packages/conan/recipes \
    --mount=type=bind,target=/tmp/conan_package.sh,source=packages/common/conan_package.sh \
    if [ -n "${ASWF_CONAN_GRAPH_SCRIPT}" ] ; then \
      /tmp/conan_package.sh graph > /aswf-build-order.json ; \
    else \
      /tmp/conan_package.sh create ; \
    fi

# Upload build to repository if called for. Only this step gets the Artifactory
# credentials: downloads are anonymous, so the recipes and upstream build systems
# run by conan create above never see them.
RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=${ASWF_CONAN_HOME}/d \
    --mount=type=bind,rw,target=${ASWF_CONAN_HOME}/.conan2,source=packages/conan/settings \
    --mount=type=bind,target=/tmp/conan_package.sh,source=packages/common/conan_package.sh \
    --mount=type=secret,id=conan_login_username,env=CONAN_LOGIN_USERNAME \
    --mount=type=secret,id=conan_password,env=CONAN_PASSWORD \
    /tmp/conan_package.sh upload

#################### ci-conan-graph-output ####################
# Extracts the JSON file produced by ci-conan-package-builder's
# ASWF_CONAN_GRAPH_SCRIPT branch above, for `docker buildx bake
# --set=*.target=ci-conan-graph-output --set=*.output=type=local,dest=...`
# to copy onto the host (see buildorder.py). type=local exports a stage's
# entire final filesystem, so this stage stays a minimal scratch stage rather
# than exporting ci-conan-package-builder's whole rootfs. Never built for
# a normal `conan create` bake call, since that targets
# ci-conan-package-builder directly and this stage isn't in its dependency
# chain.
FROM scratch AS ci-conan-graph-output
COPY --from=ci-conan-package-builder /aswf-build-order.json /aswf-build-order.json
