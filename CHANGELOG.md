# Changelog

All notable changes to this project will be documented in this file.

# 2027-01-01

Updated 2023.9 2024.13 2025.12 2026.10 2027.5 images

- All Releases

  - New images for ASWF projects, latest version used for every year:
    - [ci-openapv](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/276) for OpenAPV 1.1.4.0
    - [ci-openqmc](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/283) for OpenQMC 0.7.1
    - [ci-openpgl](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/342) for OpenPGL 0.7.1
  - ci-common, ci-baseos-gl-conan: fix the EGL and GL pkg-config files
  - Conan packages updated from the upstream Conan Center Index recipes, with local cleanups applied along the way
    - some packages updated to their latest version for all years to pick up important security fixes: zlib 1.4 (now
built with the `common` group), zstd 1.6.0, lz4 1.11.1, jasper 4.2.9, libjxl 0.13.0, OpenJPH 0.33.0, HarfBuzz 15.2.0,
md4c 0.5.3, new libspng 0.7.4
  - libtiff is now a full build (version 4.7.2) for all years instead of a wrapper around the distro version, which allows
current OpenImageIO to build on EL 8 based images
  - Requirements a recipe declares with `visible=False` (e.g. nanobind for OpenImageIO 3.2) are now installed in the
images that build that package, so they don't need to be listed in `image.yaml` (glew removed from ci-ocio). All DSOs
required to run binaries built by a package are included in the images.
  - All ci-openexr and ci-otio images include pybind11 to support building newer versions
  - Fix broken Python bindings which couldn't be imported, test script `scripts/tests/test_python_bindings.sh` to avoid
future regressions:
    - OpenEXR 3.2-3.4 (2024-2026), rawtoaces (all years) and OpenUSD 23.08-26.03 (2023-2026) are now found in Python's
site-packages, with no `PYTHONPATH` setting
    - MaterialX (all years): the MaterialX package in site-packages is now complete, with its scripts in `site-packages/MaterialX/_scripts`
    - OpenImageIO 2.5 (2024), and OSL 1.14 and 1.15 (2025-2026), build their Python bindings again
  - [Executables and shared libraries no longer have RPATH/RUNPATH entries](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/325)
pointing into the Conan cache of the machine which built them (only `$ORIGIN`-relative entries are kept): libraries are
found through `LD_LIBRARY_PATH`, as before
  - Libraries no longer link libraries they don't use (libpython, Tk, X11, OpenSSL, OpenGL)
    - possibly breaking: software built against the images which relied on these RPATHs or extra libraries to find or
link a library it uses must now link that library itself
  - [OpenGL](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/540): libglvnd and the OpenGL and EGL
headers now come from the distribution (libglvnd 1.3.4 instead of 1.7.0 built from source into `/usr/local`), and
`/etc/ld.so.preload` no longer loads libGL and libEGL into every process
  - CUDA: `LIBRARY_PATH` includes `/usr/local/cuda/lib64/stubs`, as in the nvidia/cuda devel images, so builds can link
