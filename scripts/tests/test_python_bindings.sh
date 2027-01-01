#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Python bindings test of the ci-vfxall images (a candidate for the #431
# release gate): runs python_bindings/check_python_bindings.py in each image,
# which imports the Python bindings of every package whose recipe builds
# them (the image's SBOM says which packages and versions it has), then
# prints a pass/fail table. Images must exist locally, unless PULL=1 pulls
# them first.
#
# Usage: scripts/tests/test_python_bindings.sh [tag ...]
#   e.g. scripts/tests/test_python_bindings.sh 2027-clang22.5
# Environment:
#   ASWF_ORG  image org (default aswftesting)
#   PULL      1 to docker pull each <org>/ci-vfxall:<tag> first (default 0)
#   JOBS      containers run at once (default 4)
#   LOG_DIR   where logs and results go (default
#             ./build-script-logs/python-bindings): a log per tag,
#             results.tsv and results.md
# Exits 1 if a check failed or no image was found.
# The default tags are every clang variant of each year's image: OSL and
# PySide are built for each clang.

set -uo pipefail

ASWF_ORG=${ASWF_ORG:-aswftesting}
PULL=${PULL:-0}
JOBS=${JOBS:-4}
LOG_DIR=${LOG_DIR:-build-script-logs/python-bindings}
TAGS=("$@")
if [[ ${#TAGS[@]} -eq 0 ]]; then
    TAGS=(2023-clang14.9 2023-clang15.9 2024-clang16.13 2024-clang17.13
        2025-clang18.12 2025-clang19.12 2026-clang19.10 2026-clang20.10
        2027-clang21.5 2027-clang22.5)
fi
if [[ $PULL != 0 && $PULL != 1 ]]; then
    echo "PULL must be 0 or 1, not: $PULL" >&2
    exit 2
fi
CHECKER="$(cd "$(dirname "$0")/python_bindings" && pwd)/check_python_bindings.py"
mkdir -p "$LOG_DIR"

run_check() {
    # run_check <tag>: the checker goes in on stdin rather than through a
    # bind mount, so nothing needs relabelling for SELinux. -I keeps the
    # checker itself out of the environment it tests; the imports it runs
    # use the image's python3 as a user would.
    local tag=$1
    local log="$LOG_DIR/$tag.log" start=$SECONDS
    docker run --rm -i --init --pull never "$ASWF_ORG/ci-vfxall:$tag" \
        python3 -I - < "$CHECKER" > "$log" 2>&1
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

# One row per tag, a column per check, from the RESULT lines; then the
# INFO line of every failed check.
CHECKS=(cpython-stdlib numpy imath imathnumpy OpenEXR PyOpenColorIO OpenImageIO
    oslquery MaterialX pxr rawtoaces PySide)
RESULTS="$LOG_DIR/results.tsv"
printf 'tag\tcheck\tresult\n' > "$RESULTS"
{
    echo
    echo "Python bindings results ($ASWF_ORG/ci-vfxall)"
    echo
    header="| tag |"
    rule="|---|"
    for check in "${CHECKS[@]}"; do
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
        echo "$row"
    done
    failures=$(awk -F'\t' '$3 == "FAIL" {print $1, $2}' "$RESULTS")
    if [[ -n $failures ]]; then
        echo
        echo "Failures:"
        echo
        while read -r tag check; do
            info=$(sed -n "s/^INFO $check //p" "$LOG_DIR/$tag.log" | tail -1)
            echo "- $tag $check: ${info:-no result, see $LOG_DIR/$tag.log}"
        done <<< "$failures"
    fi
} | tee "$LOG_DIR/results.md"
echo
echo "Per-check results: $RESULTS"
if [[ ${#runnable[@]} -eq 0 ]] || grep -q $'\tFAIL$' "$RESULTS"; then
    exit 1
fi
