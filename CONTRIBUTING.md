# Contributing to aswf-docker

Thank you for your interest in contributing to aswf-docker. This document
explains our contribution process and procedures:

* [Getting Information](#Getting-Information)
* [Legal Requirements](#Legal-Requirements)
* [Development Workflow](#Development-Workflow)
* [Versioning Policy](#Versioning-Policy)
* [Creating a Release](#Creating-a-Release)

## Getting Information

There are three primary ways to connect with the aswf-docker project:

* The [TAC mailing list](https://lists.aswf.io/g/tac):
  This is a general mailing list which can be used to discuss CI issues, please
  use the `#ci-working` tag.

* The [ASWF Slack workspace](http://slack.aswf.io/):
  The CI working group has a channel `#wg-ci` for discussions.

* [GitHub Issues](https://github.com/AcademySoftwareFoundation/aswf-docker/issues): GitHub
  Issues are used both to track bugs and to discuss feature requests.

### How to Report a Bug

aswf-docker use GitHub's issue tracking system for bugs and enhancements:
https://github.com/AcademySoftwareFoundation/aswf-docker/issues

If you are submitting a bug report, please be sure to note which
Docker image you are using. Please give a specific account of

* what you tried
* what happened
* what you expected to happen instead

with enough detail that others can reproduce the problem.

### How to Request a Change

Open a GitHub issue: https://github.com/AcademySoftwareFoundation/aswf-docker/issues .

Describe the situation and the objective in as much detail as
possible. Feature requests will almost certainly spawn a discussion
among the project community.

### How to Contribute a Bug Fix or Change

To contribute code to the project, you will need:

* A good knowledge of git.

* A fork of the GitHub repo.

* An understanding of the project's development workflow.

* Legal authorization: although the project does not currently require a Contributor
  License Agreement, all commits are required to be signed off. See below for details.

## Legal Requirements

aswf-docker is a project of the Academy Software Foundation and follows the
open source software best practice policies of the Linux Foundation.

### License

aswf-docker is licensed under the [Apache-2.0](LICENSE.md)
license. Contributions to the project should abide by that standard
license. The exception is the `packages/conan/recipes/`
hierarchy: since most of these are vendored from the
[Conan Center Index](https://github.com/conan-io/conan-center-index), all
recipes retain that project's MIT license.

### Commit Sign-Off

Every commit must be signed off.  That is, every commit log message
must include a "`Signed-off-by`" line (generated, for example, with
"`git commit --signoff`"), indicating that the committer wrote the
code and has the right to release it under the [Apache-2.0](LICENSE.md)
license. See [Contribution Sign-Off](https://github.com/AcademySoftwareFoundation/tac/blob/main/process/contributing.md#contribution-sign-off)
for more information on this requirement.

## Development Workflow

### Git Basics

Working with aswf-docker requires understanding a significant amount of
Git and GitHub based terminology. If you're unfamiliar with these
tools or their lingo, please look at the [GitHub
Glossary](https://help.github.com/articles/github-glossary/) or browse
[GitHub Help](https://help.github.com/).

To contribute, you need a GitHub account. This is needed in order to
push changes to the upstream repository, via a pull request.

You will also need Git installed on your local development machine. If
you need setup assistance, please see the official [Git
Documentation](https://git-scm.com/doc).

### Docker Basics

You will also need to understand how Docker images are built and how
to test them. The `aswfdocker` Python utility wraps many of the complexities
of the Docker build process and must be installed locally before starting.
Please read the Python [README.md](python/README.md) file for further instructions.

Docker must be configured to use the `docker` driver, rather than the newer
`docker-container` driver. Tools such as `docker/setup-buildx-action` (used in
GitHub Actions) create a `docker-container` builder and set it as the active
builder, which can also happen on local installations. You can use the command:

```
docker buildx ls
```

to see how your installation is configured, and if necessary:

```
docker buildx use default
```

to switch back to using the `docker` driver.

### Repository Structure and Commit Policy

The aswf-docker repository uses a simple branching and merging strategy.

All development work is done directly on the main branch. The main
branch represents the bleeding-edge of the project and most
contributions should be done on top of it.

After sufficient work is done on the main branch and the aswf-docker
leadership determines that a release is due, we will bump the relevant
internal versioning and tag a commit with the corresponding version
number, e.g. v2.0.1. Each Minor version also has its own "Release
Branch", e.g. RB-1.1. This marks a branch of code dedicated to that
Major.Minor version, which allows upstream bug fixes to be
cherry-picked to a given version while still allowing the main
branch to continue forward onto higher versions. This basic repository
structure keeps maintenance low, while remaining simple to understand.

To reiterate, the main branch represents the latest development
version, so beware that it may include untested features and is not
generally stable enough for release.  To retrieve a stable version of
the source code, use one of the release branches.

### The Git Workflow

This development workflow is sometimes referred to as
[OneFlow](https://www.endoflineblog.com/oneflow-a-git-branching-model-and-workflow). It
leads to a simple, clean, linear edit history in the repo.

The aswf-docker GitHub repo allows rebase merging and disallows merge
commits and squash merging. This ensures that the repo edit history
remains linear, avoiding the "bubbles" characteristic of the
[GitFlow](https://www.endoflineblog.com/gitflow-considered-harmful)
workflow.

### Use the Fork, Luke.

In a typical workflow, you should **fork** the aswf-docker repository to
your account. This creates a copy of the repository under your user
namespace and serves as the "home base" for your development branches,
from which you will submit **pull requests** to the upstream
repository to be merged.

Once your Git environment is operational, the next step is to locally
**clone** your forked aswf-docker repository, and add a **remote**
pointing to the upstream aswf-docker repository. These topics are
covered in the GitHub documentation [Cloning a
repository](https://help.github.com/articles/cloning-a-repository/)
and [Configuring a remote for a
fork](https://help.github.com/articles/configuring-a-remote-for-a-fork/),
but again, if you need assistance feel free to reach out on the
aswf-docker-dev@lists.aswf.io mail list.

### Pull Requests

Contributions should be submitted as GitHub pull requests. See
[Creating a pull request](https://help.github.com/articles/creating-a-pull-request/)
if you're unfamiliar with this concept.

The development cycle for a code change should follow this protocol:

1. Create a topic branch in your local repository, following the naming format
"feature/<your-feature>" or "bugfix/<your-fix>".

2. Make changes, compile, and test thoroughly. Code style should match existing
style and conventions, and changes should be focused on the topic the pull
request will be addressing. Make unrelated changes in a separate topic branch
with a separate pull request.

3. Push commits to your fork.

4. Create a GitHub pull request from your topic branch.

5. Pull requests will be reviewed by project Committers and Contributors,
who may discuss, offer constructive feedback, request changes, or approve
the work.

6. Upon receiving the required number of Committer approvals (as
outlined in [Required Approvals](#required-approvals)), a Committer
other than the PR contributor may merge changes into the main
branch.

### Code Review and Required Approvals

Modifications of the contents of the aswf-docker repository are made on a
collaborative basis. Anyone with a GitHub account may propose a
modification via pull request and it will be considered by the project
Committers.

Pull requests must meet a minimum number of Committer approvals prior
to being merged. Rather than having a hard rule for all PRs, the
requirement is based on the complexity and risk of the proposed
changes, factoring in the length of time the PR has been open to
discussion. The following guidelines outline the project's established
approval rules for merging:

* Core design decisions, large new features, or anything that might be
perceived as changing the overall direction of the project should be
discussed at length in the mail list before any PR is submitted, in
order to: solicit feedback, try to get as much consensus as possible,
and alert all the stakeholders to be on the lookout for the eventual
PR when it appears.

* Small changes (bug fixes, docs, tests, cleanups) can be approved and
merged by a single Committer.

* Big changes that can alter behavior, add major features, or present
a high degree of risk should be signed off by TWO Committers, ideally
one of whom should be the "owner" for that section of the codebase (if
a specific owner has been designated). If the person submitting the PR
is him/herself the "owner" of that section of the codebase, then only
one additional Committer approval is sufficient. But in either case, a
48 hour minimum is helpful to give everybody a chance to see it,
unless it's a critical emergency fix (which would probably put it in
the previous "small fix" category, rather than a "big feature").

* Escape valve: big changes can nonetheless be merged by a single
Committer if the PR has been open for over two weeks without any
unaddressed objections from other Committers. At some point, we have
to assume that the people who know and care are monitoring the PRs and
that an extended period without objections is really assent.

Approval must be from Committers who are not authors of the change. If
one or more Committers oppose a proposed change, then the change
cannot be accepted unless:

* Discussions and/or additional changes result in no Committers
objecting to the change. Previously-objecting Committers do not
necessarily have to sign-off on the change, but they should not be
opposed to it.

### Test Policy

All functionality in the aswfdocker Python library must be covered by an automated
test.

* Any new functionality should be accompanied by a test that validates
  its behavior.

* Any change to existing functionality should have tests added if they
  don't already exist.

Pre-commit hooks need to be installed by running `pre-commit install`, and
tests can be run manually by running `pre-commit run --all-files`.

## Coding Style

#### Formatting

[Ruff](https://docs.astral.sh/ruff/formatter/)'s formatter (`ruff format`, compatible with Black's style) is the
automatic formatter of choice for aswf-docker and runs as a pre-commit hook. Its configuration is in
`pyproject.toml`, which excludes the vendored Conan recipes in `packages/conan/recipes/`.

#### Naming Conventions

We follow PEP-8 naming convention which is also checked before any commit by the
[Ruff](https://docs.astral.sh/ruff/linter/) linter (`ruff check`), along with the other lint rules set in
`pyproject.toml`. A check that really doesn't apply can be disabled inline with `# noqa: <code>`, followed by the
reason.

#### GitHub Actions Workflows

Before any commit, workflows in `.github/workflows/` and actions in `.github/actions/`
are checked for correctness by [jactionlint](https://github.com/jdx/jactionlint)
(workflow syntax, `${{ }}` expressions, inputs of actions and reusable workflows, and
`run:` scripts with shellcheck), and audited for security issues by
[zizmor](https://docs.zizmor.sh/). jactionlint only runs its `correctness` profile
([.github/jactionlint.yaml](.github/jactionlint.yaml)), as zizmor covers security. In particular,
inputs and secrets go through the environment of the steps needing them rather than
being expanded into scripts, secrets are only given to the steps that use them, actions
are locked to a commit SHA, and every workflow sets minimal `permissions`.

Actions are referenced by their full version tag (e.g. `actions/checkout@v7.0.1`), and the
commit each tag resolves to is recorded in the
[GitHub Actions workflow lockfile](https://docs.github.com/actions/concepts/security/workflow-dependency-lockfiles)
[.github/workflows/actions.lock](.github/workflows/actions.lock): that commit is the one
GitHub runs, and a run fails if the tag no longer points to it. The lockfile is generated, never
edited by hand, with the [gh-actions-lock](https://github.com/github/gh-actions-lock) GitHub
CLI extension:

```bash
gh extension install github/gh-actions-lock --pin v0.5.1
# After adding or changing an action in a workflow, update the lockfile and review its diff
gh actions-lock
# Check the lockfile is up to date, as the actions-lock job of python.yml does
gh actions-lock --verify
```

Every job running `aswfdocker` sets it up with the
[setup-aswfdocker](.github/actions/setup-aswfdocker/action.yml) composite action
(uv, Python and the project's dependencies, with `dev: 'true'` adding the dev
dependencies), right after `actions/checkout`. It is referenced as
`$/.github/actions/setup-aswfdocker`, so the action comes from the commit the workflow
runs from, rather than from the commit checked out.

The SonarCloud analysis ([python-sonar.yml](.github/workflows/python-sonar.yml)) runs on
pushes to `main` when a `SONAR_TOKEN` repository secret exists, so forks skip it. To
analyse a fork in your own SonarCloud project, set the `SONAR_TOKEN` secret and the
`SONAR_ORGANIZATION` and `SONAR_PROJECT_KEY` repository variables.

#### Shell Scripts

Before any commit, shell scripts (in `scripts/`, and any other file pre-commit identifies as
a shell script, except vendored Conan recipes) are checked by
[ShellCheck](https://www.shellcheck.net/) (`uv run shellcheck <script>`), with the optional checks
enabled in [.shellcheckrc](.shellcheckrc) (scripts are bash, so tests use `[[ ]]`). Any finding fails;
if one really doesn't apply, for instance a variable holding a list of packages left unquoted
on purpose, disable it on the line above the command with a
`# shellcheck disable=SC<code>` directive, below a comment explaining why.

#### Dockerfiles

Before any commit, Dockerfiles are checked by [hadolint](https://github.com/hadolint/hadolint)
(`uv run hadolint <Dockerfile>`), which also runs ShellCheck on the shell commands of `RUN`
instructions. hadolint can't read the Jinja2 templates most Dockerfiles are generated from, but
`aswfdocker dockergen --check` keeps the generated Dockerfiles in step with them, so a finding
in a generated Dockerfile is fixed in its `image.yaml` or template. Rules not applying to CI
images are ignored in [.hadolint.yaml](.hadolint.yaml). Any other finding fails; if one really
doesn't apply to an instruction, disable it on the line above with a
`# hadolint ignore=DL<code>` comment, below a comment explaining why.

#### Copyright Notices

All new source files should begin with a copyright and license stating:

    # Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
    # SPDX-License-Identifier: Apache-2.0

## Versioning Policy

Any non-trivial change to the Docker images should be followed by incrementing
the corresponding image version. We use MAJOR.MINOR versioning for all images.
Versioning is further explained in the [README](README.md#version) file.

## Building Conan Packages

The [Conan](https://conan.io) [Reference Documentation](https://docs.conan.io/en/latest/reference.html) is a great way to discover and learn all about the Conan package manager.

The AcademySoftwareFoundation has an [Artifactory](https://linuxfoundation.jfrog.io/ui/packages) server which hosts all `aswf` Conan packages.
Credentials of the artifactory server are maintained by the Linux Foundation and are not known by the ASWF crew, new packages get uploaded via GitHub organisation secrets.
Conan packages can therefore only be uploaded by GitHub Actions builds: `aswfdocker build -t PACKAGE --push YES` refuses to run anywhere else, and
local builds only ever use the local Conan cache.

### Getting started

Use the existing recipes as an example, and borrow from the MIT-licensed
[Conan Center Index](https://github.com/conan-io/conan-center-index/tree/master/recipes).

Follow the great instructions there:
[Conan Center Index - How to add Packages](https://github.com/conan-io/conan-center-index/blob/master/docs/how_to_add_packages.md),
but you can mostly ignore the `config.yml` instructions as the aswfdocker `versions.yaml` already
takes care of listing all the maintained package versions. If required `config.yml` can still be used when completely different recipes are require for
major package versions, see the `onetbb` package for an example.

Then ensure the ASWF-specific settings are added in the `conanfile.py`, as well as ASWF-specific versions and patches in `conandata.yml`. This project attempts to minimize local changes to the recipes which originate in the Conan Center Index. Local changes to recipes vendored from CCI should be marked with a `# ASWF` comment,
and upstream code which does not apply should be commented out rather than deleted. For simple recipes, the required changes may be as minimal as:

- adding a [SPDX license header](https://spdx.dev/learn/handling-license-info/)
```
# Copyright (c) Contributors to the conan-center-index Project. All rights reserved.
# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: MIT
```

- comment out the call that removes the `cmake` directory: we want to be able to use
these Conan packages outside the context of Conan, and thus want to retain the
generated `.cmake` files:
```
        # ASWF: keep cmake files, delete pkgconfig files
        # rmdir(self, os.path.join(self.package_folder, "lib", "cmake"))
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))
```

- leave the license files where the upstream recipe puts them (`licenses/` in the
package folder): the `aswf_deploy` deployer already keeps each package's licenses
apart when packages are deployed together into an image, so there's no need to
add a per-package (`self.name`) directory.

To help minimize changes to the standard Conan recipes, Conan `profiles` are used to
override specific package versions in the recipes. The profiles in
[`packages/conan/settings/profiles/`](https://github.com/AcademySoftwareFoundation/aswf-docker/blob/main/packages/conan/settings/profiles/)
are **automatically generated** from Jinja2 templates by `aswfdocker dockergen`,
with all version numbers drawn from
[`versions.yaml`](https://github.com/AcademySoftwareFoundation/aswf-docker/blob/main/python/aswfdocker/data/versions.yaml)
as the single source of truth. Never edit the profile files directly; update
`versions.yaml` and re-run `aswfdocker dockergen`.

The generated profiles use Conan 2.x's native Jinja2 support to inject the
Conan user/org at runtime: the `ASWF_PKG_ORG` environment variable (set to
`aswf` or `aswftesting` by the build system) is resolved when Conan loads the
profile, so a single set of profile files serves both organizations.

When a sufficiently recent package is provided by the underlying OS distribution, packages labeled as version `system` are created which are thin wrappers around system installed components, and the Conan profile is used to remap `requires()`
call to specific versions to these wrapper packages. Confusingly some will have an actual version number since some dependent packages check for acceptable version ranges. Even though VFX Platform years indirectly specify the Enterprise Linux base image
through the glibc requirement, base image component versions can change over time, which can result in failed dependency checks when a wrapper package with an
explicit version no longer matches the package in the base image. A better versioning scheme would be desirable for these wrapper packages.

You can use the `aswfdocker conandiff` command to view, and optionally pull in, updates
from the upstream Conan Center Index (CCI) recipes that our recipes in
`packages/conan/recipes/` are vendored from. Upstream tracking state lives in a single
manifest, [`packages/conan/recipes/conan-center-index-upstream.json`](https://github.com/AcademySoftwareFoundation/aswf-docker/blob/main/packages/conan/recipes/conan-center-index-upstream.json),
rather than in the historical per-file `# From: https://...` header comments (those
headers are now legacy/informational only — no tooling reads them anymore, and they will
be removed from the recipe files in a future PR).

Every recipe in the manifest is classified as one of:

- `cci`: vendored from CCI, with one tracked SHA per upstream folder (or one per version
  folder, for recipes that have real multi-version CCI
  layouts specified in a `config.yml` file). Only `cci` recipes are ever diffed or merged against upstream.
- `unique`: not tracked against any upstream (recipes unique to this project).
- `system`: a thin wrapper around a system-installed package; never diffed either.

#### Checking for updates

```
$ aswfdocker conandiff --target minizip-ng
Found outdated recipe:
  Recipe: minizip-ng
  Folder: all
  Current SHA: 156d3592a823c0d3d297d8c365eee01f27532a49
  Found 1 newer commits:
    Commit: 7e056a381694e0fd0b791b9fd06d87d391f461c0
    Diff URL: https://github.com/conan-io/conan-center-index/commit/7e056a381694e0fd0b791b9fd06d87d391f461c0
    Timestamp: 2024-12-31 14:55:30+00:00
    Message: minizip-ng: add version 4.0.7 (#26112)
```

Like `aswfdocker build`, `conandiff` accepts `--group`/`-g` (a group name from
`versions.yaml`) and `--target`/`-tg` (a specific recipe name) to limit which recipes are
checked; with neither, every `cci` recipe in the manifest is checked.

#### Pulling in upstream changes with `--merge`

Before merging, `aswfdocker conandiff --merge --dry-run --target <name>` shows exactly
what changed **upstream** — a unified diff of each affected file's content between the
tracked SHA and the current upstream HEAD — and whether it would merge cleanly into our
copy of the recipe, without touching any local files:

```
$ aswfdocker conandiff --merge --dry-run --target minizip-ng

minizip-ng: all/conanfile.py (modified)
--- a/conanfile.py@156d3592a823
+++ b/conanfile.py@7e056a381694
@@ -42,7 +42,7 @@
     def export_sources(self):
-        export_conandata_patches(self)
+        export_conandata_patches(self)  # keep patches in sync

minizip-ng: merge would be clean
  would merge: conanfile.py
```

Both `--merge` and `--merge --dry-run` also warn when upstream dropped a version from
`conandata.yml` that `versions.yaml` still uses: a clean merge can silently remove it
from our copy, where it needs to be kept, along with any files it needs such as patches.
They also list the files in our copy which upstream doesn't have (removed upstream, or
added by us), marking patches `conandata.yml` doesn't use, which can likely be deleted, and
warn about patches `conandata.yml` uses which don't exist.

Once you've reviewed what upstream actually changed, `aswfdocker conandiff --merge
--target <name>` (no `--dry-run`) attempts a real 3-way merge of those changes into your
locally-modified recipe files, using `git merge-file` — the same mechanism `git merge`
itself uses per-file, so a clean merge is applied automatically and a conflicting one
leaves familiar `<<<<<<<`/`=======`/`>>>>>>>` conflict markers in place for you to resolve
by hand. `--merge` always requires `--group`/`--target` (it refuses to run unscoped, to
avoid rewriting every vendored recipe's files in one shot), and it refuses to touch a
recipe directory with uncommitted changes unless you pass `--force`.

`--merge` also records in the manifest the upstream commit each recipe was merged from,
conflicts or not, so it can't be forgotten after a long merge: resolve any conflicts before
committing (a pre-commit hook rejects files with conflict markers). Pass
`--no-update-manifest` to leave the manifest alone. If you merge upstream changes by hand
instead, run `aswfdocker conandiff --update-manifest --target <name>` to record the latest
upstream SHA.

### Peeking into the Conan cache

When building a Conan package, `aswfdocker build` uses [packages/common/Dockerfile](packages/common/Dockerfile), which keeps
the Conan cache of local package builds in a [Docker cache mount](https://docs.docker.com/build/cache/optimize/#use-cache-mounts)
(and likewise the [ccache](https://ccache.dev/) cache):

```
RUN --mount=type=cache,id=aswf-conan-cache-${ASWF_VFXPLATFORM_VERSION},sharing=locked,target=/opt/conan_home/d \
    --mount=type=cache,id=aswf-ccache,sharing=shared,target=/tmp/ccache \
    --mount=type=bind,rw,target=/opt/conan_home/.conan2,source=packages/conan/settings \
    --mount=type=bind,rw,target=/opt/conan_home/recipes,source=packages/conan/recipes \
    ...
```

By default the Conan cache lives in the `$CONAN_HOME/p` directory (where settings and profiles also live) but we relocate it to `${ASWF_CONAN_HOME}/d` by setting `core.cache:storage_path = /opt/conan_home/d` in `global.conf`
as per [Storage Configurations](https://docs.conan.io/2/reference/config_files/global_conf.html#storage-configurations).
The images install their Conan packages from the same cache mount.

Each VFX Platform year has a Conan cache of its own, e.g. `aswf-conan-cache-2027` for 2027 and its `2027-clang<N>`
versions: Conan's SQLite database (see below) can only be used by one Conan process at a time, which `sharing=locked`
ensures, so with a cache per year package builds of different years don't have to wait for each other. Packages are
never shared between years anyway, each release having its own Conan channel (e.g. `vfx2027_5`). The ccache cache
(`aswf-ccache`) is shared by all years, and by builds running at the same time (`sharing=shared`): ccache is made for
concurrent use. Conan's download cache (`aswf-conan-downloads`), used by image builds, is also shared by all years.

In the cache, the `b` directory holds a directory for each build of each package, named after the first 5 letters of the
package name and a hash (not great when so many package names start with "open"...). The build log shows each package's
folder, e.g. `Package folder /opt/conan_home/d/b/openu558ee43b2e39b/p`. Each has a `b` directory with the output of the build,
and a `p` directory with the Conan package as installed in the images:

```
$ ls /opt/conan_home/d/b/qted742db53b77e
b  d  p
$ ls /opt/conan_home/d/b/qted742db53b77e/p
bin  conaninfo.txt  conanmanifest.txt  doc  include  lib  libexec  licenses  metatypes  mkspecs  modules  phrasebooks  plugins  qml  resources  translations
```

Only build steps can access a cache mount. To look inside it, run your commands in a throwaway build which mounts it
read-only, for instance to list the libraries each OpenImageIO build links to:

```
docker buildx build --progress plain --output type=cacheonly --build-arg STAMP=$(date +%s) - <<'EOF'
FROM aswftesting/ci-baseos-gl-conan:2027
ARG STAMP
RUN --mount=type=cache,id=aswf-conan-cache-2027,sharing=locked,readonly,target=/opt/conan_home/d \
    cd /opt/conan_home/d/b && \
    for lib in openi*/p/lib/libOpenImageIO.so; do echo "$lib"; readelf -d "$lib" | grep NEEDED; done
EOF
```

- The cache mount `id` must be the year's, `aswf-conan-cache-<year>` as in `packages/common/Dockerfile`, otherwise
  you get a new, empty cache.
- `STAMP` changes on every run, otherwise BuildKit replays the output of the previous run instead of running the
  commands again. Don't use `--no-cache` for this: it empties the Conan cache.
- With `sharing=locked`, the build waits for any running package build of the year to finish.
- `--output type=cacheonly` doesn't create an image.
- If the last command fails, the build fails and prints its output a second time.
- The cache holds the packages of every release of the year (e.g. 2027.4 and 2027.5), including the packages of older
  builds, so pick the directories from the build log.

Be careful when trying to modify this cache directory directly, as it is managed by
Conan and tracked in a [SQLite](https://www.sqlite.org/) database.
The [`conan cache`](https://docs.conan.io/2/reference/commands/cache.html) command
should be used to explicitly manipulate the cache. `packages/common/Dockerfile` contains commented out examples of useful Conan commands you may
want to run against the Conan cache.

With the `overlay2` Docker storage driver (but not the `containerd` storage driver, the default for new installations
starting with Docker Engine 29.0, whose on disk layout is completely different), you can also read the cache mount
directly, as root. `docker buildx du` lists the cache mounts with a description ending in `with id "/<id>"`, which
tells the years' caches apart (the rest of the description is the command of the first build step that used the
mount, whichever it was). This lists the year and ID of each Conan cache:

```
$ docker buildx du --format=json --filter 'description~=aswf-conan-cache-' | \
    jq -r '[(.Description | capture("with id \"/aswf-conan-cache-(?<year>[0-9]+)\"").year), .ID, .LastUsedAt] | @tsv' | sort
2026	r2kd8mvw0ynq3fyl2jc6v1hxa	2 days ago
2027	1ltu9ddgwws6cblhemncn9uzaj	30 minutes ago
```

The `SIZE` reported by `docker buildx du` can be far from the real size of a cache mount. The cache is then accessible
at a path similar to
`/var/lib/docker/overlay2/ltu9ddgwws6cblhemncn9uzaj/diff`, holding the `b` directory described above.

To delete a year's Conan cache, for instance after its last release, use `docker buildx prune` (the `.$` matches the
closing quote of the id, a `/` or a space can't be used in a filter):

```
docker buildx prune --filter 'description~=aswf-conan-cache-2023.$'
```

### Debugging CMake in Conan issues

Most of the Conan packages use CMake to configure and build: debugging "CMake in Conan" can sometimes be tricky, one approach is to
look for the `build()` method in the package's `conanfile.py` which minimally looks like:

```
    def build(self):
        self._patch_sources()
        cmake = CMake(self)
        cmake.configure()
        cmake.build()
```

and enable tracing / verbose in the `configure()` and `build()` calls:

```
    def build(self):
        self._patch_sources()
        cmake = CMake(self)
        cmake.configure(cli_args=["--trace-expand"])
        cmake.build(cli_args=["--verbose"])
```

To specifically look at how `CMake` is trying to find a package, in the `generate()` method you can add:

```
    def generate(self):
        tc = CMakeToolchain(self)
        ...
        tc.cache_variables["CMAKE_FIND_DEBUG_MODE"] = "ON" # enable find debug
        tc.generate()
        cd = CMakeDeps(self)
        cd.generate()
```

## Releasing new Docker Images

The [CHANGELOG.md](CHANGELOG.md) file needs to be updated with the date of the change
and the list of new Docker image versions that will be built by the CI infrastructure.

Images are built and pushed to Docker Hub by GitHub Actions release workflows, which `aswfdocker release` starts through the GitHub API.
Each released image is recorded as a GitHub release with its SBOM attached, see [Releasing images](#releasing-images).

The Docker Hub access token is only available to GitHub Actions as a repository secret (and in future, images will
also be signed there), so images can only be pushed to Docker Hub by GitHub Actions builds:
`aswfdocker build -t IMAGE --push YES` (or `--push AUTO` resolving to a push) and `aswfdocker pushoverview` refuse to
run anywhere else. Local builds only ever load images into the local Docker image store.

### Build

`aswfdocker build` builds CI packages and CI images.
Example use: just build a single package for testing:

```bash
# Build the USD package (and anything it needs) in the local Conan cache
aswfdocker --verbose build -t PACKAGE --group vfx --version 2026 --target usd
# Build the ci-vfxall image in the local Docker image store
aswfdocker --verbose build -t IMAGE --group vfx --version 2026 --target vfxall
```

Images are only pushed to Docker Hub, and Conan packages only uploaded to Artifactory, by GitHub Actions builds, see
[Releasing new Docker Images](#releasing-new-docker-images) and [Releasing Conan packages](#releasing-conan-packages).

Conan packages are built one at a time: as of Conan 2.18, concurrent builds sharing a Conan cache can fail on its SQLite database lock. Large packages such as Qt or Clang/LLVM still use every core, as CMake runs parallel compiles. Future improvements will use separate Conan caches per VFX Platform year (since we never want to share builds between years), and will incorporate any future Conan improvements around build concurrency.

Lines `aswfdocker build` adds to a build log start with `>>>>`, so `grep '^>>>>'` (or
`grep '>>>>'` in a GitHub Actions log, whose lines start with a timestamp) gives an outline of the build:

```
>>>> Build started at 2026-12-13 16:02:09 UTC: packages vfx 2027
>>>> Runner: AMD EPYC 7763 64-Core Processor, 8 CPUs, 31.3 GiB memory, 180.2 GiB free disk
>>>> 2027 (vfx2027_5): 2 to build, 1 up to date, in 2 dependency levels
>>>> 2027 level 1/2: 1 to build: imath; 1 up to date: zlib
>>>> 2027 level 2/2: 1 to build: openexr
>>>> [1/2] 2027: building imath/3.2.3 (level 1/2) at 2026-12-13 16:02:11 UTC
>>>> [1/2] 2027: built imath/3.2.3 in 0:01:05
>>>> [2/2] 2027: building openexr/3.5.5 (level 2/2) at 2026-12-13 16:03:16 UTC
>>>> [2/2] 2027: built openexr/3.5.5 in 0:03:12
>>>> Build summary: 2 built, 0 failed, in 0:04:17
>>>>    0:01:05  built   2027 imath/3.2.3
>>>>    0:03:12  built   2027 openexr/3.5.5
>>>> Build finished at 2026-12-13 16:06:28 UTC: succeeded in 0:04:19
```

The last line is always `Build finished at ...`, followed by `succeeded in`, `FAILED after` or `INTERRUPTED after`
and the build's duration, so the tail of a log shows whether the build is over.

A dependency level only depends on earlier levels. On GitHub Actions each package build is folded into a
group titled by its start banner, and `--conan-verbosity` defaults to `notice` rather than Conan's default `status`:
the build log stays short enough for the live log view to follow it, Conan's profile is logged once per year
instead of by every package build, and compiler and build system output still shows. `--timings-file FILE`
also writes each package build's start and end times, duration and result, and the runner's hardware, to a JSON
file: hosted runners of the same size vary in CPU generation, so build times vary by some 30% between runs.

Image builds are outlined too. All the images of an `aswfdocker build --ci-image-type IMAGE` run are built in
parallel by a single `docker buildx bake` call, whose output interleaves them, so the outline lists the images
with their tags, then has one start and one end banner for the whole call (one GitHub Actions group):

```
>>>> Build started at 2026-12-15 16:59:51 UTC: images common 2027
>>>> Runner: AMD EPYC 7763 64-Core Processor, 8 CPUs, 31.3 GiB memory, 180.2 GiB free disk
>>>> common 2027: 2 images to build in parallel
>>>>   ci-common-2027-clang21: docker.io/aswftesting/ci-common:2027-clang21, docker.io/aswftesting/ci-common:2027-clang21.5, ...
>>>>   ci-common-2027-clang22: docker.io/aswftesting/ci-common:2027, docker.io/aswftesting/ci-common:2027-clang22, ...
>>>> common 2027: building 2 images at 2026-12-15 16:59:53 UTC
>>>> common 2027: built 2 images in 0:25:40
>>>> Build finished at 2026-12-15 17:25:33 UTC: succeeded in 0:25:42
```

### Updating versions

If a version number of a package or an image needs to be updated, the `versions.yaml` file is the source of truth.
In order to update the templated configuration files with updated version numbers, run `aswfdocker dockergen`.

`versions.yaml` has one section per VFX Platform year (e.g. `"2027"`) holding every version pin for that year, from the
toolchain (GCC, CUDA, CMake...) to the VFX packages. Each year:

* has a `minor_version`, its current release (e.g. `4` for the 2027.4 release);
* builds every image listed in `ci-images` (unless listed in its `exclude_versions`), tagged with the release version
  (e.g. `ci-base:2027.4`);
* builds a Conan package for every package it pins a version for, in the `vfx<year>_<minor>` Conan channel
  (e.g. `vfx2027_4`), with the `vfx<year>` Conan profile generated from its pins, in the
  `ci-baseos-gl-conan:<year>.<minor>` image;
* lists its clang versions in `clang_versions`. A `<year>-clang<major>` version (e.g. `2027-clang22`) is derived for
  each one, for the images marked `per_clang` in `ci-images` (`ci-common`, `ci-osl`, `ci-openvdb`, `ci-vfxall`,
  tagged e.g. `ci-osl:2027-clang22.4`) and for the Conan packages listed in `per_clang_packages` (`clang` itself).
  Everything else uses the year's `ASWF_CLANG_MAJOR_VERSION`, and only the newest clang version's images also get the
  bare year tag (e.g. `ci-common:2027`) and the year's extra `tags` (e.g. `latest`). A `draft` tag can be used to signal
  that a VFX Platform year is still work in progress, for instance if some of the packages called out by that year
  are not released yet and thus the images include an older version of the packages. `draft` has no functional meaning,
  it is purely an indication for end users. It is not related to the concept of GitHub draft releases.
  Tags are not checked for uniqueness, and should only be applied to a single year.

`--version 2027` selects all of 2027's clang versions as well, while `--version 2027-clang22` only selects that one.

When updating the version of a package which has a `scripts/vfx/build_xyz.sh` script (which builds it from source in
its `ci-xyz` image, outside of Conan), review that script too: it may need the same version-specific changes as the
package's Conan recipe, such as CMake options or inline (heredoc) patches, which have to be ported to the new version
just like the recipe's `patches/`. Run [test_vfx_build_scripts.sh](scripts/tests/test_vfx_build_scripts.sh) against
the updated images to check.

Until 2027, `ci-common` and `ci-baseos-gl-conan` were versioned separately from the VFX Platform year (`3` for 2023 up
to `7` for 2027). For existing users, their 2023 to 2027 images are still also tagged with those versions
(e.g. `ci-common:7-clang22` as well as `ci-common:2027-clang22`), as set by each year's `legacy_common_version`.

### Starting a new release

To start a new release of a VFX Platform year, increment its `minor_version` in `versions.yaml` and run
`aswfdocker dockergen`. Since the new release has its own Conan channel, none of the previous release's Conan packages
are reused: the whole release is rebuilt, in this order (see
[Example of a large re-release of all supported images](#example-of-a-large-re-release-of-all-supported-images)):

1. the `ci-baseos-gl-conan` image, which every Conan package of the release is built in;
2. the Conan packages, group by group (`common`, `base1`, `base2`, `base3`, `vfx`);
3. the other images, starting with `ci-common`.

`aswfdocker release --full-release` does all of this in one go, see [Full releases](#full-releases).

Similarly, whenever `ci-baseos-gl-conan` changes, every Conan package built in it should be rebuilt, since
it is impossible to determine how changes to the builder image may affect Conan package builds. This is
best done by starting a new release.

For local builds, build the release's `ci-baseos-gl-conan` image first:

```bash
aswfdocker build -t IMAGE -g baseos-gl-conan -v 2027
```

Then build all the Conan package groups (expect `common` to take a long time to build clang/llvm, and `base2` to build qt):

```bash
aswfdocker build -t PACKAGE -g common -v 2027
aswfdocker build -t PACKAGE -g base1 -v 2027
aswfdocker build -t PACKAGE -g base2 -v 2027
aswfdocker build -t PACKAGE -g base3 -v 2027
aswfdocker build -t PACKAGE -g vfx -v 2027
```

and finally build the images:

```bash
aswfdocker build -t IMAGE -g common -v 2027
aswfdocker build -t IMAGE -g base -v 2027
aswfdocker build -t IMAGE -g vfx -v 2027
```

### Releasing Conan packages

Conan packages are built and uploaded to Artifactory by the `Release Conan Packages` GitHub Actions workflow
([release-packages.yml](.github/workflows/release-packages.yml)), which `aswfdocker release -t PACKAGE` starts directly:
no GitHub release or tag is created. The packages are built from the given commit (`--sha`, by default the current commit
of `main`), which must be on a branch of the repository: `main`, or a release branch for a maintenance release. The
workflow refuses any other commit (such as one only pushed to a fork), so the Artifactory credentials are only ever accessed by
code pushed to the main repository. They are also only given to the `conan upload` step: Artifactory downloads need no credentials.

```bash
# A whole group, for every clang version of the year where relevant
aswfdocker release -t PACKAGE -g common -v 2027 --docker-org aswf
# Specific packages
aswfdocker release -t PACKAGE -g vfx -v 2027 --target openexr --target osl --docker-org aswf
```

As with local builds, packages for which Artifactory already has an up-to-date binary are skipped, so a release that failed
part way through can simply be started again. `--force-rebuild` rebuilds and uploads them regardless. Packages are built
in dependency order within their group, but a package release fails if one of the packages it needs from another group
hasn't been uploaded yet, so groups need releasing in order (`common`, `base1`, `base2`, `base3`, `vfx`), waiting for
each group's workflow run to finish, unless they're released by a [full release](#full-releases). Each version
(`-v`) is built by its own job, in parallel.

The workflow runs can be followed in the repository's GitHub Actions tab. The workflow definition is taken from the
repository's default branch, unless `--workflow-ref` names another branch (e.g. to test a change to the workflow on a
fork, together with `--github-org`).

### Releasing images

Images are built and pushed to Docker Hub by the `Release Images` GitHub Actions workflow
([release-images.yml](.github/workflows/release-images.yml)), which `aswfdocker release -t IMAGE` starts directly. As
for Conan packages, the images are built from the given commit (`--sha`, by default the current commit of `main`),
which must be on a branch of the repository, and each version (`-v`) is built by its own job.

Each image is recorded as a GitHub release on the commit, e.g. `aswf/ci-base:2027.4`, with the release message given
with `-m`. `aswfdocker release` first creates these releases as drafts, with your GitHub token, so they're attributed
to you. Drafts are only visible to the repository's maintainers, and have no tag yet. Once the images are pushed, the
workflow publishes the drafts, which creates their tags, replacing any earlier release (and tag) of the same images.
If a build fails, its images' drafts stay until the release is run again, and the earlier published releases are left
alone.

Each release has the image's SBOM attached, e.g. `ci-base-2027.4.cdx.json`: the [CycloneDX SBOM](https://cyclonedx.org/)
of the Conan packages
in the image (from every layer, e.g. those of `ci-common` too), which the image also holds as
`/usr/local/aswf/sbom.cdx.json`. Each package in it records the commit it was built from (`aswf:git_sha`), from the
package's Conan metadata. As `conan install` doesn't download package metadata, image builds using a Conan remote
download the packages with their metadata first (`conan aswf-download-metadata`, run by
[install_conan_packages.sh](scripts/common/install_conan_packages.sh)). The workflow exports the SBOMs from
the images it built (`aswfdocker exportsboms`), and attaches them to the drafts before publishing them, as releases
can't be changed once published when GitHub's immutable releases are enabled.

```bash
# A single image
aswfdocker release -n aswftesting/ci-base:2027
# A whole group of images
aswfdocker release -t IMAGE -g vfx -v 2027 --docker-org aswftesting -m "Testing release"
```

Images released to `aswftesting` are marked as pre-releases. Creating a GitHub release by hand doesn't build anything.
If the workflow is started without drafts (e.g. from the GitHub Actions tab), it creates the releases itself, attributed
to GitHub Actions.

### Full releases

`aswfdocker release --full-release` has the `Release All` GitHub Actions workflow
([release-all.yml](.github/workflows/release-all.yml)) release every Conan package and image of the given years, in
dependency order, without anyone waiting on each group. Like image releases, it first creates the draft releases of
every image it will release:

```bash
aswfdocker release --full-release -v 2026 -v 2027 --docker-org aswf -m "RELEASE_NOTES!"
```

It runs the package and image release workflows above, one stage per group, starting each stage once the stages it
needs are released for every year (see the table in `release-all.yml`). `--force-rebuild` rebuilds the Conan packages
even if Artifactory already has them. If a stage fails, "Re-run failed jobs" in the GitHub Actions tab resumes the
release: packages already uploaded are skipped.

### GitHub token for releases

`aswfdocker release` starts the release workflows through the GitHub API, which needs a GitHub token:

* Generate a [fine-grained GitHub token](https://github.com/settings/personal-access-tokens), with access to only the
  repository you release from, and these permissions:
  * **Actions: Read and write**: to start the release workflows, the only place allowed to upload Conan packages to
    Artifactory and push images to Docker Hub.
  * **Contents: Read and write**: to check that the commit to release exists, and to create the draft GitHub releases
    of images, which the release workflow publishes once the images are pushed.

  A fine-grained token only reaches the repositories of its **Resource owner**:
  * To release from `AcademySoftwareFoundation/aswf-docker`, the resource owner must be the `AcademySoftwareFoundation`
    organization, even if you are a maintainer of the repository. Generating the token then requests access to the
    organization, and the token can't start releases until an organization owner approves the request. The organization
    is administered by Linux Foundation support: you may want to open a ticket on the
    [Linux Foundation Project IT Service Support Portal](https://jira.linuxfoundation.org/plugins/servlet/desk/portal/2)
    to expedite the approval. Changing the token's permissions later requires a new approval.
  * To test releases on your fork, use a separate token, with your own account as the resource owner, which needs no
    approval.

  Give the token an expiration date: a shorter lifetime limits the damage if it leaks, but each new organization token
  needs approving again.

  A classic token with the **"repo"** scope also works, without organization approval, but it can access every
  repository you have access to, not just the one you release from.
* Configure the token in the `aswfdocker` settings by running:
  ```bash
  aswfdocker settings --github-access-token MYTOKEN
  ```
  This saves it in `~/.aswfdocker`, readable and writable only by you (mode `600`). `aswfdocker` refuses to use the
  file if its group or others have any access to it: run `chmod 600 ~/.aswfdocker`, or the command above again.

`aswfdocker conandiff` also uses this token, if one is configured: it only reads the public Conan Center Index
repository, but GitHub limits unauthenticated API requests to 60 per hour, which comparing more than a few recipes
exceeds, and authenticated ones to 5,000 per hour. Any token works for this, including an organization token still
awaiting approval, as fine-grained tokens can always read public repositories.

Publishing the draft releases (which creates their tags) is done by the release workflow itself, with the `GITHUB_TOKEN` GitHub Actions gives it, so your personal token is never passed to GitHub Actions.

### Adding a new `ci` image

Let's consider the addition of a new `ci-xyz` Docker image to help the maintainers of the `xyz` library. The `ci-xyz` Docker image
should include as many upstream dependencies of the `xyz` library as possible.

It is usually a good idea to also add this `xyz` package to the `vfxall` image so that it can be tested there.

* Add the `xyz` version pin to each year of `versions.yaml` it should be built for, and add `xyz` to its `ci-images` (and
  image `groups`).
* Create a new `ci-xyz/image.yaml` using an existing one as an example (e.g. `ci-oiio/image.yaml`).
  The image holds everything the `xyz` package requires, but not `xyz` itself. This includes the requirements
  its recipe declares with `visible=False` (e.g. `nanobind` for `openimageio`), which Conan doesn't pass on to
  consumers: [install_conan_packages.sh](scripts/common/install_conan_packages.sh) adds them to the image's
  `conanfile.txt` (`conan aswf-invisible-requires`), so they don't need to be listed in `image.yaml`.
  `image.yaml` can also list a dependency which only newer versions of `xyz` need, so that they can be built in the
  images of older VFX Platform years whose `xyz` package doesn't require it, e.g. `zstd`, `openjph` and `pybind11` in
  `ci-openexr/image.yaml`: comment which `xyz` versions need it and for which years. The dependency must have a version
  pinned in each of those years.
* Create a new `scripts/vfx/build_xyz.sh` file that builds and installs `xyz` from source to test builds outside Conan.
* Import and adapt an existing Conan recipe from [Conan Center Index](https://github.com/conan-io/conan-center-index)
  if one exists, or create one from scratch using existing recipes as examples.
* Add Conan package description in `packages/conan/recipes/conan-center-index-upstream.json` specifying the class
  of Conan package (`cci` if imported from Conan Center Index, `unique` if unique to this project).
* Add the new Conan package to the Conan environment template `python/aswfdocker/data/conan-profile-vfx.jinja2`
* Add the `xyz` package to the `ci-vfxall/image.yaml` image.
* Update the table of released `ci-` images in the top level `README.md`
* Test the scripts by running these commands in order and manually checking if everything works
  ```bash
  # Regenerate all templated files
  aswfdocker dockergen
  # If the recipe is vendored from CCI (imported from its current master), record the CCI commit in the master
  aswfdocker conandiff --group vfx --target xyz --update-manifest
  # Build the Conan package
  aswfdocker build --ci-image-type PACKAGE --group vfx --version 2027 --target xyz
  # Build the CI image
  aswfdocker build --ci-image-type IMAGE -n aswftesting/ci-xyz:2027
  # Build the `vfxall` image that should now contain the `xyz` package
  aswfdocker build --ci-image-type IMAGE -n aswftesting/ci-vfxall:2027
  # Now run the vfxall image locally to test if xyz is working properly
  docker run --gpus=all -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix:rw -v `pwd`:/project --rm -it aswftesting/ci-vfxall:2027 bash
  ```
* Create the Pull Request with these changes
* Once the PR is merged, a maintainer builds and uploads the new `xyz` Conan package, so it can be used by the GitHub Actions builds:
  ```bash
  aswfdocker release -t PACKAGE -g vfx --target xyz -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf
  ```

### Example of a large re-release of all supported images

A [full release](#full-releases) releases everything, in dependency order:

```bash
aswfdocker release --full-release -v all --docker-org aswf -m "RELEASE_NOTES!"
```

Doing the same group by group needs waiting for each group's GitHub Actions runs to finish before releasing the next
one. A bare year version also selects all of that year's clang versions, e.g. both `ci-common:2027-clang21` and
`ci-common:2027-clang22`.

```bash
# Image for building Conan packages
aswfdocker release -t IMAGE -g baseos-gl-conan -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf -m "RELEASE_NOTES!"

# Then the Conan packages, one group at a time
aswfdocker release -t PACKAGE -g common -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf
aswfdocker release -t PACKAGE -g base1 -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf
aswfdocker release -t PACKAGE -g base2 -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf
aswfdocker release -t PACKAGE -g base3 -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf
aswfdocker release -t PACKAGE -g vfx -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf

# ci-common needs the clang packages, and needs to be built before the base images
aswfdocker release -t IMAGE -g common -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf -m "RELEASE_NOTES!"

# Then the CI images
aswfdocker release -t IMAGE -g base -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf -m "RELEASE_NOTES!"
aswfdocker release -t IMAGE -g vfx -v 2023 -v 2024 -v 2025 -v 2026 -v 2027 --docker-org aswf -m "RELEASE_NOTES!"
```
