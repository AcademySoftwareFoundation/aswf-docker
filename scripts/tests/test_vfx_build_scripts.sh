#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Prototype for issue #431: runs each package image's
# /usr/local/aswf/build_<name>.sh for every VFX Platform year, once with the
# version baked into the image (ASWF_<PKG>_VERSION) and once with the latest
# version, then prints a pass/fail table. Images must exist locally, unless
# PULL=1 pulls them first. TAG_OVERRIDE below picks other tags than <year>
# where needed.
#
# Usage: scripts/tests/test_vfx_build_scripts.sh [image ...]
#   e.g. scripts/tests/test_vfx_build_scripts.sh oiio osl
#   released images: ASWF_ORG=aswf PULL=1 scripts/tests/test_vfx_build_scripts.sh
# Environment:
#   ASWF_ORG  image org (default aswftesting)
#   PULL      1 to docker pull each <org>/ci-<image>:<year> before testing it
#             (default 0: only use local images)
#   YEARS     years to test (default "2023 2024 2025 2026 2027")
#   LOG_DIR   where build logs and results go (default ./build-script-logs):
#             a log per build, results.tsv, results.txt (aligned) and
#             results.md

set -uo pipefail

ASWF_ORG=${ASWF_ORG:-aswftesting}
read -r -a YEARS <<< "${YEARS:-2023 2024 2025 2026 2027}"
LOG_DIR=${LOG_DIR:-build-script-logs}
PULL=${PULL:-0}
if [[ $PULL != 0 && $PULL != 1 ]]; then
    echo "PULL must be 0 or 1, not: $PULL" >&2
    exit 2
fi

# image name -> "build script name:version variable". Leaves out the images
# without a single package build script (common, baseos-gl-conan, base,
# baseqt, vfxall, moonray) and openrv (degraded, no build_openrv.sh).
declare -A SCRIPTS=(
    [imath]="imath:ASWF_IMATH_VERSION"
    [materialx]="materialx:ASWF_MATERIALX_VERSION"
    [moonray]="moonray:ASWF_MOONRAY_VERSION"
    [ocio]="ocio:ASWF_OPENCOLORIO_VERSION"
    [oiio]="oiio:ASWF_OPENIMAGEIO_VERSION"
    [opencue]="opencue:ASWF_OPENCUE_VERSION"
    [openexr]="openexr:ASWF_OPENEXR_VERSION"
    [openapv]="openapv:ASWF_OPENAPV_VERSION"
    [openfx]="openfx:ASWF_OPENFX_VERSION"
    [openpgl]="openpgl:ASWF_OPENPGL_VERSION"
    [openqmc]="openqmc:ASWF_OPENQMC_VERSION"
    [openvdb]="openvdb:ASWF_OPENVDB_VERSION"
    [osl]="osl:ASWF_OSL_VERSION"
    [otio]="otio:ASWF_OPENTIMELINEIO_VERSION"
    [rawtoaces]="rawtoaces:ASWF_RAWTOACES_VERSION"
    [rez]="rez:ASWF_REZ_VERSION"
    [usd]="usd:ASWF_OPENUSD_VERSION"
)
IMAGE_ORDER=(imath openapv openexr openfx openpgl openqmc ocio oiio opencue rez rawtoaces usd otio materialx osl openvdb)

# Latest versions to test in every year: hard coded from the 2027 pins in
# versions.yaml. Edit to try newer upstream releases.
declare -A LATEST=(
    [imath]="3.2.3"
    [materialx]="1.39.5"
    [moonray]="3.6.0.1"
    [ocio]="2.6.0"
    [oiio]="3.2.3.0"
    [opencue]="1.37.0"
    [openexr]="3.5.5"
    [openapv]="1.1.4.0"
    [openfx]="1.5.1"
    [openpgl]="0.7.1"
    [openqmc]="0.7.1"
    [openvdb]="14.0.0"
    [osl]="1.16.2.0"
    [otio]="0.18.1"
    [rawtoaces]="2.3.0"
    [rez]="3.5.0"
    [usd]="26.08"
)

# Tag to test instead of <year>, per image and year. A per-clang image's
# <year> tag is its last listed clang, which isn't always the clang a package
# was built with: in 2025, ci-osl:2025 is clang 19, but OSL, OIIO and
# OpenVDB AX there link LLVM 18 (ASWF_OSL_CLANG_MAJOR_VERSION is 18).
declare -A TAG_OVERRIDE=(
    [osl,2025]="2025-clang18"
)

image_tag() {
    # image_tag <image> <year>
    echo "$ASWF_ORG/ci-$1:${TAG_OVERRIDE[$1,$2]:-$2}"
}

