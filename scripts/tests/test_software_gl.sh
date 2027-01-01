#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Software OpenGL test of the ci-vfxall images (issue #493, prototype for
# the #431 release gate): runs software_gl/check_software_gl.sh in each image,
# then prints a pass/fail table. The checks render with the distribution's
# Mesa, through OSMesa, through GLX on a virtual X server (usdrecord, Storm)
# and through an off-screen EGL context without an X server, and load OSL and OpenVDB AX, which link our LLVM, into the same
# process as Mesa's llvmpipe and its LLVM, in both load orders. Images must
# exist locally, unless PULL=1 pulls them first.
#
# Usage: scripts/tests/test_software_gl.sh [tag ...]
#   e.g. scripts/tests/test_software_gl.sh 2027-clang22.5
# Environment:
#   ASWF_ORG  image org (default aswftesting)
#   PULL      1 to docker pull each <org>/ci-vfxall:<tag> first (default 0)
#   JOBS      containers run at once (default 4)
#   LOG_DIR   where logs and results go (default
#             ./build-script-logs/software-gl): a log per tag, results.tsv
#             and results.md
# Exits 1 if a check failed or no image was found.
# The default tags are each year's image whose clang matches the LLVM OSL
# and OpenVDB AX were built with.

set -uo pipefail

ASWF_ORG=${ASWF_ORG:-aswftesting}
PULL=${PULL:-0}
JOBS=${JOBS:-4}
LOG_DIR=${LOG_DIR:-build-script-logs/software-gl}
TAGS=("$@")
if [[ ${#TAGS[@]} -eq 0 ]]; then
    TAGS=(2023-clang15.9 2024-clang17.13 2025-clang18.12 2026-clang20.10 2027-clang22.5)
fi
if [[ $PULL != 0 && $PULL != 1 ]]; then
    echo "PULL must be 0 or 1, not: $PULL" >&2
    exit 2
fi
CHECKS_DIR=$(cd "$(dirname "$0")/software_gl" && pwd)
mkdir -p "$LOG_DIR"

run_check() {
    # run_check <tag>: the checks' files go in on stdin rather than through a
    # bind mount, so nothing needs relabelling for SELinux.
    local tag=$1
    local log="$LOG_DIR/$tag.log" start=$SECONDS
    tar -C "$CHECKS_DIR" -c . | docker run --rm -i --init --pull never \
        "$ASWF_ORG/ci-vfxall:$tag" bash -c \
        "mkdir /tmp/software_gl && tar -C /tmp/software_gl -x &&
         /tmp/software_gl/check_software_gl.sh" > "$log" 2>&1
    local status=$?
    echo "=== $(date '+%F %T') $tag: exit $status in $((SECONDS - start))s (log: $log)"
}

runnable=()
for tag in "${TAGS[@]}"; do
    image="$ASWF_ORG/ci-vfxall:$tag"
    if [[ $PULL == 1 ]]; then
        echo "=== $(date '+%F %T') pulling $image"
        docker pull --quiet "$image" > /dev/null || echo "=== $image pull failed"
    fi
    if ! docker image inspect "$image" > /dev/null 2>&1; then
        echo "=== $image not found locally, skipping"
        continue
    fi
    runnable+=("$tag")
    rm -f "$LOG_DIR/$tag.log"
    while [[ $(jobs -rp | wc -l) -ge $JOBS ]]; do
        wait -n
    done
    echo "=== $(date '+%F %T') $tag"
    run_check "$tag" &
done
wait

# One row per tag, a column per check, from the RESULT lines.
CHECKS=(no-aswf-mesa no-aswf-glvnd build osmesa-present osmesa osl-ax-then-osmesa
    osmesa-first glx egl usdrecord usdrecord-osl-ax)
RESULTS="$LOG_DIR/results.tsv"
printf 'tag\tcheck\tresult\n' > "$RESULTS"
{
    echo
    echo "Software OpenGL results ($ASWF_ORG/ci-vfxall)"
    echo
    header="| tag |"
    rule="|---|"
    for check in "${CHECKS[@]}" "OSMesa LLVM" "GLX renderer" "EGL renderer"; do
        header+=" $check |"
        rule+="---|"
    done
    echo "$header"
    echo "$rule"
    for tag in "${runnable[@]}"; do
        log="$LOG_DIR/$tag.log"
        row="| $tag |"
        for check in "${CHECKS[@]}"; do
            result=$(sed -n "s/^RESULT $check //p" "$log" | tail -1)
            # A check which didn't run (e.g. the container failed) fails.
            row+=" ${result:-FAIL} |"
            printf '%s\t%s\t%s\n' "$tag" "$check" "${result:-FAIL}" >> "$RESULTS"
        done
        row+=" $(sed -n 's/^INFO osmesa-llvm //p' "$log" | tail -1) |"
        row+=" $(sed -n 's/^INFO glx-renderer //p' "$log" | tail -1) |"
        row+=" $(sed -n 's/^INFO egl-renderer //p' "$log" | tail -1) |"
        echo "$row"
    done
} | tee "$LOG_DIR/results.md"
echo
echo "Per-check results: $RESULTS"
if [[ ${#runnable[@]} -eq 0 ]] || grep -q $'\tFAIL$' "$RESULTS"; then
    exit 1
fi
