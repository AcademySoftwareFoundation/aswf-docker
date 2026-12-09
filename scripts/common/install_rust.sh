#!/usr/bin/env bash
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Install the Rust toolchain ASWF_RUST_VERSION with rustup, instead of the
# distro's rust and cargo RPMs: those follow the distro's Rust version, and
# link the distro's shared libLLVM, which LD_LIBRARY_PATH resolves to the
# ASWF build in /usr/local/lib when the sonames match (e.g. Rocky 9.9's
# rust-1.97.1 needs llvm-libs 22.1, missing targets our clang 22 doesn't
# build). rustup's toolchains carry their own LLVM.
#
# Toolchains go in RUSTUP_HOME and the rustup, cargo and rustc proxies in
# CARGO_HOME/bin, which the image puts on PATH. CARGO_HOME is only set here:
# at run time cargo keeps its registry and build caches in ~/.cargo, so any
# user can run it.

set -ex

: "${ASWF_RUST_VERSION:?ASWF_RUST_VERSION must be set}"
: "${RUSTUP_HOME:?RUSTUP_HOME must be set}"
: "${CARGO_HOME:?CARGO_HOME must be set}"

RUSTUP_INIT_URL=https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init

tmpdir=$(mktemp -d)
curl --proto '=https' --fail --location --output "$tmpdir/rustup-init" "$RUSTUP_INIT_URL"
curl --proto '=https' --fail --location --output "$tmpdir/rustup-init.sha256" "$RUSTUP_INIT_URL.sha256"
echo "$(cut -d ' ' -f 1 "$tmpdir/rustup-init.sha256")  $tmpdir/rustup-init" | sha256sum --check
chmod +x "$tmpdir/rustup-init"

"$tmpdir/rustup-init" -y \
    --no-modify-path \
    --profile minimal \
    --default-toolchain "${ASWF_RUST_VERSION}"
rm -rf "$tmpdir"

# Let every user read the toolchains (rustup creates them for the
# installing user).
chmod -R a+rX "$RUSTUP_HOME" "$CARGO_HOME"

"$CARGO_HOME/bin/rustc" --version
"$CARGO_HOME/bin/cargo" --version