if [[ $# -gt 0 ]]; then
    IMAGE_ORDER=("$@")
fi
for image in "${IMAGE_ORDER[@]}"; do
    if [[ -z "${SCRIPTS[$image]:-}" ]]; then
        echo "Unknown image: $image (known: ${!SCRIPTS[*]})" >&2
        exit 2
    fi
done

mkdir -p "$LOG_DIR"
RESULTS="$LOG_DIR/results.tsv"
printf 'image\tyear\tkind\tversion\tresult\tseconds\tlog\n' > "$RESULTS"

declare -A RESULT

# Stop everything on Ctrl-C, still printing the table of what ran.
interrupted=0
trap 'interrupted=1' INT

run_build() {
    # run_build <image> <year> <kind> <version>
    local image=$1 year=$2 kind=$3 version=$4
    local script=${SCRIPTS[$image]%%:*} var=${SCRIPTS[$image]#*:}
    local tag
    tag=$(image_tag "$image" "$year")
    local log="$LOG_DIR/$image-$year-$kind-$version.log"
    local start=$SECONDS result
    echo "=== $(date '+%F %T') ${tag#"$ASWF_ORG/"} $kind $var=$version (log: $log)"
    if docker run --rm --init --pull never \
        -e DOWNLOADS_DIR=/tmp \
        -e "$var=$version" \
        "$tag" "/usr/local/aswf/build_$script.sh" > "$log" 2>&1; then
        result=PASS
    else
        result=FAIL
    fi
    [[ $interrupted -eq 1 ]] && result=ABORTED
    local seconds=$((SECONDS - start))
    echo "    $result in ${seconds}s"
    RESULT[$image,$year,$kind]="$result"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$image" "$year" "$kind" "$version" \
        "$result" "$seconds" "$log" >> "$RESULTS"
}

declare -A BAKED
for year in "${YEARS[@]}"; do
    for image in "${IMAGE_ORDER[@]}"; do
        [[ $interrupted -eq 1 ]] && break 2
        tag=$(image_tag "$image" "$year")
        var=${SCRIPTS[$image]#*:}
        if [[ $PULL == 1 ]]; then
            echo "=== $(date '+%F %T') pulling $tag"
            if ! docker pull --quiet "$tag" > /dev/null; then
                [[ $interrupted -eq 1 ]] && break 2
                echo "=== $tag pull failed, skipping"
                RESULT[$image,$year,baked]="pull failed"
                RESULT[$image,$year,latest]="pull failed"
                continue
            fi
        fi
        if ! docker image inspect "$tag" > /dev/null 2>&1; then
            echo "=== $tag not found locally, skipping"
            RESULT[$image,$year,baked]="no image"
            RESULT[$image,$year,latest]="no image"
            continue
        fi
        # Record which image was tested: the year tag moves with each release.
        digest=$(docker image inspect -f '{{join .RepoDigests " "}}' "$tag")
        echo "    ${digest:-no registry digest (local build)}"
        # Read from the image config: running printenv in the container would
        # also capture the CUDA entrypoint's banner.
        baked=$(docker image inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$tag" \
            | sed -n "s/^$var=//p")
        if [[ -z "$baked" ]]; then
            echo "=== $tag doesn't set $var, skipping its baked version"
            RESULT[$image,$year,baked]="no version"
        else
            BAKED[$image,$year]=$baked
            run_build "$image" "$year" baked "$baked"
        fi
        [[ $interrupted -eq 1 ]] && break 2
        if [[ "$baked" == "${LATEST[$image]}" ]]; then
            RESULT[$image,$year,latest]="same"
        else
            run_build "$image" "$year" latest "${LATEST[$image]}"
        fi
    done
done

# Markdown table: one row per image, a baked/latest column pair per year.
{
    echo
    echo "Build script results ($ASWF_ORG, latest = 2027 pins)"
    echo
    header="| image | latest |"
    rule="|---|---|"
    for year in "${YEARS[@]}"; do
        header+=" $year | $year latest |"
        rule+="---|---|"
    done
    echo "$header"
    echo "$rule"
    for image in "${IMAGE_ORDER[@]}"; do
        row="| $image | ${LATEST[$image]} |"
        for year in "${YEARS[@]}"; do
            baked=${RESULT[$image,$year,baked]:-not run}
            [[ -n "${BAKED[$image,$year]:-}" ]] && baked="$baked (${BAKED[$image,$year]})"
            row+=" $baked | ${RESULT[$image,$year,latest]:-not run} |"
        done
        echo "$row"
    done
} | tee "$LOG_DIR/results.md"

# results.tsv stays tab separated for tools; results.txt lines it up for
# reading.
column -t -s $'\t' "$RESULTS" > "$LOG_DIR/results.txt"
echo
echo "Per-run results: $RESULTS (aligned: $LOG_DIR/results.txt)"
