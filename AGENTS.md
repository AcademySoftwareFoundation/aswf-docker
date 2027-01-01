# AGENTS.md - Coding Agent Guide for aswf-docker

## Project Overview

**aswf-docker** builds and manages Docker CI images and Conan packages for the
[Academy Software Foundation (ASWF)](https://www.aswf.io/) VFX Platform. It
provides standardized build environments for VFX software across multiple
platform years (2023-2027).

## Repository Structure

```
aswf-docker/
├── ci-*/                  # Docker image directories (18 images)
│   ├── Dockerfile         # AUTO-GENERATED - do not edit manually
│   ├── README.md          # AUTO-GENERATED - do not edit manually
│   └── image.yaml         # Source specification for the image
├── python/
│   └── aswfdocker/        # Main Python package
│       ├── cli/           # Click CLI entry point (aswfdocker.py)
│       ├── data/          # Jinja2 templates, versions.yaml
│       ├── tests/         # Unit tests (pytest)
│       ├── builder.py     # Docker buildx bake orchestration
│       ├── dockergen.py   # Jinja2 template rendering (Dockerfiles, READMEs, Conan profiles)
│       ├── index.py       # Version/package index from YAML
│       ├── releaser.py    # GitHub release automation
│       └── ...
├── packages/
│   ├── conan/recipes/     # 116+ Conan package recipes (vendored)
│   ├── conan/settings/    # Conan profile settings (profiles/ is auto-generated)
│   └── common/            # Shared build utilities
├── scripts/               # Shell utilities, VFX scripts, tests
├── .github/workflows/     # CI: python.yml, docker-builds.yml, python-sonar.yml, release-*.yml, check-release.yml
├── .github/actions/       # setup-aswfdocker composite action (uv, Python, uv sync) used by the workflows
├── versions.yaml          # Symlink to python/aswfdocker/data/versions.yaml
└── pyproject.toml         # Python project config (uv, pytest, ruff)
```

### Key Concepts

- **versions.yaml**: Central version registry with one section per VFX Platform
  year (e.g. `2027`) holding all its pins, toolchain included, and its
  current release's `minor_version`. A `<year>-clang<N>` version (e.g.
  `2027-clang22`) is derived from each of the year's `clang_versions`, for
  per-clang images and `per_clang_packages`.
- **ci-images** (in versions.yaml): every image, built for each year's release
  as `<year>.<minor>` (or `<year>-clang<N>.<minor>` when `per_clang`).
- **image.yaml**: Per-image specs listing packages, base image, and metadata.
- **Dockerfiles and Conan profiles are generated**: From Jinja2 templates via
  `aswfdocker dockergen`. Never edit `ci-*/Dockerfile`, `ci-*/README.md`, or
  `packages/conan/settings/profiles/*` directly.
- **Docker buildx bake**: Builds are orchestrated via JSON bake files generated
  by `python/aswfdocker/builder.py`.

## Development Setup

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install all dependencies (including dev)
uv sync --all-extras

# Run the CLI
uv run aswfdocker --help
```

## Common Commands

### Testing & Linting

```bash
# Run unit tests
uv run pytest python/aswfdocker

# Type checking
uv run mypy python/aswfdocker

# Linting (ruff check, rules set in pyproject.toml; any finding fails)
uv run ruff check

# Formatting (ruff format, targets Python 3.11; files to format are set in pyproject.toml)
uv run ruff format

# GitHub Actions workflow security audit
uv run zizmor .github/workflows .github/actions

# GitHub Actions workflow and action correctness check (with shellcheck on run: scripts)
uv run jactionlint

# Shell script check (shellcheck on every shell script except vendored Conan recipes)
uv run pre-commit run shellcheck --all-files

# Dockerfile check (hadolint, with shellcheck on RUN instructions; rules ignored in .hadolint.yaml)
uv run pre-commit run hadolint --all-files

# GitHub Actions lockfile check (.github/workflows/actions.lock; regenerate with `gh actions-lock`)
gh actions-lock --verify

# Run all pre-commit hooks
uv run pre-commit run --all-files

# Verify generated Dockerfiles and Conan profiles are up to date
uv run aswfdocker dockergen --check
```

### Building Images

```bash
# Build a specific image group and version
uv run aswfdocker build --ci-image-type IMAGE --group base --version 2026 --push NO

# Build Conan packages
uv run aswfdocker build --ci-image-type PACKAGE --group vfx --version 2027 --push NO

