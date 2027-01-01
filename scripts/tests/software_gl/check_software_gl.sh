#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Runs inside a ci-vfxall image (as root), from test_software_gl.sh: checks
# software OpenGL rendering with the distribution's Mesa, through OSMesa, GLX
# and EGL, and that the image's LLVM users (OSL, OpenVDB AX) and Mesa's llvmpipe,
# with LLVM of its own, work in one process (issue #493). Prints a
# "RESULT <check> PASS|FAIL|SKIP" line per check, "INFO <name> <value>"
# lines for the summary, and exits 1 if a check failed.

set -uo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
failed=0

result() {
    # result <check> <command...>: runs the command, prints its RESULT line
    local check=$1
    shift
    echo "--- $check: $*"
    if "$@"; then
        echo "RESULT $check PASS"
    else
        echo "RESULT $check FAIL"
        failed=1
    fi
}

# shellcheck disable=SC2329 # called through result()
glx_renderer() {
    # The GLX renderer string on a virtual X server, e.g. "llvmpipe (LLVM
    # 22.1.8, 256 bits)"; fails if GLX doesn't work or isn't llvmpipe.
    local renderer
    renderer=$(xvfb-run -a glxinfo -B 2>&1 | sed -n 's/^OpenGL renderer string: //p')
    echo "GLX renderer: ${renderer:-none}"
    [[ $renderer == llvmpipe* ]]
}

# shellcheck disable=SC2329 # called through result()
egl_renderer() {
    # The OpenGL renderer of an off-screen EGL context, without an X server
    # (as OpenColorIO's GPU tests use); fails if EGL doesn't work or isn't
    # llvmpipe.
    local output renderer
    gcc -O1 "$HERE/egl_renderer.c" -o "$WORK/egl_renderer" -lEGL -lOpenGL || return 1
    output=$("$WORK/egl_renderer" 2>&1)
    echo "$output"
    renderer=$(sed -n 's/^OpenGL renderer: //p' <<< "$output")
    echo "INFO egl-renderer ${renderer:-none}"
    [[ $renderer == llvmpipe* ]]
}

# shellcheck disable=SC2329 # called through result()
render_cube() {
    # render_cube <image> [<LD_PRELOAD>]: renders cube.usda (a red cube on a
    # light background) with usdrecord and Storm, and checks the image is red
    local image=$1 preload=${2:-} stats
    (cd "$WORK" && xvfb-run -a env ${preload:+LD_PRELOAD="$preload"} usdrecord \
        --camera /World/Camera --imageWidth 64 "$HERE/cube.usda" "$image") || return 1
    # e.g. "    Stats Avg: 239.06 81.87 81.87 239.06 (of 255)"
    stats=$(oiiotool "$WORK/$image" --printstats | sed -n 's/^ *Stats Avg: //p')
    echo "average RGBA: $stats"
    awk -v r="$(cut -d' ' -f1 <<< "$stats")" -v g="$(cut -d' ' -f2 <<< "$stats")" \
        'BEGIN { exit !(r - g > 100) }'
}

OSMESA=/usr/lib64/libOSMesa.so.8

# Images before 2023.9, 2024.13, 2025.12, 2026.10 and 2027.5 shipped a Mesa
# build of their own in /usr/local/lib, ahead of the distribution's.
# shellcheck disable=SC2329 # called through result()
no_aswf_mesa() {
    local path found=0
    for path in /usr/local/lib/libOSMesa.so* /usr/local/lib/libglapi.so* /usr/local/lib/dri; do
        if [[ -e $path ]]; then
            echo "found $path"
            found=1
        fi
    done
    [[ $found -eq 0 ]]
}
result no-aswf-mesa no_aswf_mesa

# Images before 2023.9, 2024.13, 2025.12, 2026.10 and 2027.5 also shipped a
# libglvnd build of their own in /usr/local/lib, forced into every process by
# /etc/ld.so.preload, ahead of the distribution's (issue #540).
# shellcheck disable=SC2329 # called through result()
no_aswf_glvnd() {
    local path found=0
    for path in /etc/ld.so.preload /usr/local/lib/libGL.so* /usr/local/lib/libEGL.so* \
        /usr/local/lib/libGLdispatch.so*; do
        if [[ -e $path ]]; then
            echo "found $path"
            found=1
        fi
    done
    [[ $found -eq 0 ]]
}
result no-aswf-glvnd no_aswf_glvnd

# The OpenUSD Python modules: in site-packages from 2027, in
# /usr/local/lib/python before.
python3 -c 'import pxr' 2> /dev/null || export PYTHONPATH=/usr/local/lib/python

# OpenVDB AX is only built from 2025 (OpenVDB 12).
AX_STEP=() AX_FLAGS=() AX_LIBS=() AX_PRELOAD=""
if [[ -e /usr/local/lib/libopenvdb_ax.so ]]; then
    AX_STEP=(ax) AX_FLAGS=(-DHAVE_AX) AX_LIBS=(-lopenvdb_ax -lopenvdb -ltbb)
    AX_PRELOAD=:/usr/local/lib/libopenvdb_ax.so
fi
result build g++ -std=c++17 -O1 "${AX_FLAGS[@]}" -I/usr/local/include \
    "$HERE/llvm_coexistence.cpp" -o "$WORK/llvm_coexistence" -L/usr/local/lib \
    -loslcomp -loslexec "${AX_LIBS[@]}" -lOpenImageIO -lOpenImageIO_Util -lImath -ldl

# OSMesa is a compat package frozen at Mesa 25.0 on EL9 and EL10 (upstream
# removed it in 25.1): when it's gone, this fails and the OSMesa checks are
# skipped, rather than each failing on its own.
result osmesa-present test -e "$OSMESA"
if [[ -e $OSMESA ]]; then
    echo "INFO osmesa-llvm $(ldd "$OSMESA" | awk '/libLLVM/ { print $3 }')"
    result osmesa "$WORK/llvm_coexistence" "osmesa=$OSMESA"
    # Our LLVM (OSL, AX) loaded first, then Mesa's with OSMesa.
    result osl-ax-then-osmesa "$WORK/llvm_coexistence" osl "${AX_STEP[@]}" "osmesa=$OSMESA"
    # Mesa's LLVM loaded first.
    result osmesa-first env LD_PRELOAD="$OSMESA" \
        "$WORK/llvm_coexistence" "osmesa=$OSMESA" osl "${AX_STEP[@]}"
else
    echo "INFO osmesa-llvm no $OSMESA"
    for check in osmesa osl-ax-then-osmesa osmesa-first; do
        echo "RESULT $check SKIP"
    done
fi

result glx glx_renderer
echo "INFO glx-renderer $(xvfb-run -a glxinfo -B 2>&1 | sed -n 's/^OpenGL renderer string: //p')"
result egl egl_renderer
result usdrecord render_cube cube.png
# Our LLVM loaded first into usdrecord, then the GLX driver's.
result usdrecord-osl-ax render_cube cube-osl.png "/usr/local/lib/liboslexec.so$AX_PRELOAD"

exit $failed