against libcuda (`-lcuda`) without an NVIDIA driver
  - LLVM libraries renamed with an `-aswf` suffix (e.g. `libLLVM.so.22.1` is now `libLLVM.so.22.1-aswf`, `libLLVM-22.so`
is now `libLLVM-22-aswf.so`) and given their own symbol version, to [stop them clashing with the distro's LLVM used by Mesa](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/493)
    - binaries which link LLVM need to be rebuilt; `libLLVM.so` is still there to link against, but builds which use `-lLLVM-22` need to change
    - `llvm-config --version` and, from clang 18 on, `clang --version` report the suffix too (e.g. `22.1.8-aswf`)
    - LLVM assertions, enabled by mistake, are now off
  - The OpenVDB Conan package's `OpenVDB::openvdb` CMake target no longer includes OpenVDB AX (use `OpenVDB::openvdb_ax`), so OpenImageIO and OpenUSD no longer link LLVM through it
  - Software OpenGL uses the distribution's Mesa again, which no longer clashes with our LLVM: the Mesa build (`libOSMesa`,
`swrast_dri.so`) in `/usr/local/lib` is removed, and the 2023-2026 images install `mesa-dri-drivers`,
fixing GLX (e.g. `xvfb-run usdrecord`) there
    - OSMesa users get the distribution's `/usr/lib64/libOSMesa.so.8`; drop any `LIBGL_DRIVERS_PATH=/usr/local/lib/dri` setting
  - README documents which images match the [LLVM version packages are built against](README.md#llvm-versions)

- 2023.9
  - Qt and PySide 5.15.18 to 5.15.19, Qt with backported CVE fixes
  - CMake 3.31.12, LibRaw 0.21.5b
  - zlib 1.3.2 to 1.4, zstd 1.5.6 to 1.6.0, lz4 1.10.0 to 1.11.1, jasper 4.2.5 to 4.2.9, libjxl 0.11.1 to 0.13.0, OpenJPH
0.32.0 to 0.33.0, HarfBuzz 11.0.1 to 15.2.0, md4c 0.4.8 to 0.5.3, libtiff 4.0.9 to 4.7.2, new libspng 0.7.4

- 2024.13, 2025.12
  - Qt and PySide 6.5.6 to 6.5.11, Qt with backported CVE fixes
  - Python 3.11.17 to 3.11.18
  - CMake 3.31.12, LibRaw 0.21.5b
  - zlib 1.3.2 to 1.4, zstd 1.5.6 to 1.6.0, lz4 1.10.0 to 1.11.1, jasper 4.2.5 to 4.2.9, libjxl 0.11.1 to 0.13.0, OpenJPH
0.32.0 to 0.33.0, HarfBuzz 11.0.1 to 15.2.0, md4c 0.4.8 to 0.5.3, libtiff 4.0.9 to 4.7.2, new libspng 0.7.4

- 2026.10
  - Qt and PySide 6.8.3 to 6.8.6, Qt with backported CVE fixes
  - Python 3.13.17 to 3.13.18
  - clang 20.1.8, CMake 4.0.7, expat 2.11.0, libdeflate 1.27, libultrahdr 2.0.2, LibRaw 0.21.5b
  - zlib 1.3.2 to 1.4, zstd 1.5.7 to 1.6.0, lz4 1.10.0 to 1.11.1, jasper 4.2.5 to 4.2.9, libjxl 0.11.1 to 0.13.0, OpenJPH
0.32.0 to 0.33.0, HarfBuzz 11.0.1 to 15.2.0, md4c 0.5.2 to 0.5.3, libtiff 4.0.9 to 4.7.2, new libspng 0.7.4
  - NCCL runtime and devel libraries now correctly match CUDA 12.9.2 (2.27.3)

- 2027.5
  - OSL 1.15.9.0 to [1.16.2.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/529)
  - Qt and PySide 6.8.3 to 6.8.6, Qt with backported CVE fixes
  - Python 3.13.17 to 3.13.18
  - clang 22.1.8, CMake 4.5.1, nanobind 3.1.0, pybind11 3.1.0, meson 1.12.1, b2 5.6.1, fmt 12.2.1, expat 2.11.0,
libdeflate 1.27, libjpeg-turbo 3.2.1, LibRaw 0.22.3, libultrahdr 2.0.2
  - zlib 1.3.2 to 1.4, zstd 1.5.7 to 1.6.0, lz4 1.10.0 to 1.11.1, libjxl 0.12.0 to 0.13.0, OpenJPH 0.32.0 to 0.33.0,
HarfBuzz 14.2.1 to 15.2.0, libtiff 4.4.0 to 4.7.2, new libspng 0.7.4
  - NCCL runtime and devel libraries now correctly match CUDA 13.1.2 (2.29.3)

- Build and release infrastructure updates
  - aswfdocker requires [Python 3.11](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/499) or newer,
[Ruff](https://docs.astral.sh/ruff/) replaces black (formatting) and pylint (linting), and SonarCloud imports Ruff's findings
  - [GitHub Actions workflow lockfile](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/520):
actions are referenced by version tag and locked to a commit SHA in `.github/workflows/actions.lock`, checked on every push and pull request
  - [ShellCheck](https://www.shellcheck.net/) runs on all shell scripts as a pre-commit hook, every finding fixed
    - downloads in scripts only use HTTPS (`curl --proto '=https'`), redirects included
  - [Clearer build logs](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/519): `>>>>` progress markers
with dependency levels and timings, build start and end lines, collapsible groups on GitHub Actions, shorter Conan output there
  - [docker-builds.yml](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/521) is now a quick (~15 min)
build check of the ci-baseos-gl-conan image and a few packages for 2026 and 2027
  - `aswfdocker conandiff --merge --dry-run` previews upstream recipe merges, and warns about versions an upstream merge would drop
  - `aswfdocker conandiff --merge` records the upstream commit it merged from in the manifest, even with conflicts to resolve
(`--no-update-manifest` to opt out), and a pre-commit hook rejects merge conflict markers
  - Local image builds reinstall their Conan packages when the packages of their release in the local Conan cache changed,
instead of reusing the cached install of older packages; `aswfdocker build -t IMAGE --force-reinstall-packages` reinstalls them
regardless, and `--force-rebuild`, previously ignored for images, rebuilds every step of the images (recording when in their
`io.aswf.docker.rebuild-generation` label)
  - Conan [test packages](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/268):
    - all Conan packages (except system wrappers and the dependency-only opencue and moonray packages) now have a test package
    - more of them check that libraries work, not just link: OSL compiles a shader and reads its parameters back,
OpenVDB AX runs an expression, PySide runs a QCoreApplication, plus aces_container and partio
    - the test packages of packages building Python bindings check that the bindings load correctly
  - `scripts/tests/test_software_gl.sh` checks software OpenGL rendering (OSMesa, GLX with `usdrecord`, off-screen EGL)
in the ci-vfxall images, with OSL and OpenVDB AX loaded in the same process as Mesa's LLVM
  - [Each VFX Platform year has a Conan cache of its own](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/345)
in local builds, so package builds for different years no longer wait for each other; all years share the ccache cache
  - ci-common, ci-baseos-gl-conan, ci-opencue: dnf package metadata cached in a BuildKit cache mount, kept out of images
  - [hadolint](https://github.com/hadolint/hadolint) checks Dockerfiles as a pre-commit hook, every finding fixed or
ignored with its reason (`.hadolint.yaml`)

# 2026-12-04

Updated 2023.8 2024.12 2025.11 2026.9 2027.4 images

- All Releases
  - Build and release improvements from 2026-11-27
    - full Conan SBOM in /usr/local/aswf/sbom.cdx.json
  - ci-openexr: [add Zstd](https://github.com/AcademySoftwareFoundation/openexr/pull/2907) so OpenEXR 3.5 and newer can be built in 2023-2026 images
  - ci-openexr: add OpenJPH so OpenEXR 3.4 and newer can be built in 2023-2025 images without falling back to their vendored copy
  - ci-opencue: Rust 1.97.1 installed with rustup and pinned in versions.yaml (`ASWF_RUST_VERSION`) instead of the distro's
    rust / cargo RPMs, whose Rocky 9.9 build loads the ASWF libLLVM from /usr/local/lib and fails
  - ci-rez: set `ASWF_REZ_VERSION` so /usr/local/aswf/build_rez.sh works

- 2025.11
  - OpenEXR 3.3.14 to [3.3.17](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/505)

- 2026.9
  - OpenEXR 3.4.16 to [3.4.19](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/505)
  - OpenImageIO 3.1.18.1 to [3.1.20.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/500)
  - OSL 1.15.7.0 to [1.15.9.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/502)

- 2027.4
  - OpenEXR 3.5.2 to [3.5.5](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/505)
  - OpenImageIO 3.2.1.1 to [3.2.3.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/500)
  - OSL 1.15.7.0 to [1.15.9.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/502)
  - rawtoaces 2.2.2 to [2.3.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/507)
  - Rez 3.4.0 to [3.5.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/506)
  - OpenVDB 13.1.0 to [14.0.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/509)
    - VFX 2027 images are now feature complete with all specified versions, drop the "draft" tag
    - 14.0.0 drops Boost, Blosc and log4cplus as dependencies and adds Zstd

# 2026-11-27

- Build and release infrastructure updates
  - aswfdocker [uses Conan's dependency graph to determine build order](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/386)
instead of hand-maintained build levels in versions.yaml
    - package groups collapsed to `common`, `base1`, `base2`, `base3` and `vfx`, image groups `vfx1`-`vfx3` merged into `vfx`
    - packages with up-to-date builds are skipped, `--force-rebuild` forces a rebuild (bypassing the BuildKit cache), `--target-to` / `--target-from` select part of a group
    - a package is rebuilt whenever any of its dependencies changes (version, recipe or patches), transitively
    - never use package builds from Conan Center Index, glu recipe vendored
  - Single version per VFX Platform year for every image: `ci-common:2027-clang22` instead of `ci-common:7-clang22`,
`ci-common` and `ci-baseos-gl-conan` keep additional legacy tags for 2023-2027
    - [`ci-packages` removed from versions.yaml](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/310), 2019-2022 and CentOS 7 support removed
    - Conan packages built in per-release channels (e.g. `vfx2027_4`), so a new release (minor version) never reuses the previous release's packages
  - Images include a [CycloneDX SBOM](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/275) of their Conan packages
in `/usr/local/aswf/sbom.cdx.json`, attached to each image's GitHub release
    - release builds record the git SHA each Conan package was built from
  - Release process moved to GitHub Actions workflows started by `aswfdocker release`, no more GitHub web UI or `gh` CLI needed
    - `release-packages.yml` builds and uploads Conan packages to Artifactory, without creating GitHub releases
    - `release-images.yml` builds and pushes images to Docker Hub, publishing draft GitHub releases created by `aswfdocker release`
    - `aswfdocker release --full-release` (`release-all.yml`) releases every package and image of the given years in dependency order
    - [fine-grained GitHub token](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/498) with minimal permissions supported and documented
  - GitHub Actions hardening
    - Artifactory uploads and Docker Hub pushes only allowed from GitHub Actions, from commits on a branch of the repository
    - secrets scoped to the steps using them, minimal workflow permissions, no dev dependencies in jobs holding release credentials
    - [zizmor](https://github.com/zizmorcore/zizmor) security audit and [jactionlint](https://github.com/jdx/jactionlint) correctness checks added to pre-commit
    - GitHub runner disk cleanup updated for Ubuntu 26.04.1, and only run when needed
  - Developer documentation updated, including [adding a new Conan recipe](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/482)

# 2026-10-26

Updated 2023.7 2024.11 2025.10 2026.8 2027.3 images

- All releases
  - Don't generate invalid CMake ALIAS targets when adding MaterialX libraries to OpenUSD pxrConfig.cmake
  - Avoid leaking Conan internal definitions in OpenUSD CMake config
  - Build [our own libOSMesa.so](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/493)
linked against the correct libLLVM.so to avoid cases where our own libLLVM.so and the system installed one
both get loaded at the same time. For 2023-2026 images this also includes libglapi.so and dri/swrast_dri.so. This is used to support
OpenUSD software rendering benchmarks.
    - meson no longer a system wrapper, newer version is needed to build mesa
    - libdrm wrapper exports system installed version
  - ci-otio now include minizip-ng
  - uv 0.11.8 to 0.13.5 and certifi 2024.7.4 to 2026.10.23 to address [CA certificate compromise](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/491).
pip always installs latest.

- 2023.7
  - Install working CMake config for OneTBB 2020.3
  - Python 3.10.20 to 3.10.22 (last 3.10.x release, addresses multiple CVEs)
  - Zlib 1.3.1 to 1.3.2 to get CMake config to support OpenVDB / c-blosc CMake configs (pre 1.3.2 Zlib did not provide CMake config)

- 2024.11
  - Install working CMake config for OneTBB 2020.3
  - Python 3.11.15 to 3.11.17 (multiple CVEs)
  - Zlib 1.3.1 to 1.3.2 to get CMake config to support OpenVDB / c-blosc CMake configs (pre 1.3.2 Zlib did not provide CMake config)

- 2025.10
  - Python 3.11.15 to 3.11.17 (multiple CVEs)
  - Zlib 1.3.1 to 1.3.2 to get CMake config to support OpenVDB / c-blosc CMake configs (pre 1.3.2 Zlib did not provide CMake config)

- 2026.8
  - Python 3.13.14 to 3.13.17 (multiple CVEs)
  - Zlib 1.3.1 to 1.3.2 to get CMake config to support OpenVDB / c-blosc CMake configs (pre 1.3.2 Zlib did not provide CMake config)

- 2027.3
  - Python 3.13.14 to 3.13.17 (multiple CVEs)
  - OpenSubdiv 3.7.0 to 3.8.0 for VFX Platform 2027
  - OpenVDB 13.0.0 to 13.1.0, closer to 14.0.0 for VFX Platform 2027

# 2026-09-19

- All releases
  - c-cblosc correctly built against separate snappy and zstd packages
  - ci-opencue modernized, opencue dependencies-only Conan package [#314](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/314)
  - libOSMesa rpath set to avoid conflicts between system LLVM libraries and our own: libLLVM 17 / vfx2024 or libLLVM 21 / vfx2027
  - OpenVDB [exports CMake config to allow OpenUSD pxrConfig.cmake to find it](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/480)
    - Update zlib, c-blosc, log4cplus CMake configs to work with OpenVDB CMake config
  - OpenVDB builds nanovdb
  - OpenVDB builds no longer [disable delayed-loading](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/488)
  - OpenUSD pxrConfig.cmake works around lack of MateriaLX:: prefix in MaterialX CMake config 
  - [docker-builds.yml GHA workflow builds 2027](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/474)
  - GHA workflow actions updated to latest pinned versions
  - Embreee 4.2.0 to 4.3.3 for Moonray
  - OSL recipe preserves share directory and shader assets
  - ci-vfxall images [include Rez build](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/476)

- 2023.6 releases
  - OpenJPH 0.24.5 to 0.32.0 to support building latest OpenEXR 3.5.x

- 2024.10 releases
  - OpenJPH 0.24.5 to 0.32.0 to support building latest OpenEXR 3.5.x

- 2025.9 releases
  - OpenJPH 0.24.5 to 0.32.0 to support building latest OpenEXR 3.5.x

- 2026.7 releases
  - OpenEXR [3.4.15 to 3.4.16](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/485)
  - OpenImageIO 3.1.16.0 to [3.1.18.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/466)
  - OpenJPH 0.24.5 to 0.32.0 to support building latest OpenEXR 3.5.x
  - OSL 1.15.6.0 to [1.15.7.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/475)
  - rawtoaces 2.2.0 to 2.2.2

- 2027.2 releases
  - expat 2.8.2 to 2.8.4
  - fmt 11.2.0 to 12.2.0
  - gtest 1.17.0 to 1.18.0
  - OpenColorIO 2.5.2 to 2.6.0, now VFX Platform 2027 compliant
  - OpenImageIO 3.1.16.0 to 3.2.1.1
    - Python bindings build with nanobind instead of pybind11
    - fmt explicitly not built header-only
  - OpenJPH 0.30.1 to 0.32.0 to support building latest OpenEXR 3.5.x
  - OpenEXR [3.4.15 to 3.5.2](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/485), now VFX Platform 2027 compliant
  - OSL 1.15.6.0 to [1.15.7.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/475)
  - rawtoaces 2.2.0 to 2.2.2

# 2026-09-06

- All releases
  - Re-release ci-moonray images based on correct clang version to match ispc and osl builds
  - Re-release ci-usd and ci-vfxall images to address USD CMake config issues

- 2027.1 releases
  - Re-release all 2027.1 images, downgrading CUDA 13.3.0 to 13.1.2 for compatibility with 590.48.01 NVIDIA driver on current GitHub GPU runners
  - Boost 1.91.0 build now includes CMake config files for header-only system library

# 2026-08-28

- All releases
  - [ispc built from source instead of binary downloads](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/426)
    - tight coupling with LLVM means more versions are required to line up with our supported LLVM versions
    - 2023 : 1.21.0 / LLVM 15
    - 2024 : 1.24.0 / LLVM 17
    - 2025 : 1.26.0 / LLVM 18
    - 2026 : 1.31.0 / LLVM 20
    - 2027 : 1.31.0 / LLVM 22
  - [openimagedenoise build from source instead of binary downloads](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/428). Only the cpu and cuda device plugins are currently being built.
    - disable compute_100 and compute_120 (aka Blackwell) CUDA support in 2.3.3 since in 2023/2024/2025 we have CUDA Toolkit 12.6.3 which is too old
    - 2023 : 2.3.3
    - 2024 : 2.3.3
    - 2025 : 2.5.0
    - 2026 : 2.5.0
    - 2027 : 2.5.0
  - rawtoaces package gets a [test_package](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/268)
  - rawtoaces [builds its tests](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/441)
  - wide character support disabled in log4cplus for Moonray compatibility
  - enable log4cplus when building OpenVDB (log4cplus 2.x.x supports C++ 17)
  - Match OpenSubdiv own CMake targets
  - OpenUSD OSL and OIIO plugins [linked to required DSOs](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/450)
  - Include CLI tools with lua to avoid mismatch with system installed version
- 2024.9 releases
  - OpenEXR 3.2.10 to 3.2.12
- 2025.8 releases
  - OpenEXR 3.3.12 to 3.3.14
- 2026.6 releases
  - Imath 3.2.2 to 3.2.3
  - OpenEXR 3.4.13 to 3.4.15.
  - OpenImageIO 3.1.14.1 to [3.1.16.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/440)
  - OpenShadingLanguage 1.15.5.0 to [1.15.6.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/440)
  - OpenUSD MaterialX shader issues [#454](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/454) and [#455](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/454)
  - rawtoaces 2.1.1 to 2.2.0
- 2027.1 releases
  - b2 5.4.2 to 5.4.3
  - Expat 2.8.1 to 2.8.2
  - Imath 3.2.2 to 3.2.3
  - libjpeg-turbo 3.1.4.1 to 3.2.0
  - libjxl 0.11.2 to 0.12.0
  - libraw 0.22.1 to 0.22.2
  - OpenEXR 3.4.13 to 3.4.15
  - OpenImageIO 3.1.14.1 to [3.1.16.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/440)
  - OpenJPH 0.27.4 to 0.30.1
  - OpenShadingLanguage 1.15.5.0 to [1.15.6.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/440)
  - OneTBB 2023.0.0 to [2023.1.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/460)
  - OpenUSD 26.05 to 26.08
  - OpenUSD MaterialX shader issues [#454](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/454) and [#455](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/454)
  - pugixml 1.15 to 1.16
  - rawtoaces 2.1.1 to 2.2.0

# 2026-08-04

- All releases
  - rework `aswfdocker conandiff` to [track and merge changes from upstream Conan Center Index recipes](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/420)
    - manifest in `packages/conan/recipes/conan-center-index-upstream.json` tracks per-recipe SHA of latest upstream version (instead of polluting individual file headers)
    - `aswfdocker conandiff` displays changes since last recorded SHA
    - `aswfdocker conandiff --merge` performs 3 way merge between upstream and local changes
    - `aswfdocker conandiff --update-manifest` updates local manifest after merging upstream changes
  - merge changes to Conan recipes from upstream Conan Center Index
  - follow up work will remove SHA tracking comments from individual recipe files and local changes to `package()` method to avoid license file conflicts
  - replace `scripts/common/install_conanpackages.sh` shell script with a [custom Python Conan deployer](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/289) in `packages/conan/settings/extensions/deployers/aswf_deploy.py`
    - custom deployer lands files directly in destination instead of two step process
    - adds special handling to avoid conflicts between license files
    - generally faster
  - [better clang/llvm version propagation](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/437)
    - osl, pyside, and openvdb each resolve their own clang/llvm version via a
      `user.aswf:*_clang_ref` Conan profile conf value instead of a Dockerfile-threaded
      environment variable
    - ci-usd's base image now matches OSL's required clang major version
      (`ASWF_OSL_CLANG_MAJOR_VERSION`) instead of the generic per-image default, fixing a
      symlink collision crash in aswf_deploy.py when OSL's clang differs from the one
      already baked into the base image

# 2026-07-05

- All releases
  - tsl-robin-map installs CMake files for outside Conan builds
  - nanobind installs in /usr/local/lib/python3.xx/site-packages/nanobind and [can be found outside Conan](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/399)
  - generated use_conan_python.cmake should help packages to locate Python and development whether they call find_package(Python ...) or find_package(Python3 ...)
  - Imath Python bindings now build
  - OpenEXR Python bindings now build
  - [OIIO Python bindings now build](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/272)
  - rawtoaces images include working nanobind / tsl-robin-map and now build Python bindings

# 2026-06-22

- Draft support for [VFX Platform 2027](https://vfxplatform.com/)
  - base image is now Rocky Linux 9.8 for glibc 2.34
  - CUDA 13.3.0
  - OptiX 9.1.0
  - clang/llvm 21.1.8 / 22.1.7
  - [MaterialX 1.39.5](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/416)
  - OpenUSD 26.05
  - images tagged `draft` / `2027.0` since some packages called for by VFX Platform 2027 only release later in the year
    - OpenColorIO 2.6.x (2027 draft uses 2.5.2)
    - OpenEXR 3.5.x (2027 draft uses 3.4.13)
    - OpenVDB 14.x (2027 draft uses 13.0.0)
    - OpenSubdiv 3.8.x (2027 draft uses 3.7.0)
- All releases
  - Conan 2.26.2 to 2.29.0
  - Sonar Scanner 8.0.1.6346 to 8.1.0.6389
  - Eigen 3.4.0 to 3.4.1 (5.0.x breaks ceres-solver)
  - [ci-ocio images now include openimageio build](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/402)
    - allows OCIO CI to build tools which depend on OIIO
    - OCIO package build keeps OIIO dependency disabled to avoid circular dependency
    - building with -DOCIO_USE_OIIO_FOR_APPS=ON will not work when trying to build a newer OCIO in an older ci-ocio container since bundled OIIO is linked against OCIO DSOs
  - [rawtoaces 2.1.0 to 2.1.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/424)
  - [OpenUSD built using PXR_PYTHON_SHEBANG to avoid leaking Conan cache paths into Python tools](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/423)
  - strip rpath from pre-built OpenImageDenoise DSOs to allow finding our libTBB
- 2023.4 releases
  - [minizip-ng 3.0.10 to 4.0.10 to address invalid hex constant in mz.h which can break downstream consumers](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/401)
    - this requires patching OCIO 2.2.1 for API changes between minizip 3 and 4
  - dowgrade OpenImageDenoise 2.3.3 to 1.2.4 for OneTBB 2020 compatibility
  - [OpenImageIO built with libraw for rawtoaces support](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/400)
- 2024.8 releases
  - OpenEXR 3.2.9 to 3.2.10
  - Python 3.11.13 to 3.11.15
  - dowgrade OpenImageDenoise 2.3.3 to 1.2.4 for OneTBB 2020 compatibility
- 2025.7 releases
  - OpenEXR 3.3.11 to 3.3.12
  - [OpenShadingLanguage 1.14.9.0 to 1.14.11.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/421)
  - Python 3.11.13 to 3.11.15
- 2026.5 releases
  - CUDA 12.9.1 to 12.9.2
  - [OpenColorIO 2.5.1 to 2.5.2](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/394)
  - [OpenEXR 3.4.11 to 3.4.13](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/417)
  - [OpenImageIO 3.1.13.1 to 3.1.14.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/419)
  - [OpenShadingLanguage 1.15.4.0 to 1.15.5.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/421)
  - Python 3.13.12 to 3.13.14

# 2026-06-18

- Initial support for Moonray
  - [Additional Conan packages](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/396)
    - gnutls wrapper
    - embree
    - ispc (wrapper around pre-built download)
    - jsoncpp
    - libcgroup
    - libmicrohttpd
    - lua
    - openimagedenoise
    - ramdom123
    - moonray (dependencies only for now)
  - [ci-moonray image](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/388)
    - includes all dependencies to build Moonray
    - moonray Conan package to be extended to build Moonray for inclusing in ci-vfxall

# 2026-05-19

- All releases
  - Conan profiles [generated from templates and versions.yaml](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/284) to
avoid version mismatches and typos. versions.yaml is now the only source of truth.

# 2026-05-16

Fixes for 2023.3 / 2024.7 / 2025.6 / 2026.4 releases

- All releases
  - Avoid lensfun default lens library path pointing to internal Conan build cache (used by rawtoaces)

- 2023.3 / 2024.7
  - Get rid of Conan internal path in OIIO CMake files, breaks clients of OIIO

- 2023.3 / 2024.7 / 2025.6
  - Update rawtoaces version to 2.1.0 to bring current set of dependencies into all ci-rawtoaces images

# 2026-05-03

2023.3 / 2024.7 / 2025.6 / 2026.4 releases. 2023 update for Conan 2.

- All releases
  - ocio and oiio Conan packages renamed opencolorio and openimageio to [match Conan Center Index](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/387)

- 2023.3
  - Large update to environment, mostly match 2024 except ASWF / VFX Platform:
  - Alembic 1.8.5 to 1.8.8
  - Boost 1.80.0
  - Imath 3.1.9 to 3.1.12 
  - MaterialX 1.38.7
  - OpenColorIO 2.2.1
  - OpenImageIO 2.4.13.0 to 2.4.17.0
  - OpenEXR 3.1.11 to 3.1.13
  - OpenSubDiv 3.5.0 to 3.5.1
  - OpenTimelineIO 0.15
  - OpenUSD 23.05 to 23.08
  - OpenVDB 10.0.1 to 10.1.0
  - OSL 1.12.13.0 to 1.12.14.0
  - PySide 5.15.9 to 5.15.18
  - Python 3.10.11 to 3.10.20
  - Qt 5.15.9 to 5.15.18

- 2024.7
  - Python 3.11.11 to 3.11.15
  - CMake 3.31.7 to 3.31.11
  - Ninja 1.13.1 to 1.13.2
  - Ptex 2.4.2 to 2.4.3
  - OpenImageIO 2.5.19.0 to 2.5.15.1
  - [OpenEXR 3.2.5 to 3.2.9](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/346)
  - [Qt 6 no longer installs in /usr/local top level](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/389)
  - All other updates since 2024.6

- 2025.6
  - Python 3.11.11 to 3.11.15
  - CMake 3.31.7 to 3.31.11
  - Ninja 1.13.1 to 1.13.2
  - [OpenEXR 3.3.7 to 3.3.11](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/346)
  - [OSL 1.14.7.0 to 1.14.9.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/348)
  - [Qt 6 no longer installs in /usr/local top level](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/389)
  - All other updates since 2025.5

- 2026.4
  - Python 3.13.3 to 3.13.12
  - CMake 4.0.2 to 4.0.6
  - Ninja 1.13.1 to 1.13.2
  - [OpenImageIO 3.1.10.0 to 3.1.13.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/344)
  - [OpenEXR 3.4.5 to 3.4.11](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/346)
  - [OpenFX 1.5 to 1.5.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/323)
  - [OSL 1.15.1.0 to 1.15.4.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/348)
  - [Rawtoaces 2.0.0 to 2.1.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/367)
  - [Qt 6 no longer installs in /usr/local top level](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/389)
  - All other updates since 2026.3
 
# 2026-03-31

- All releases
  - [OpenTimelineIO now built as a Conan package](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/231)
    - we previously weren't actually building the C++ components of OTIO, just installing Python prerequisites
    - for now we only build the C++ libraries, need to resolve issue of installation location to also build Python module
  - aswfdocker cleanup
    - since all packages are now built as Conan packages, we remove obsolete support for building packages as container images
    - `aswfdocker build -c / --use-conan` emits a warning about being deprecated
    - `aswfdocker migrate` and `aswfdocker download` emit a warning about being deprecated
    - minimum Python version to run aswfdocker is now Python 3.10, needed for Click 8.3.1
  - [CMake built with SSL support](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/326), can download from https://
- 2026.x (no new container image release yet)
  - [OTIO 0.17.0 to 0.18.1](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/313)

# 2026-03-23

OpenUSD updates and Conan package.

- All releases
  - [OpenUSD now built as a Conan package](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/231)
    - Conan package is named openusd, build container remains ci-usd to avoid breaking existing workflows
    - [additional OpenUSD dependencies enabled](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/262)
      - usdview
      - Python
      - Alembic with hdf5
      - MaterialX (previously enabled)
      - OpenColorIO
      - OpenImageIO
      - OpenShadingLanguage (updates to osl Conan recipe now that OpenUSD requires() it)
      - OpenVDB
      - Ptex
    - Following optional components are not enabled yet due to more complex dependencies
      - Draco
      - Embree
      - Mayapi
      - Renderman
      - Vulkan
  - Document use cases in `README.md`:
    - GitHub Actions
    - GPU Workloads
    - Extracting binaries from images and packages
- 2026.x (no new container image release yet)
  - [OpenUSD 25.08 to 26.03](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/343)

# 2026-03-14

- All releases
  - Conan 2.18.1 to 2.26.2
  - [Replace Pipenv with uv](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/269) for Python dependency management; use `uv sync --all-extras` and `uv run` (see `python/README.md`). Lockfile is `uv.lock`; dependencies are in `pyproject.toml` [project].
  - Update GitHub action versions for [NodeJS 24](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/350)
  - Update some Python dependencies
  - [Enable building iv for OpenImageIO](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/357) to include Qt in ci-oiio, re-release ci-oiio 2026.3 / 2025.5 / 2024.6 images
  - Update and fix [SonarCloud scanning](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/331), excluding vendored Conan recipes from analysis
  - Update Sonar Scanner CLI to 8.0.1.6346
  - Get rid unused build scripts
  - Start addressing warnings from SonarCloud

# 2026-02-24

2024.6 / 2025.5 / 2026.3 releases.

- All releases
  - [clang / llvm now built with dynamic libraries](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/336), significant reduction in image sizes
  - OpenShadingLanguage converted to a Conan package
  - don't set rpath when building imath, OCIO
  - nanobind 2.9.2 (needed by rawtoaces 2.0.0)

- 2025.5
  - OpenEXR 3.3.6 to 3.3.7

- 2026.3
  - Alembic 1.8.8 to 1.8.10
  - [OpenSubdiv 3.6.1 to 3.7.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/328), VFX Platform 2026 calls for OpenSubdiv 3.7.x but this was missed in previous 2026 releases
  - OpenColorIO 2.5.0 to 2.5.1, note that [2.5.1 is not ABI compatible with 2.5.0](https://opencolorio.readthedocs.io/en/latest/releases/ocio_2_5.html#library-version)
  - [MaterialX 1.39.3 to 1.39.4](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/339)
  - [OpenEXR 3.4.3 to 3.4.5](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/322)
  - [OpenImageIO 3.1.6.2 to 3.1.10.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/329)
  - [OpenShadingLanguage 1.14.7.0 to 1.15.1.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/330)
  - [rawtoaces 1.1.0 to 2.0.0](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/324) - Python bindings via nanobind not enabled yet

# 2025-12-06

Re-releasing 2025.5 / 2025.4 / 2026.2 without 1.5GB of Conan download cache bloat.

Also 2026 images use gcc-toolset 14, which no longer has a sudo wrapper preserving PATH / LD_LIBRARY_PATH.
Get rid of calls to sudo which try to run binaries in /usr/local/bin.

# 2025-11-09

2024.5 / 2025.4 / 2026.2 releases. VFX Platform 2026 release is now feature complete.

- All releases
  - Add OpenJPH 0.24.5 package
    - OIIO 3.x in 2025/2026 builds against OpenJPH to handle JPEG-2000 j2c files ([#312](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/312))
  - Add build_XXX.sh in /usr/local and missing env vars to ci-XXX images to help test images ([307](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/307))
  - Separate ci-imath image include Imath dependencies but not Imath itself ([306](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/306))
- 2024.5
  - Update OpenEXR 3.2.4 to 3.2.5 to address potential buffer overflow / use after free issues
- 2025.4
  - Update OpenEXR 3.3.5 to 3.3.6 to address potential buffer overflow / use after free issues
- 2026.2
  - Update OpenVDB 12.1.1 to 13.0.0. VFX Platform 2026 is now feature complete.
  - Update OpenEXR 3.4.2 to 3.4.3 to address potential buffer overflow / user after free issues
  - OpenEXR 3.4.x builds against bundled OpenJPH instead of downloading and building it by itself  ([#298](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/298))

# 2025-10-24

2024.4 / 2025.3 / 2026.1 releases to address issues in the previous set of releases encountered by consumer
ASWF projects. This highlights the need for more thorough testing of non-Conan project builds in the
resulting ci-XXXX images.

- All releases
  - Update rawtoaces 1.1-rc3 to 1.1.0 (no code changes)
  - Re-enable building LLVM's compiler-rt, OSL uses it for address space sanitization for instance ([#295](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/295))
  - Force Eigen3 CMake files to be generated and installed to allow rawtoaces to find it ([#273](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/273)) ([#292](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/292))
  - Fix libiconv download URLs (ftpmirror.gnu.org is prefered to ftp.gnu.org)
  - OCIO Conan package correctly declares its link time dependencies, consumer packages no longer need to know
  about its dependencies
  - Correctly handle OIIO Conan package name being different than its CMake target name
  - Remove LibRaw-devel from base image, it would confuse CMake for some ASWF project versions which would end up mixing up the newer LibRaw in /usr/local and the older system installed one.
  - Fix some discrepancies in the Conan 2 environment files (we really need a single
  source of truth for all version information).
  - Build command line utilities, tests and Ax when building OpenVDB package, and install missing dependencies for these additional components (glfw3, gtest). Ax cannot be built with OpenVDB older than 12.1.0 since this is where support for clang/llvm 16 or newer shows up ([#293](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/293))
  - Dockerfile to build ci-baseos-gl-conan image should how pull from Docker Hub instead of always rebuilding locally ([#257](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/257))
  - release.yml GHA workflow should now always rebuild even if an existing binary package exists in the Conan repository
- 2024.4
  - Revert to MaterialX 1.39.1 which is compatible with USD 24.08
  - Install MaterialX CMake files in expected location
  - Fix up OCIO CMake dependencies
  - Allow OIIO to find OCIO, libraw and openj2k dependencies
  - Backport OSL fix for serialized CUDA build
- 2025.3
  - Install MaterialX CMake files in expected location
  - Update OpenImageIO from 3.0.9.1 to 3.1.6.2
  - Update OpenVDB from 12.0.1 to 12.1.1 to allow Ax to build with llvm 16 or newer ([#285](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/285))
- 2026.1
  - Update OpenImageIO from 3.0.9.1 to 3.1.6.2
  - Update IMath from 3.2.0 to 3.2.2
  - Update OpenEXR from 3.4-alpha to 3.4.2 (VFX Platform 2026 version)
  - Update OpenColorIO from 2.4.2 to 2.5.0 (VFX Platform 2026 version)
  - Update OpenVDB from 12.0.1 to 12.1.1 to allow Ax to build with llvm 16 or newer (does not yet include OpenVDB 13 for VFX Platform 2026) ([#285]https://github.com/AcademySoftwareFoundation/aswf-docker/issues/285)

# 2025-08-14

These releases no longer build / install libraries in `/usr/local/lib64`, they revert back to the default
`/usr/local/lib` supported by most packages and Conan recipes. This should hopefully be transparent to
consumers of these new images.

- 2024.3 release
  - using Conan 2 recipes
  - updated versions
    - Conan 2.18.1 (was 1.x)
    - CUDA 12.6.3 (was 12.6.1)
    - ccache 4.9.1 (was 4.8.3)
    - CMake 3.31.7 (was 3.27.9)
    - Ninja 1.13.1 (was 1.12.1)
    - Sonar Cloud 7.1.0.4889 (was 6.2.1.4610)
    - Alembic 1.8.8 (was 1.8.6)
    - Blosc 1.21.6 (was 1.21.5)
    - fmt 11.2.0 (was 11.1.4)
    - GLEW 2.2.0 (was 2.1.0)
    - GLFW 3.4 (was 3.3.8)
    - gtest 1.15.2 (was 1.14.0)
    - hdf5 1.14.6
    - lcms 2.17 (was 2.16)
    - log4cplus 2.1.2 (was 2.1.1)
    - minizip-ng 4.0.10 (was 4.0.8)
    - pybind11 2.13.6 (was 2.12.0)
    - opensubdiv 3.6.1 (was 3.6.0)
    - python 3.11.13 (was 3.11.11)
    - Qt 6.5.6 (was 6.5.4)
    - OIIO 2.5.19.0 (was 2.5.16.0)
    - OpenFX 1.5s (new)
    - PySide 6.5.6 (was 6.5.4)
    - rawtoaces 1.1.0 (new)
- 2025.2 release
  - updated versions
    - Conan 2.18.1 (was 2.14.0)
    - Ninja 1.13.1 (was 1.12.1)
    - Sonar Cloud 7.1.0.4889 (was 6.2.1.4610)
    - LLVM 19.1.7 (was 19.1.1)
    - fmt 11.2.0 (was 11.1.4)
    - hdf5 1.14.6
    - lcms 2.17 (was 2.16)
    - minizip-ng 4.0.10 (was 4.0.8)
    - opensubdiv 3.6.1 (was 3.6.0)
    - python 3.11.13 (was 3.11.11)
    - Qt 6.5.6 (was 6.5.4)
    - OIIO 3.0.9.0 (was 3.0.6.1)
    - OpenEXR 3.3.5 (was 3.3.3)
    - OpenFX 1.5s
    - OpenImageIO 3.0.9.1 (was 3.0.6.1)
    - OpenVDB 12.0.1 (was 12.0.0)
    - OSL 1.14.7.0 (was 1.14.5.1)
    - PySide 6.5.6 (was 6.5.4)
    - USD 25.05.01 (was 25.05)
    - rawtoaces 1.1.0 (new)
- 2026.0 draft images
  - pre-release for testing purposes, does not yet include final versions of late releasing packages for VFX Platform 2026 (OOCIO, OpenEXR, OpenVDB, OpenSubDiv)
  - OpenEXR includes a pre-release of 3.4.x
  - see `ci_common6` and `2026` sections of `versions.yaml` for full list of package versions
- to minimize local changes against upstream Conan recipes and avoid spending time fighting build systems which hard code `lib` as the destination directory, all changes related to landing DSOs and support files in `lib64` are reverted
- new Conan package and build images for OpenFX based on conanfile.py from OpenFX repo (Conan Center Index has older version)
  - adds dependant Conan package cimg, spdlog
- new [Conan package and build images for rawtoaces](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/273)
  - adds dependant Conan packages libraw, jasper, jsonformoderncpp, ceres-solver, eigen , aces_container
  - pre-release 1.1-rc3
- Alembic now [built with hdf5 dependency](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/254)
- OpenVDB now [built as a Conan package](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/231)
- OpenImageIO builds with libraw support](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/264) and OpenJPEG/JPEG2000 support
- OpenColorIO Python bindings now being built
- system wrapper Conan packages
  - improved wrapper packages no longer declare include directories and libraries they don't include
  - query container OS for installed system package version instead of hard coding (pkgconfig / rpm)
- libuhdr Conan package renamed to libultrahdr and updated to match new Conan Center Index package
- blosc Conan package renamed to c-blosc to match Conan Center Index
- Qt now built against harfbuzz text shaping library from vendored Conan package
- aswfdocker utility gets "conandiff" option to show upstream changes to vendored Conan Center Index recipes to help
with keeping recipes up to date
  - merge upstream recipe changes, in particular changes for CMake 4 compatibility
  - `--keep_source` and `--keep_build` command line options are obsolete, no longer relevant with Conan 2
- install_conanpackages.sh script update to use the Conan full_deploy generator which can deploy all transitive dependencies for a package in one call, mimizing the need to include dependencies in the image.yaml sources for the ci-foo containers

# 2025-05-04

- 2025.1 images
  - transition to oneTBB 2021.13.0
    - support for Conan Center Index style config.yml to support separate recipes per package version
  - common images much slimmer, no longer include the following CUDA components
    - #183: Nsight Compute profiler
    - libcublas-devel-x-y
    - libcusparse-devel-x-y
    - libcufft-devel-x-y
    - libnpp-devel-x-y
    - libcusolver-devel-x-y
  - leverage [new NVIDIA repo](https://github.com/NVIDIA/optix-dev) to install OptiX headers
  - #255: fix build depenedency between tcl and tk wrappers
  - partio build correctly sets C++ standard
  - OpenSubDiv build preserves static libraries since its CMake files expect both static and dynamic libs to be present
- Version updates
  - CMake 3.31.7 (was 3.31.6)
  - CUDA 12.6.3 (was 12.6.1)
  - oneTBB 2021.13.0 (was 2020_u3)
  - OpenImageIO 3.0.6.1 (was 3.0.5.0)
  - OpenShadingLanguage 1.14.5.1 (was 1.14.5.0)
  - Optix 9.0 headers (previous most recent was 8.1)
  - PartIO 1.19.0 (was 1.17.3)
  - USD 25.05 (was 25.02a.eae7e67)

# 2025-04-08

- 2025.0 images
  - TBB transition to OneAPI remains to be done
- ASWF project versions
  - Imath: 3.1.2
  - MaterialX: 1.39.3
  - OCIO: 2.4.2
  - OIIO: 3.0.5.0
  - OpenEXR: 3.3.3
  - OpenVDB: 12.0.0
  - OSL: 1.14.5.0
  - OTIO: 0.17.0
- VFX Platform component versions
  - Boost: 1.85.0
  - Python: 3.11.11
  - Numpy: 1.26.4
  - PySide: 6.5.4
  - Qt: 6.5.4
  - TBB: 2020_u3
- "ASWF adjacent" component versions
  - Alembic: 1.8.8
  - OpenSubDiv: 3.6.0
  - Partio: 1.17.3
  - Ptex: 2.4.3
  - USD: 25.02a + commit eae7e67 for MaterialX 1.39.3 compatibility
- Generic components
  - b2: 5.2.1
  - blosc: 1.21.6
  - bzip2: 1.0.8
  - cppunit: 1.15.1
  - expat: 2.6.4
  - fmt: 11.1.4
  - freetype: 2.13.2
  - glew: 2.2.0
  - glfw: 3.4
  - gtest: 1.15.2
  - hdf5: 1.8.23
  - highway: 1.2.0
  - lcms: 2.16
  - libbacktrace: cci.20210118
  - libdeflate: 1.23
  - libiconv: 1.17
  - libjpeg_turbo: 3.0.4
  - libjxl: 0.11.1
  - libuhdr: 1.4.0
  - libwebp: 1.5.0
  - libxcrypt: 4.4.36
  - log4cplus: 2.1.2
  - lz4: 1.10.0
  - md4c: 0.4.8
  - minizip_ng: 4.0.8
  - pugixml: 1.14
  - pybind11: 2.13.6
  - pystring: 1.1.4
  - snappy: 1.1.10
  - tsl-robin-map: 1.3.0
  - yaml-cpp: 0.8.0
  - zlib: 1.3.1
  - zstd: 1.5.6
- common image components
  - Rocky Linux 8.10
  - CUDA 12.6.1
  - OptiX 7.3 to 8.1
  - Conan 2.14.0
  - CMake 3.31.6
  - Ninja 1.12.1
  - LLVM 18.1.8 and 19.1.1
- transition to Conan 2
  - update most Conan recipes from Conan Center Index, minimize differences from upstream
  - create empty wrapper packages to satisfy recipe requires() from OS image packages
  - build replacment packages to satisfy newer requires() than what Rocky 8 has (mostly compression and media libraries)

# 2024-10-05

- 2024.2 images
- update latest / preview / draft tags for Docker images
- update Python dependencies (resolve dependabot PRs)
- update pylint and fix pylint / pytest warnings
- Fix SonarCloud scanning
- Conan 1.65 (was 1.64)
- Expat 2.6.3 (was 2.5.0) to address CVEs CVE-2024-45492 CVE-2024-45491 CVE-2024-45490
- fixes #196 : ci-openrv build container. OpenRV doesn't build yet, waiting for Qt6 support.
  For now openrv builds in non-default review group.
- fixes #150 : rename master branch to main
- fixes #218 : only attempt to use larger runners when running in context of ASWF GitHub org.
- fixes #221 : ci-usd now includes Python dependencies
- fixes #148 : Vulkan SDK and runtime now included in all images, initially required
  for ci-openrv, but useful in general. Also Qt now built with Vulkan support
- CUDA 12.6.1 (was 12.3.0)
- Java 17 (was 11) for ci-opencue image
- Imath 3.1.12 (was 3.1.11)
- MaterialX 1.39.1 (was 1.38.10)
- OpenImageIO 2.15.16.0 (was 2.15.15.0)
- OpenShadingLanguage 1.13.11.0 (was 1.13.10.0)
- Python 3.11.10 (was 3.11.9)
- USD 24.08 (was 24.05)

### New CI Images

* `aswf/ci-common:4-clang16.2`, `aswf/ci-common:4-clang17.2` : A base Rocky 8.10 image with GCC 11.2.1 (DTS 11), Clang 16.0/17.0 and CUDA 12.3.
* `aswf/ci-base:2024.2`
* `aswf/ci-baseqt:2024.2`
* `aswf/ci-opencue:2024.2`
* `aswf/ci-openexr:2024.2`
* `aswf/ci-ocio:2024.2`
* `aswf/ci-oiio:2024.2`
* `aswf/ci-otio:2024.2`
* `aswf/ci-materialx:2024.2`
* `aswf/ci-usd:2024.2`
* `aswf/ci-openrv:2024.2`
* `aswf/ci-osl:2024-clang16.2`,`aswf/ci-osl:2024-clang17.2`
* `aswf/ci-openvdb:2024-clang16.2`, `aswf/ci-openvdb:2024-clang17.2`
* `aswf/ci-vfxall:2024-clang16.1`, `aswf/ci-vfxall:2024-clang17.1`

## 2024-09-02

- blosc moved to base1
- rework Conan packages to use CMakeToolChain, conandata.yml
- Conan packages mostly install to lib64 instead of lib (partial #120)
- libdeflate in base image for OpenEXR
- oiio build container (#173)
- Conan packages preserve DSO symlinks when installed (#194)
- Conan packages don't overwrite each other's installed license files
- Break circular dependency between OCIO and OIIO by compiling OCIO utils without OIIO (#54)
- Expat is now a Conan package (version in base image is too old)
- Qt now builds qtwebengine and qtmultimedia (will be needed for OpenRV)
- OpenEXR and Imath built as Conan packages only
- MaterialX 1.38.10 (was 1.38.8)
- Imath 3.1.11 (was 3.1.10)
- OpenEXR 3.2.4 (was 3.2.2)
- OpenImageIO 2.5.15.0 (was 2.5.8.0)
- OpenShadingLanguage 1.13.10.0 (was 1.13.6.1)
- OpenTimelineIO 0.17.0 (was 0.15)
- Conan 1.64 (was 1.62)
- CMake 3.27.9 (was 3.27.8)
- Clang 16.0.6 (was 16.0.4), 17.0.6 (was 17.0.1)
- pybind11 2.12.0 (was 2.11.1)
- Python 3.11.9 (was 3.11.8)
- USD 24.05 (was 23.11)

### New CI Images

* `aswf/ci-common:4-clang16.1`, `aswf/ci-common:4-clang17.1` : A base Rocky 8.9 image with GCC 11.2.1 (DTS 11), Clang 16.0/17.0 and CUDA 12.3.
* `aswf/ci-base:2024.1`
* `aswf/ci-baseqt:2024.1`
* `aswf/ci-opencue:2024.1`
* `aswf/ci-openexr:2024.1`
* `aswf/ci-ocio:2024.1`
* `aswf/ci-oiio:2024.1`
* `aswf/ci-otio:2024.1`
* `aswf/ci-materialx:2024.1`
* `aswf/ci-usd:2024.1`
* `aswf/ci-osl:2024-clang16.1`,`aswf/ci-osl:2024-clang17.1`
* `aswf/ci-openvdb:2024-clang16.1`, `aswf/ci-openvdb:2024-clang17.1`
* `aswf/ci-vfxall:2024-clang16.1`, `aswf/ci-vfxall:2024-clang17.1`

## 2024-02-19

* New ci-common-v4 for VFX Platform 2024 based on:
  * C++17 (unchanged)
  * Ccache 4.8.3 (from 4.7.4)
  * Clang 16.0.4 / 17.0.1
  * Conan 1.58.0 (from 1.47.0)
  * CUDA 12.3.0 (from 11.8.0)
  * OptiX 8.0 (in addition to 7.x)
  * gcc-toolset 11 / gcc 11.2.1 (unchanged)
  * glibc 2.28 (unchanged)
  * libstdc++11 new ABI
  * Ninja 1.11.1 (unchanged)
  * Rocky Linux 8.9 (from 8.8)
  * SonarScan 5.0.1.3006 (from 4.8.0.2856)
* Updated 2024 Packages
  * Alembic 1.8.6 (from 1.8.5)
  * Blosc 1.21.5 (from 1.17.0)
  * Boost 1.82.0 (from 1.80.0)
  * CMake 3.27.8 (from 3.27.2)
  * GLFW 3.3.8 (from 3.1.2)
  * gtest 1.14.0 (from 1.11.0)
  * Imath 3.1.10 (from 3.1.9)
  * log4cplus 2.1.1 (from 1.1.2)
  * MaterialX 1.38.8 (from 1.38.7)
  * NumPy 1.24.3 (from 1.23.5)
  * OpenColorIO 2.3.2 (from 2.2.1)
  * OpenEXR 3.2.2 (from 3.1.11)
  * OpenImageIO 2.5.8.0 (from 2.4.13.0)
  * OpenSubdiv 3.6.0 (from 3.5.0)
  * OpenVDB 11.0.0 (from 10.0.1)
  * OpenShadingLanguage 1.13.6.1 (from 1.12.13.0)
  * OpenTimelineIO 0.15 (from 0.14.1)
  * PySide 6.5.3 (from 5.15.9.
  * Python 3.11.8 (from 3.10.11)
  * Qt 6.5.3 (from 5.15.9)
  * USD 23.11 (from 23.05)
* Unchanged 2024 Packages
  * CppUnit 1.15.1
  * GLEW 2.1.0
  * HDF5 1.8.23
  * Partio 1.17.1
  * Ptex 2.4.2
  * TBB 2020u3

### New CI Images

* `aswf/ci-common:4-clang16.0`, `aswf/ci-common:4-clang17.0` : A base Rocky 8 image with GCC 11.2.1 (DTS 11), Clang 16.0/17.0 and CUDA 12.3.
* `aswf/ci-base:2024.0`
* `aswf/ci-baseqt:2024.0`
* `aswf/ci-opencue:2024.0`
* `aswf/ci-openexr:202.0`
* `aswf/ci-ocio:2024.0`
* `aswf/ci-otio:2024.0`
* `aswf/ci-materialx:2024.0`
* `aswf/ci-usd:2024.0`
* `aswf/ci-osl:2024-clang16.0`,`aswf/ci-osl:2024-clang17.0`
* `aswf/ci-openvdb:2024-clang16.0`, `aswf/ci-openvdb:2024-clang17.0`
* `aswf/ci-vfxall:2024-clang16.0`, `aswf/ci-vfxall:2024-clang17.0'

### New Conan packages

* blosc
* opensubdiv
* partio
* ptex

### Packages that are now Conan only

* alembic
* clang
* ninja
* pyside
* pybind11
* qt

## 2023-11-12

* Fixes for local Conan builds
  * Conan builds into buildx caches, no longer weighing down build context

* OpenEXR and OpenVDB build container now include pybind11

### New CI Images

* `aswf/ci-common:3-clang14.2`, `aswf/ci-common:3-clang15.2` : A base Rocky 8.8 image with GCC 11.2.1 (DTS 11), Clang 14.0/15.0 and CUDA 11.8.
* `aswf/ci-base:2023.2`
* `aswf/ci-baseqt:2023.2`
* `aswf/ci-opencue:2023.2`
* `aswf/ci-openexr:2023.2`
* `aswf/ci-ocio:2023.2`
* `aswf/ci-otio:2023.2`
* `aswf/ci-materialx:2023.2`
* `aswf/ci-usd:2023.2`
* `aswf/ci-osl:2023-clang14.2`,`aswf/ci-osl:2023-clang15.2`
* `aswf/ci-openvdb:2023-clang14.2`, `aswf/ci-openvdb:2023-clang15.2`
* `aswf/ci-vfxall:2023-clang14.2`, `aswf/ci-vfxall:2023-clang15.2'

## 2023-08-15

* NVIDIA Optix SDK includes
  * 7.0.0, 7.3.0, 7.4.0, 7.5.0, 7.6.0, 7.7.0
  * Installed in /usr/local/NVIDIA-OptiX-SDK-7.x.x/include/

* Updated 2023 packages
  * OpenEXR 3.1.11 (from 3.1.8)
  * OpenImageIO 2.4.13.0 (from 2.4.9.0)
  * OpenShadingLanguage 1.12.13.0 (from 1.12.10.0)
  * Alembic 1.8.5 (from 1.8.4)
  * Partio 1.17.1 (from 1.14.6)
  * Cmake 3.27.2 (from 3.25.2)
  * Pybind11 2.9.2 (from 2.8.1)
  * Python 3.10.11 (from 3.10.9)

* Additional packages built as Conan-only
  * boost
  * cmake
  * cppunit
  * glew
  * glfw
  * log4cplus

* Default tagging for -clang15 images
  * Previous years used oldest clang version for default version tag, now using latest
  * ci-common:3 now points to :3-clang15
  * ci-{openvdb,osl,vfxall}:2023 now points to :2023-clang15

### New CI Images

* `aswf/ci-common:3-clang14.1`, `aswf/ci-common:3-clang15.1` : A base Rocky 8 image with GCC 11.2.1 (DTS 11), Clang 14.0/15.0 and CUDA 11.8.
* `aswf/ci-base:2023.1`
* `aswf/ci-baseqt:2023.1`
* `aswf/ci-opencue:2023.1`
* `aswf/ci-openexr:2023.1`
* `aswf/ci-ocio:2023.1`
* `aswf/ci-otio:2023.1`
* `aswf/ci-materialx:2023.1`
* `aswf/ci-usd:2023.1`
* `aswf/ci-osl:2023-clang14.1`,`aswf/ci-osl:2023-clang15.1`
* `aswf/ci-openvdb:2023-clang14.1`, `aswf/ci-openvdb:2023-clang15.1`
* `aswf/ci-vfxall:2023-clang14.1`, `aswf/ci-vfxall:2023-clang15.1'

## 2023-06-06

* New ci-common-v3 for VFX Platform 2023 based on:
  * C++17 (unchanged)
  * Ccache 4.7.4 (from 4.0)
  * Clang 14.0.6 (from 14.0.0)
  * Clang 15.0.7
  * Conan 1.58.0 (from 1.47.0)
  * CUDA 11.8 (from 11.4.0)
  * gcc-toolset 11 / gcc 11.2.1 (from DTS 9 / gcc 9.3.1)
  * glibc 2.28 (from 2.17)
  * libstdc++11 new ABI
  * Ninja 1.11.1 (from 1.11.0)
  * Rocky Linux 8.8 (from CentOS 7.9)
  * SonarScan 4.8.0.2856 (from 4.7.0.2747)
* Updated 2023 Packages
  * Alembic 1.8.4 (from 1.8.2)
  * Boost 1.80.0 (from 1.76.0)
  * CMake 3.25.2 (from 3.22.0)
  * Hdf5 1.8.23 (from 1.8.21)
  * Imath 3.1.9
  * MaterialX 1.38.7 (from 1.38.5)
  * NumPy 1.23.5 (from 1.20)
  * OpenColorIO 2.2.1 (from 2.1.1)
  * OpenEXR 3.1.8
  * OpenImageIO 2.4.9.0 (from 2.4.5.0)
  * OpenSubdiv 3.5.0 (from 3.4.4)
  * OpenVDB 10.0.1 (from 9.1.0)
  * OpenShadingLanguage 1.12.10.0 (from 1.12.7.0)
  * OpenTimelineIO 0.15 (from 0.14.1)
  * Partio 1.14.6 (from 1.14.0)
  * Ptex 2.4.2 (from 2.4.0)
  * PySide 5.15.9 (from 5.15.2)
  * Python 3.10.9 (from 3.9.15)
  * Qt 5.15.9 (from 5.15.2)
  * USD 23.05 (from 22.11)
* Unchanged 2023 Packages
  * Blosc 1.17.0
  * CppUnit 1.15.1
  * GLEW 2.1.0
  * GLFW 3.1.2
  * gtest 1.11.0
  * HDF5 1.8.23
  * log4cplus 1.1.2
  * TBB 2020u3

### New CI Images

* `aswf/ci-common:3-clang14.0`, `aswf/ci-common:3-clang15.0` : A base Rocky 8 image with GCC 11.2.1 (DTS 11), Clang 14.0/15.0 and CUDA 11.8.
* `aswf/ci-base:2023.0`
* `aswf/ci-baseqt:2023.0`
* `aswf/ci-opencue:2023.0`
* `aswf/ci-openexr:2023.0`
* `aswf/ci-ocio:2023.0`
* `aswf/ci-otio:2023.0`
* `aswf/ci-materialx:2023.0`
* `aswf/ci-usd:2023.0`
* `aswf/ci-osl:2023-clang14.0`,`aswf/ci-osl:2023-clang15.0`
* `aswf/ci-openvdb:2023-clang14.0`, `aswf/ci-openvdb:2023-clang15.0`
* `aswf/ci-vfxall:2023-clang14.0`, `aswf/ci-vfxall:2023-clang15.0'

## 2023-01-21

* Added missing MaterialX to `ci-vfxall`

### New CI Images

* `aswf/ci-vfxall:2022-clang10.13`, `aswf/ci-vfxall:2022-clang11.13`, `aswf/ci-vfxall:2022-clang12.4`, `aswf/ci-vfxall:2022-clang13.4`, `aswf/ci-vfxall:2022-clang14.3`

## 2023-01-06

* Updated 2022 Packages
  * Blosc 1.17.0 (from 1.5.0)
  * MaterialX 1.38.5 (from 1.38.0)
  * OpenImageIO 2.4.5.0 (from 2.3.16.0)
  * OpenVDB 9.1.0 (from 9.0.0)
  * OpenShadingLanguage 1.12.7.0 (from 1.11.17.0)
  * Python 3.9.15 (from 3.9.11)
  * USD 22.11 (from 22.05a)
* Use conan build of TBB to fix #159
* Use conan build of Python to fix #160
* Updated github action versions (with new pipenv cache)

### New CI Images

* `aswf/ci-base:2022.4`
* `aswf/ci-baseqt:2022.4`
* `aswf/ci-opencue:2022.3`
* `aswf/ci-openexr:2022.3`
* `aswf/ci-ocio:2022.4`
* `aswf/ci-otio:2022.3`
* `aswf/ci-materialx:2022.1`
* `aswf/ci-usd:2022.4`
* `aswf/ci-osl:2022-clang10.11`, `aswf/ci-osl:2022-clang11.11`, `aswf/ci-osl:2022-clang12.2`, `aswf/ci-osl:2022-clang13.2`, `aswf/ci-osl:2022-clang14.1`
* `aswf/ci-openvdb:2022-clang10.12`, `aswf/ci-openvdb:2022-clang11.12`, `aswf/ci-openvdb:2022-clang12.3`, `aswf/ci-openvdb:2022-clang13.3`, `aswf/ci-openvdb:2022-clang14.2`
* `aswf/ci-vfxall:2022-clang10.12`, `aswf/ci-vfxall:2022-clang11.12`, `aswf/ci-vfxall:2022-clang12.3`, `aswf/ci-vfxall:2022-clang13.3`, `aswf/ci-vfxall:2022-clang14.2`

## 2022-06-06

* Updated ci-common-v2 to CentOS-7.9 and CUDA-11.4
* Added clang-14 for ci-common-v2
* Updated Conan to 1.47.0 (from 1.42.0)
* Added MaterialX 1.38.0 (version required by USD 22.05a)
* Updated 2022 Packages
  * Imath 3.1.5 (from 3.1.3)
  * OpenColorIO 2.1.1 (from 2.1.0)
  * OpenImageIO 2.3.16.0 (from 2.3.9.1)
  * OpenEXR 3.1.5 (from 3.1.3)
  * OpenShadingLanguage 1.11.17.0 (from 1.11.16.0)
  * OpenTimelineIO 0.14.1 (from 0.14)
  * Python 3.9.11 (from 3.9.7)
  * USD 22.05a (from 21.11)

### New CI Images

* `aswf/ci-common:2-clang10.5`, `aswf/ci-common:2-clang11.6`, `aswf/ci-common:2-clang12.1`, `aswf/ci-common:2-clang13.1`, `aswf/ci-common:2-clang14.0`
* `aswf/ci-base:2022.3`, `aswf/ci-baseqt:2022.3`
* `aswf/ci-opencue:2022.2`
* `aswf/ci-openexr:2022.2`
* `aswf/ci-ocio:2022.3`
* `aswf/ci-otio:2022.2`
* `aswf/ci-materialx:2022.0`
* `aswf/ci-usd:2022.3`
* `aswf/ci-osl:2022-clang10.10`, `aswf/ci-osl:2022-clang11.10`, `aswf/ci-osl:2022-clang12.1`, `aswf/ci-osl:2022-clang13.1`, `aswf/ci-osl:2022-clang14.0`
* `aswf/ci-openvdb:2022-clang10.10`, `aswf/ci-openvdb:2022-clang11.10`, `aswf/ci-openvdb:2022-clang12.1`, `aswf/ci-openvdb:2022-clang13.1`, `aswf/ci-openvdb:2022-clang14.0`
* `aswf/ci-vfxall:2022-clang10.10`, `aswf/ci-vfxall:2022-clang11.10`, `aswf/ci-vfxall:2022-clang12.1`, `aswf/ci-vfxall:2022-clang13.1`, `aswf/ci-vfxall:2022-clang14.0`

## 2021-11-20

* Updated 2022 Packages:
  * CMake 3.22.0 (from 3.20.5)
  * GTest 1.11.0 (new)
  * OpenImageIO 2.3.9.1 (from 2.3.7.2)
  * OpenEXR 3.1.3 (from 3.1.1)
  * OpenVDB 9.0.0 (from 8.1.0)
  * OpenShadingLanguage 1.11.16.0 (from 1.11.15.0)
  * OpenTimelineIO 0.14 (from 0.13)
  * Pybind11 2.8.1 (from 2.6.2)
  * USD 21.11 (from 21.05)
* Added GoogleTest (gtest):
  * vfx2019: 1.8.1
  * vfx2020: 1.10.0
  * vfx2021: 1.11.0
  * vfx2022: 1.11.0
* New [Conan](https://conan.io) base packages:
  * All base packages are already available [here](https://linuxfoundation.jfrog.io/ui/packages) with recipes [here](packages/conan/recipes).
  * Easily installed using a command such as `conan install clang/13.0.0@aswftesting/ci_common1 -g deploy`
  * Or with a `conanfile.txt` such as this:

```ini
[generators]
cmake_find_package_multi
virtualenv
[requires]
boost/latest@aswf/vfx2021
cmake/latest@aswf/vfx2021
cppunit/latest@aswf/vfx2021
glew/latest@aswf/vfx2021
glfw/latest@aswf/vfx2021
gtest/latest@aswf/vfx2021
log4cplus/latest@aswf/vfx2021
pybind11/latest@aswf/vfx2021
python/latest@aswf/vfx2021
tbb/latest@aswf/vfx2021
```

### New CI Images

* `aswf/ci-base:2019.9`, `aswf/ci-base:2020.9`, `aswf/ci-base:2021.6`, `aswf/ci-base:2022.2`
* `aswf/ci-baseqt:2019.2`, `aswf/baseqt:2020.2`, `aswf/baseqt:2021.3`, `aswf/baseqt:2022.2`
* `aswf/ci-ocio:2022.2`
* `aswf/ci-usd:2022.2`
* `aswf/ci-osl:2022-clang10.9`, `aswf/ci-osl:2022-clang11.9`, `aswf/ci-osl:2022-clang12.0`, `aswf/ci-osl:2022-clang13.0`
* `aswf/ci-openvdb:2022-clang10.9`, `aswf/ci-openvdb:2022-clang11.9`, `aswf/ci-openvdb:2022-clang12.0`, `aswf/ci-openvdb:2022-clang13.0`
* `aswf/ci-vfxall:2022-clang10.9`, `aswf/ci-vfxall:2022-clang11.9`, `aswf/ci-vfxall:2022-clang12.0`, `aswf/ci-vfxall:2022-clang13.0`

## 2021-09-04

* Updated 2022 Packages:
  * Python 3.9.7 (from 3.9.5)
  * Boost 1.76.0 (from 1.75.0)
  * OpenColorIO 2.1.0 (from 2.0.1)
  * OpenImageIO 2.3.7.2 (from 2.2.16.0)
  * Imath 3.1.3 (from 3.0.5)
  * OpenEXR 3.1.1 (from 3.0.5)
  * OpenSubdiv 3.4.4 (from 3.4.3)
  * OpenShadingLanguage 1.11.15.0 (from 1.11.14.2)
* `ci-osl` 2022 Updates:
  * Added TBB and OpenVDB
* `ci-ocio` 2022 Updates:
  * Add OSL
  * Add pybind11

### New CI Images

* `aswf/ci-base:2022.1`
* `aswf/ci-baseqt:2022.1`
* `aswf/ci-ocio:2022.1`
* `aswf/ci-opencue:2022.1`
* `aswf/ci-openexr:2022.1`
* `aswf/ci-otio:2022.1`
* `aswf/ci-usd:2022.1`
* `aswf/ci-openvdb:2022-clang10.8`, `aswf/ci-openvdb:2022-clang11.8`
* `aswf/ci-osl:2022-clang10.8`, `aswf/ci-osl:2022-clang11.8`
* `aswf/ci-vfxall:2022-clang10.8`, `aswf/ci-vfxall:2022-clang11.8`


## 2021-07-03

* Added new Imath package. N.B. that the package is a dummy empty package for versions 2 of IlmBase/OpenEXR. It is only meaningful since VFX-2022 and Imath-3.
* Added new VFX 2022 Draft images with the following versions:
  * python-3.9.5
  * tbb-2020_U3
  * boost-1.75.0
  * cppunit-1.15.1
  * log4cplus-1.1.2
  * glew-2.1.0
  * glfw-3.1.2
  * qt-5.15.2
  * pyside-5.15.2
  * cmake-3.20.5
  * openexr-3.0.5
  * blosc-1.5.0
  * alembic-1.8.2
  * oiio-2.2.16.0
  * ocio-2.0.1
  * opensubdiv-3_4_3
  * ptex-2.4.0
  * openvdb-8.1.0
  * usd-21.05
  * partio-1.14.0
  * osl-1.11.14.2
  * otio-0.13
  * numpy-1.20
* hdf5-1.8.21
* Stopped active maintenance of VFX 2018 images (images are still available on dockerhub, but will not be rebuilt anymore, the OS packages and sonar utilities will become stale over time!)

### New CI Images

* `ci-base:2022.0`
* `ci-baseqt:2022.0`
* `ci-opencue:2022.0`
* `ci-openexr:2022.0`
* `ci-ocio:2022.0`
* `ci-otio:2022.0`
* `ci-usd:2022.0`
* `ci-osl:2022-clang10.7`, `ci-osl:2022-clang11.7`
* `ci-openvdb:2022-clang10.7`, `ci-openvdb:2022-clang11.7`
* `ci-vfxall:2022-clang10.7`, `ci-vfxall:2022-clang11.7`


## 2021-06-19

### Changed
* Updated to sonar scanner cli v4.6.2.2472 and latest build wrapper

### New CI Images

- `ci-common`:
    - "1-clang6.8"
    - "1-clang7.8"
    - "1-clang8.8"
    - "1-clang9.8"
    - "1-clang10.8"
    - "2-clang10.4"
    - "2-clang11.4"
- `ci-base`:
    - "2018.8"
    - "2019.8"
    - "2020.8"
    - "2021.5"
- `ci-baseqt`:
    - "2018.1"
    - "2019.1"
    - "2020.1"
    - "2021.2"
- `ci-openexr`:
    - "2018.8"
    - "2019.8"
    - "2020.8"
    - "2021.5"
- `ci-ocio`:
    - "2018.9"
    - "2019.9"
    - "2020.8"
    - "2021.6"
- `ci-opencue`:
    - "2018.10"
    - "2019.10"
    - "2020.10"
    - "2021.7"
- `ci-usd`:
    - "2019.9"
    - "2020.8"
    - "2021.6"
- `ci-otio`:
    - "2019.3"
    - "2020.3"
    - "2021.5"
- `ci-osl`:
    - "2018-clang7.5"
    - "2019-clang6.5"
    - "2019-clang7.5"
    - "2019-clang8.5"
    - "2019-clang9.5"
    - "2019-clang10.5"
    - "2020-clang7.5"
    - "2021-clang10.7"
    - "2021-clang11.7"
- `ci-openvdb`:
    - "2018-clang7.8"
    - "2019-clang6.8"
    - "2019-clang7.8"
    - "2019-clang8.8"
    - "2019-clang9.8"
    - "2020-clang7.8"
    - "2021-clang10.6"
- `ci-vfxall`:
    - "2019-clang6.12"
    - "2019-clang7.12"
    - "2019-clang8.12"
    - "2019-clang9.12"
    - "2020-clang7.10"
    - "2021-clang10.7"


## 2021-05-12

### Changed

* Added OpenColorIO to `ci-osl` image
* Updated patch versions of VFX 2021 packages: 
  * OpenColorIO-2.0.1 (was 2.0.0)
  * OpenImageIO-2.2.15 (was 2.2.10)
  * OpenEXR-2.5.5 (was 2.5.2)
  * OpenVDB-8.0.1 (was 8.0.0)
  * OpenShadingLanguage-1.11.13 (was 1.11.10)
  * OpenTimelineIO-0.13 (was 0.12.1)
  * USD-21.05 (was 21.02)

### New CI Packages
* `ci-package-openexr-2021.2`
* `ci-package-ocio-2021.3`
* `ci-package-oiio-2021.3`
* `ci-package-openvdb-2021.2`
* `ci-package-usd-2021.4`
* `ci-package-osl-2021.2`
* `ci-package-otio-2021.2`

### New CI Images
* `ci-osl:2018-clang7.4`, `ci-osl:2019-clang6.4`, `ci-osl:2019-clang7.4`, `ci-osl:2019-clang8.4`, `ci-osl:2019-clang9.4`, `ci-osl:2019-clang10.4`, `ci-osl:2020-clang7.4`
* `aswf/ci-osl:2021-clang11.6`, `aswf/ci-osl:2021-clang10.6`
* `aswf/ci-ocio:2021.5`
* `aswf/ci-otio:2021.4`
* `aswf/ci-usd:2021.5`
* `aswf/ci-openvdb:2021-clang10.5`
* `aswf/ci-vfxall:2021-clang10.6`


## 2020-12-20

### Added

* Added PyBind11 2.6.2

### Changed

* Updated Qt in VFX-2021 images to version 5.15.2
* Updated Python to 3.7.9
* Updated cmake to 3.19.3
* Updated numpy to 1.19
* Updated Boost to 1.73.0
* Updated TBB to 2020_U2
* Updated Alembic to 1.7.16
* Updated USD to version 21.02
* Updated OpenColorIO to 2.0.0
* Updated OpenImageIO to 2.2.10.0
* Updated OpenEXR to 2.5.2
* Updated OpenVDB to 8.0.0
* Updated OpenShadingLanguage to 1.11.10.0
* Updated PartIO to 1.14.0


### New CI Packages:

* `ci-package-cmake:2021.1`
* `ci-package-python:2021.2`
* `ci-package-boost:2021.2`
* `ci-package-tbb:2021.2`
* `ci-package-qt:2021.2`
* `ci-package-pyside:2021.2`
* `ci-package-pybind11:2019.0`, `ci-package-pybind11:2020.0`, `ci-package-pybind11:2021.0`
* `ci-package-usd:2021.3`
* `ci-package-openexr:2021.2`
* `ci-package-alembic:2021.2`
* `ci-package-ocio:2021.3`
* `ci-package-oiio:2021.3`
* `ci-package-openvdb:2021.2`
* `ci-package-usd:2021.4`
* `ci-package-partio:2021.2`
* `ci-package-osl:2021.2`
* `ci-package-otio:2021.2`

### New CI Images:

* `ci-common:2-clang10.3`, `ci-common:2-clang11.3`
* `ci-base:2021.4`
* `ci-baseqt:2021.1`
* `ci-openexr:2021.4`
* `ci-ocio:2021.4`
* `ci-opencue:2021.4`
* `ci-openvdb:clang10-2021.4`
* `ci-osl:2021-clang10.4`, `ci-osl:2021-clang11.4`
* `ci-usd:2021.4`
* `ci-otio:2021.3`
* `ci-vfxall:2021-clang10.5`



## 2020-11-05

### Added

* Added `ci-baseqt` image which was not pushed in a while.
* All `ci-package-*` images now have their actual version in the label and in their tags (e.g. `aswf/ci-package-openexr:2019-2.3.0`).
* New `aswfdocker dockergen` command line tool to re-generate CI Image Dockerfiles and Readmes from a set of templates and current versions.

### Changed

* All CI images (except `ci-common`) are now automatically generated from a template and come with a `README.md` (also templated) containing all the current package version numbers.
* All package versions have been moved from version Bash scripts into the `versions.yaml` file, which enables the tagging of the image with these versions.
* VFX 2021 images are now built against CUDA-11.1.
* Update SonarQube client version 4.5.0.2216 (upgraded from 3.3.0.1492)

### New CI Packages

* `ci-package-clang:1-clang6.2`, `ci-package-clang:1-clang7.2`, `ci-package-clang:1-clang8.2`, `ci-package-clang:1-clang9.2`, `ci-package-clang:1-clang10.2`, `ci-package-clang:2-clang10.2`, `ci-package-clang:2-clang11.2`
* `ci-package-ninja:1.3`, `ci-package-ninja:2.1`
* `ci-package-cmake:2018.0`, `ci-package-cmake:2019.0`, `ci-package-cmake:2020.0`, `ci-package-cmake:2021.0`
* `ci-package-python:2018.2`, `ci-package-python:2019.2`, `ci-package-python:2020.2`, `ci-package-python:2021.1`
* `ci-package-boost:2018.2`, `ci-package-boost:2019.2`, `ci-package-boost:2020.2`, `ci-package-boost:2021.1`
* `ci-package-tbb:2018.2`, `ci-package-tbb:2019.2`, `ci-package-tbb:2020.2`, `ci-package-tbb:2021.1`
* `ci-package-cppunit:2018.2`, `ci-package-cppunit:2019.2`, `ci-package-cppunit:2020.2`, `ci-package-cppunit:2021.1`
* `ci-package-glew:2018.2`, `ci-package-glew:2019.2`, `ci-package-glew:2020.2`, `ci-package-glew:2021.2`
* `ci-package-glfw:2018.2`, `ci-package-glfw:2019.2`, `ci-package-glfw:2020.2`, `ci-package-glfw:2021.2`
* `ci-package-log4cplus:2018.2`, `ci-package-log4cplus:2019.2`, `ci-package-log4cplus:2020.2`, `ci-package-log4cplus:2021.1`
* `ci-package-qt:2018.2`, `ci-package-qt:2019.2`, `ci-package-qt:2020.2`, `ci-package-qt:2021.1`
* `ci-package-pyside:2018.2`, `ci-package-pyside:2019.2`, `ci-package-pyside:2020.2`, `ci-package-pyside:2021.1`
* `ci-package-blosc:2018.2`, `ci-package-blosc:2019.2`, `ci-package-blosc:2020.2`, `ci-package-blosc:2021.1`
* `ci-package-openexr:2018.2`, `ci-package-openexr:2019.2`, `ci-package-openexr:2020.2`, `ci-package-openexr:2021.1`
* `ci-package-alembic:2018.2`, `ci-package-alembic:2019.2`, `ci-package-alembic:2020.2`, `ci-package-alembic:2021.1`
* `ci-package-ocio:2018.2`, `ci-package-ocio:2019.2`, `ci-package-ocio:2020.2`, `ci-package-ocio:2021.2`
* `ci-package-oiio:2018.2`, `ci-package-oiio:2019.2`, `ci-package-oiio:2020.2`, `ci-package-oiio:2021.2`
* `ci-package-opensubdiv:2018.2`, `ci-package-opensubdiv:2019.2`, `ci-package-opensubdiv:2020.2`, `ci-package-opensubdiv:2021.2`
* `ci-package-ptex:2018.2`, `ci-package-ptex:2019.2`, `ci-package-ptex:2020.2`, `ci-package-ptex:2021.1`
* `ci-package-openvdb:2019.2`, `ci-package-openvdb:2020.2`, `ci-package-openvdb:2021.1`
* `ci-package-usd:2019.3`, `ci-package-usd:2020.2`, `ci-package-usd:2021.2`
* `ci-package-otio:2019.1`, `ci-package-otio:2020.1`, `ci-package-otio:2021.1`
* `ci-package-partio:2018.1`, `ci-package-partio:2019.1`, `ci-package-partio:2020.1`, `ci-package-partio:2021.1`
* `ci-package-osl:2018.1`, `ci-package-osl:2019.1`, `ci-package-osl:2020.1`, `ci-package-osl:2021.2`

### New CI Images

* `ci-common:1-clang6.7`, `ci-common:1-clang7.7`, `ci-common:1-clang8.7`, `ci-common:1-clang9.7`, `ci-common:1-clang10.7`, `ci-common:2-clang10.2`, `ci-common:2-clang11.2`
* `ci-base:2018.7`, `ci-base:2019.7`, `ci-base:2020.7`, `ci-base:2021.3`
* `ci-baseqt:2018.0`, `ci-baseqt:2019.0`, `ci-baseqt:2020.0`, `ci-baseqt:2021.0`
* `ci-openexr:2018.7`, `ci-openexr:2019.7`, `ci-openexr:2020.7`, `ci-openexr:2021.3`
* `ci-openvdb:2018-clang7.7`, `ci-openvdb:2019-clang6.7`, `ci-openvdb:2019-clang7.7`, `ci-openvdb:2019-clang8.7`, `ci-openvdb:2019-clang9.7`, `ci-openvdb:2020-clang7.7`, `ci-openvdb:2021-clang10.3`
* `ci-opencue:2018.7`, `ci-opencue:2019.7`, `ci-opencue:2020.7`, `ci-opencue:2021.3`
* `ci-ocio:2018.8`, `ci-ocio:2019.8`, `ci-ocio:2020.7`, `ci-ocio:2021.3`
* `ci-osl:2018-clang7.3`, `ci-osl:2019-clang6.3`, `ci-osl:2019-clang7.3`, `ci-osl:2019-clang8.3`, `ci-osl:2019-clang9.3`, `ci-osl:2019-clang10.3`, `ci-osl:2020-clang7.3`, `ci-osl:2021-clang10.3`, `ci-osl:2021-clang11.3`
* `ci-otio:2019.2`, `ci-otio:2020.2`, `ci-otio:2021.2`
* `ci-usd:2019.8`, `ci-usd:2020.7`, `ci-usd:2021.3`
* `ci-vfxall:2019-clang6.11`, `ci-vfxall:2019-clang7.11`, `ci-vfxall:2019-clang8.11`, `ci-vfxall:2019-clang9.11`, `ci-vfxall:2020-clang7.9`, `ci-vfxall:2021-clang10.4`



## 2020-10-21

### Added

* Added `clang-11.0.0` package.

### Fixed

* All Clang variants of `ci-vfxall` actually contained `clang7`.

### New CI Images

* `ci-common:2-clang11.2`
* `ci-osl:2019-clang10.2`, `ci-osl:2021-clang11.2`



## 2020-09-30

### Added

* Added `clang-tidy` into all Clang images: [#71](https://github.com/AcademySoftwareFoundation/aswf-docker/pull/71)
* New `ci-common:1-clang6`, `ci-common:1-clang7` (similar to `ci-common:1`), `ci-common:1-clang8`, `ci-common:1-clang9` and `ci-common:2-clang10`
* New `ci-openvdb:2019-clang6`, `ci-openvdb:2019-clang7` (similar to `ci-openvdb:2019`), `ci-openvdb:2019-clang8`, `ci-openvdb:2019-clang9` and `ci-openvdb:2021-clang10`
* New `ci-vfxall:2019-clang6`, `ci-vfxall:2019-clang7`, `ci-vfxall:2019-clang8`, `ci-vfxall:2019-clang9`, `ci-vfxall:2020-clang7`, `ci-vfxall:2021-clang10`
* Updated Clang 7 from clang-7.0.1 to clang-7.1.0

### Changed

* Cleanup of shell scripts: [#74](https://github.com/AcademySoftwareFoundation/aswf-docker/pull/74)
* Internal changes to Python `aswfdocker` utility to allow for Clang variants.
* Updated OpenVDB from `7.0.0` to `7.1.0`.
* Updated USD from `20.05` to `20.11`.

### New CI Images

* `ci-common:1-clang6.6`, `ci-common:1-clang7.6`, `ci-common:1-clang8.6`, `ci-common:1-clang9.6`, `ci-common:2-clang10.2`
* `ci-base:2018.6`, `ci-base:2019.6`, `ci-base:2020.6`, `ci-base:2021.2`
* `ci-openexr:2018.6`, `ci-openexr:2019.6`, `ci-openexr:2020.6`, `ci-openexr:2021.2`
* `ci-openvdb:2018-clang7.6`, `ci-openvdb:2019-clang6.6`, `ci-openvdb:2019-clang7.6`, `ci-openvdb:2019-clang8.6`, `ci-openvdb:2019-clang9.6`, `ci-openvdb:2020-clang7.6`, `ci-openvdb:2021-clang10.2`
* `ci-ocio:2018.7`, `ci-ocio:2019.7`, `ci-ocio:2020.6`, `ci-ocio:2021.2`
* `ci-opencue:2018.6`, `ci-opencue:2019.6`, `ci-opencue:2020.6`, `ci-opencue:2021.2`
* `ci-usd:2019.7`, `ci-usd:2020.6`, `ci-usd:2021.2`
* `ci-osl:2018-clang7.2`, `ci-osl:2019-clang6.2`, `ci-osl:2019-clang7.2`, `ci-osl:2019-clang8.2`, `ci-osl:2019-clang9.2`, `ci-osl:2020-clang7.2`, `ci-osl:2021-clang10.2`
* `ci-otio:2019.1`, `ci-otio:2020.1`, `ci-otio:2021.1`
* `ci-vfxall:2019-clang6.10`, `ci-vfxall:2019-clang7.10`, `ci-vfxall:2019-clang8.10`, `ci-vfxall:2019-clang9.10`, `ci-vfxall:2020-clang7.8`, `ci-vfxall:2021-clang10.3`



## 2020-08-01

### Added

* New `ci-otio` Docker image
* Added OpenTimelineIO 0.12 to `ci-vfxall`

### New CI Images

* `ci-otio:2019.0`, `ci-otio:2020.0`, `ci-otio:2021.0`
* `ci-vfxall:2019.9`, `ci-vfxall:2020.7`, `ci-vfxall:2021.2`



## 2020-06-20

### Changed

* `ci:common`:
  * Updated all images to new Git version 2.18: [#59](https://github.com/AcademySoftwareFoundation/aswf-docker/pull/59) by @bcipriano.

### New CI Images

* `aswf/ci-common:1.5`, `aswf/ci-common:2.1`
* `aswf/ci-base:2018.5`, `aswf/ci-base:2019.5`, `aswf/ci-base:2020.5`, `aswf/ci-base:2021.1`
* `aswf/ci-openexr:2018.5`, `aswf/ci-openexr:2019.5`, `aswf/ci-openexr:2020.5`, `aswf/ci-openexr:2021.1`
* `aswf/ci-openvdb:2018.5`, `aswf/ci-openvdb:2019.5`, `aswf/ci-openvdb:2020.5`, `aswf/ci-openvdb:2021.1`
* `aswf/ci-ocio:2018.6`, `aswf/ci-ocio:2019.6`, `aswf/ci-ocio:2020.5`, `aswf/ci-ocio:2021.1`
* `aswf/ci-opencue:2018.5`, `aswf/ci-opencue:2019.5`, `aswf/ci-opencue:2020.5`, `aswf/ci-opencue:2021.1`
* `aswf/ci-usd:2019.6`, `aswf/ci-usd:2020.5`, `aswf/ci-usd:2021.1`
* `aswf/ci-osl:2018.1`, `aswf/ci-osl:2019.1`, `aswf/ci-osl:2020.1`, `aswf/ci-osl:2021.1`
* `aswf/ci-vfxall:2019.8`, `aswf/ci-vfxall:2020.6`, `aswf/ci-vfxall:2021.1`



## 2020-06-10

### Added

* New `aswfdocker` version 0.2 with new `aswfdocker release` command line utility to create GitHub releases in batch.
* New release process based on GitHub Releases and GitHub Actions.

### Changed

* Next image releases will contain newer [OCI Annotations](https://github.com/opencontainers/image-spec/blob/main/annotations.md)



## 2020-06-01

### New CI Images

* `aswf/ci-common:2.0`: A base CentOS 7 image with GCC 9.3.1 (DTS 9.1), Clang 10.0 and CUDA.
* `aswf/ci-base:2021.0`
* `aswf/ci-openexr:2021.0`
* `aswf/ci-openvdb:2021.0`
* `aswf/ci-ocio:2021.0`
* `aswf/ci-opencue:2021.0`
* `aswf/ci-usd:2021.0`
* `aswf/ci-osl:2021.0`
* `aswf/ci-vfxall:2021.0`



## 2020-05-16

### Fixed

* Missing cppunit in `aswf/vfxall`: [#51](https://github.com/AcademySoftwareFoundation/aswf-docker/pull/51)

### New CI Images

* `aswf/ci-vfxall:2019.7`, `aswf/ci-vfxall:2020.5`



## 2020-05-08

### Added

* New `aswf/ci-osl` images for Open Shading Language
* New `aswf/ci-package-partio` package
* New `aswf/ci-package-osl` package

### Changed

* Added OSL and Clang into `aswf/ci-vfxall`
* Simplified CI image build system
* Free up space during build of Docker images

### Fixed

* Fixed bug in python `aswfdocker build` command when build multiple versions simultaneously

### New CI Images:
* `aswf/ci-osl:2018.0`, `aswf/ci-osl:2019.0`, `aswf/ci-osl:2020.0`
* `aswf/ci-vfxall:2019.6`, `aswf/ci-vfxall:2020.4`



## 2020-04-28

### Added

* `ci:common:1.4`:
  * Updated Clang compile options to help OSL
  * Added openjpeg2-devel for OIIO to help with OCIO builds

### New CI Images

* `aswf/ci-common:1.4`
* `aswf/ci-base:2018.4`, `aswf/ci-base:2019.4`, `aswf/ci-base:2020.4`
* `aswf/ci-openexr:2018.4`, `aswf/ci-openexr:2019.4`, `aswf/ci-openexr:2020.4`
* `aswf/ci-openvdb:2018.4`, `aswf/ci-openvdb:2019.4`, `aswf/ci-openvdb:2020.4`
* `aswf/ci-ocio:2018.5`, `aswf/ci-ocio:2019.5`, `aswf/ci-ocio:2020.4`
* `aswf/ci-opencue:2018.4`, `aswf/ci-opencue:2019.4`, `aswf/ci-opencue:2020.4`
* `aswf/ci-usd:2019.5`, `aswf/ci-usd:2020.4`
* `aswf/ci-vfxall:2019.6`, `aswf/ci-vfxall:2020.4`



## 2020-04-26

### Changed

* Enabled OpenImageIO tools build for future OSL needs

### Added

* All 2020 packages are now built and available in new 2020 CI images for `ocio`, `usd` and `vfxall`.

### New CI Images

* `aswf/ci-ocio:2018.4`, `aswf/ci-ocio:2019.4`, `aswf/ci-ocio:2020.3`
* `aswf/ci-usd:2019.4`, `aswf/ci-usd:2020.3`
* `aswf/ci-vfxall:2019.5`, `aswf/ci-vfxall:2020.3`



## 2020-04-23

### Added

* `ci:common:1.3`: Added aswfuser for non-root operations in the Docker images. Can be used by running `runuser -l aswfuser -c 'COMMAND'`
* Rebuilt all CI images from fixed `ci-common:1.3` image.

### New CI Images

* `aswf/ci-common:1.3`
* `aswf/ci-base:2018.3`, `aswf/ci-base:2019.3`, `aswf/ci-base:2020.3`
* `aswf/ci-openexr:2018.3`, `aswf/ci-openexr:2019.3`, `aswf/ci-openexr:2020.3`
* `aswf/ci-ocio:2018.3`, `aswf/ci-ocio:2019.3`
* `aswf/ci-opencue:2018.3`, `aswf/ci-opencue:2019.3`, `aswf/ci-opencue:2020.3`
* `aswf/ci-openvdb:2018.3`, `aswf/ci-openvdb:2019.3`, `aswf/ci-openvdb:2020.3`
* `aswf/ci-usd:2019.3`
* `aswf/ci-vfxall:2019.4`



## 2020-04-18

### Added

* Added batch support for building Docker packages and CI images, check README.md for examples.



## 2020-04-16

### Fixed

* `aswf/ci-common:1.2` contains a fix for the `ninja` binary that required a newer libstdc++: [#34](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/34)

### Changed

* Rebuilt all CI images from fixed `ci-common:1.2` image:

### New CI Images

* `aswf/ci-common:1.2`
* `aswf/ci-base:2018.2`, `aswf/ci-base:2019.2`, `aswf/ci-base:2020.2`
* `aswf/ci-openexr:2018.2`, `aswf/ci-openexr:2019.2`, `aswf/ci-openexr:2020.2`
* `aswf/ci-ocio:2018.2`, `aswf/ci-ocio:2019.2`
* `aswf/ci-opencue:2018.2`, `aswf/ci-opencue:2019.2`, `aswf/ci-opencue:2020.2`
* `aswf/ci-openvdb:2018.2`, `aswf/ci-openvdb:2019.2`, `aswf/ci-openvdb:2020.2`



## 2020-02-17

### Added

* `aswfdocker packages` lists all CI packages.
* `aswfdocker images` lists all CI images.
* `aswfdocker migrate` allows migration of Docker packages from one organization to another.
* `aswfdocker build` builds Docker CI packages and CI images.
* `aswfdocker getdockerorg` prints the current Docker Hub organization to use.
* `aswfdocker getdockerpush` prints if the images should be pushed.

### Removed

* All Bash scripts...



## 2020-02-12

### Changed

* Updated `aswf/ci-vfxall:2019.2` with patch for USD-19.11 for DTS bug discussed here: <https://github.com/Autodesk/maya-usd/pull/198>



## 2019-12-21

### Added

* New `aswf/ci-opencue:2020.1` image: [#21](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/21)



## 2019-12-16

### Changed

* All CI images have been rebuilt from Docker packages, they should be identical to the previous `.0` version:

  * `aswf/ci-common:1.1`
  * `aswf/ci-base:2018.1`, `aswf/ci-base:2019.1`, `aswf/ci-base:2020.1`
  * `aswf/ci-openexr:2018.1`, `aswf/ci-openexr:2019.1`, `aswf/ci-openexr:2020.1`
  * `aswf/ci-ocio:2018.1`, `aswf/ci-ocio:2019.1`
  * `aswf/ci-opencue:2018.1`, `aswf/ci-opencue:2019.1`, `aswf/ci-opencue:2020.1`
  * `aswf/ci-openvdb:2018.1`, `aswf/ci-openvdb:2019.1`, `aswf/ci-openvdb:2020.1`

### Added

* `aswf/ci-usd:2019.1`: contains all required packages to build USD
* `aswf/ci-vfxall:2019.1`: contains USD-19.11



## 2019-09-13

### Added

* `aswf/ci-opencue:2019.0`: new OpenCue image with Java: [#15](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/15)



## 2019-09-11

### Fixed

* Fixed system Python in all images: [#14](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/14)



## 2019-08-31

### Added

* Added `aswf/ci-openvdb:2020.0`: [#12](https://github.com/AcademySoftwareFoundation/aswf-docker/issues/12)