# Build a package and everything it requires within its group, in dependency order
uv run aswfdocker build --ci-image-type PACKAGE --target-to openexr --version 2027 --push NO

# Dry run (show commands without executing)
uv run aswfdocker build --ci-image-type IMAGE --group base --version 2026 --dry-run
```

### Regenerating Dockerfiles and Conan profiles

```bash
# Regenerate all Dockerfiles, READMEs, and Conan profiles from templates
uv run aswfdocker dockergen

# Check that all generated files are up to date (used in CI)
uv run aswfdocker dockergen --check
```

## Code Conventions

- **Copyright header** on new source files project-wide (Python, shell
  scripts, Jinja2 templates, etc.), where appropriate for the file type:
  `# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.`
  `# SPDX-License-Identifier: Apache-2.0`
  This does not apply to vendored Conan recipes (which keep upstream's own
  license header — see the vendored-recipes rules below) or to
  auto-generated/pure-data files (e.g. `image.yaml`, generated Dockerfiles).

### Python

- **Python >= 3.11** required
- **Ruff** formatting (`ruff format`, target: py311). Vendored Conan recipes in
  `packages/conan/recipes/` are excluded from formatting.
- **MyPy** strict type checking (Python 3.11 target)
- **Ruff** linting (`ruff check`, rules in `[tool.ruff.lint]` in `pyproject.toml`): any
  finding fails; disable a check inline with `# noqa: <code> <reason>` if it really
  doesn't apply
- **Naming**: PascalCase classes, snake_case functions/variables, UPPER_CASE constants

### Docker Images

- Image names: `ci-{name}` (e.g., `ci-base`, `ci-openexr`)
- Tags: `{major_version}` and `{major_version}.{minor_version}`, or
  `{major_version}-clang{N}` and `{major_version}-clang{N}.{minor_version}`
  (e.g., `2026-clang20.9`);
  `ci-common`/`ci-baseos-gl-conan` for 2023-2027 also keep their legacy
  `{legacy_common_version}` tags (e.g., `6-clang20`)
- Docker orgs: `aswf` (production), `aswftesting` (testing), `aswflocaltesting` (local)
- OCI metadata labels are set automatically from templates

### Version Management

- All package versions are defined in `versions.yaml`
- Each year's `<year>-clang<N>` versions (e.g., `2026-clang20`) inherit all of
  the year's pins, overriding only the clang version
- `--version 2026` also selects every `2026-clang<N>` version; Conan packages
  are built for every year pinning their version, in the release's
  `vfx<year>_<minor>` channel (e.g. `vfx2027_4`), inside the
  `ci-baseos-gl-conan:<year>.<minor>` image
- Bumping a year's `minor_version` starts a new release: none of the previous
  release's Conan packages are reused
- The `major_version` field maps to VFX Platform years
- When a package with a `scripts/vfx/build_<package>.sh` script changes
  version, review that script as well as the Conan recipe: port its
  version-specific code and inline (heredoc) patches to the new version,
  like the recipe's `patches/`, and check with
  `scripts/tests/test_vfx_build_scripts.sh`

## CI/CD Workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `python.yml` | Push/PR | Pre-commit hooks: ruff format, ruff check, pytest, mypy, zizmor, jactionlint, shellcheck, hadolint, merge conflict markers; dockergen --check; GitHub Actions lockfile verification |
| `docker-builds.yml` | Push/PR | Quick (~15 min) build check for 2027 and 2026: the ci-baseos-gl-conan image, then CMake, libtiff and OpenJPH with their dependencies, from source with the local Conan cache only |
| `python-sonar.yml` | Push to main | Code quality analysis with SonarCloud |
| `release-packages.yml` | `workflow_dispatch` from `aswfdocker release -t PACKAGE`, or `release-all.yml` | Build Conan packages from a commit + upload to Artifactory (one job per version) |
| `release-images.yml` | `workflow_dispatch` from `aswfdocker release -t IMAGE`, or `release-all.yml` | Build images from a commit + push to Docker Hub, then publish the draft GitHub release of each (one job per version) |
| `release-all.yml` | `workflow_dispatch` from `aswfdocker release --full-release` | Release every package and image of the given years, in dependency order |
| `check-release.yml` | Called by the release workflows | Check release inputs, and that the commit is on a branch of the repository |

## Git Conventions

- **Signed-off commits required**: Use `git commit -s`
- **Rebase-only merging** (no squash/merge commits) for linear history
- **Branch model**: OneFlow - all work on `main`, release branches for bug fixes
- **Release tags**: `v{major}.{minor}.{patch}`
- **Release branches**: `RB-{major}.{minor}`

## Important Warnings

1. **Never edit `ci-*/Dockerfile` or `ci-*/README.md` directly** - these are
   generated from Jinja2 templates. Edit the templates in
   `python/aswfdocker/data/` and the specs in `ci-*/image.yaml` instead, then
   run `uv run aswfdocker dockergen`.
2. **Never edit `packages/conan/settings/profiles/*` directly** - these are
   generated from Jinja2 templates in `python/aswfdocker/data/`. To update
   package versions edit `versions.yaml`; to change profile structure edit
   `conan-profile-vfx.jinja2`, then run
   `uv run aswfdocker dockergen`.
3. **Conan recipes in `packages/conan/recipes/` are mostly vendored** from Conan Center
   Index:
   - They are excluded from ruff formatting and SonarCloud analysis.
   - They retain the overall MIT license from Conan Center Index (even the recipes
     which are unique to this project).
   - **The `# ASWF:` comment-marking convention below applies *only* to recipes
     classified `"class": "cci"` in `packages/conan/recipes/conan-center-index-upstream.json`**
     — i.e. recipes genuinely vendored from an upstream CCI recipe, where there's an
     upstream baseline to diff against and deviations from it need explaining. Recipes
     classified `"unique"` or `"system"` in that same file are ASWF's own code with no
     upstream to diverge from, and this convention does not apply to them, or to
     anything outside `packages/conan/recipes/` (Python under `python/aswfdocker/`,
     Dockerfiles/`image.yaml`, `versions.yaml`, shell scripts, CI workflows, etc.) —
     `# ASWF:` tags there are redundant, since all of that code is already ASWF's own
     and has no upstream recipe to compare against.
   - For `"cci"`-classed recipes: local modifications should be kept to a minimum.
     Every deviation from the upstream CCI recipe **must** be marked with an `# ASWF:`
     comment (Python) or `# ASWF:` comment (CMake/shell) that explains *why* the change
     is needed, not just *what* it does. The comment goes on the same line as a
     one-liner, or on the line immediately above a multi-line block. Removed upstream
     code should be commented out rather than deleted, with an `# ASWF:` explanation,
     so the diff from upstream stays readable. Examples of correct style:
     ```python
     self.requires("expat/[>=2.6.2 <3]")  # ASWF: use Conan expat instead of system one
     # ASWF: imath does not use CMakeDeps, so we set Python hints directly
     tc.variables["Python3_EXECUTABLE"] = py_exe
     # self.requires("ncurses/6.4")  # ASWF: ncurses not a Conan package in this project
     ```
   - When vendoring a new CCI recipe (see "Building Conan Packages" in
     `CONTRIBUTING.md`), in `package()`:
     - Comment out code removing the package's CMake files (typically
       `rmdir(self, os.path.join(self.package_folder, "lib", "cmake"))`) with an
       `# ASWF:` explanation: they help builds outside of Conan.
     - Leave the license `copy()` to `licenses/` as upstream has it: don't add a
       `self.name` subdirectory, the `aswf_deploy` deployer keeps each package's
       licenses apart (some older recipes still have that change).
4. **`versions.yaml` is a symlink** to `python/aswfdocker/data/versions.yaml`.
5. The `migrate` and `download` CLI commands are **deprecated**.
6. Conan packages are built inside a container and the results are stored in a
   BuildKit cache which is not directly accessible.
7. **Conan packages are only uploaded to Artifactory from GitHub Actions**, the
   only place holding the Artifactory credentials (and, in future, package
   signing keys): `aswfdocker build -t PACKAGE --push YES` refuses to run
   elsewhere. Local package builds only use the local Conan cache.
   `aswfdocker release -t PACKAGE` starts `release-packages.yml` via the
   GitHub API (no GitHub release or tag is created).
8. **Images are only pushed to Docker Hub from GitHub Actions**, the only place
   holding the Docker Hub token (and, in future, image signing keys):
   `aswfdocker build --push YES` (or `--push AUTO` resolving to a push) and
   `aswfdocker pushoverview` refuse to run elsewhere.
   `aswfdocker release -t IMAGE` creates draft GitHub releases of the images
   (attributed to the person releasing) and starts `release-images.yml` via
   the GitHub API, which publishes them once the images are pushed
   (`aswfdocker publishreleases`, GitHub Actions only), with each image's
   SBOM (`/usr/local/aswf/sbom.cdx.json`, exported by `aswfdocker
   exportsboms`) attached before publishing.
