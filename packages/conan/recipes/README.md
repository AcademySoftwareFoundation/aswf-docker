# Conan Package Recipes

The Conan recipes used to build the packages of every VFX Platform year. Each recipe is
classified in [`conan-center-index-upstream.json`](conan-center-index-upstream.json) as one of:

- `cci`: vendored from the [Conan Center Index](https://github.com/conan-io/conan-center-index/tree/master/recipes)
  (CCI), with as few local modifications as possible, each marked with an `# ASWF:` comment.
  The manifest records the upstream SHA each recipe was last merged from.
- `unique`: recipes of this project, with no upstream counterpart.
- `system`: thin wrappers around packages installed from the base image's OS distribution.

Packages are built in the `<org>/vfx<year>_<minor>` user and channel (e.g. `aswf/vfx2027_5`),
so they never pull pre-built Conan Center packages, which are typically built with a
different set of tools and dependencies than are specified by our configuration.

As the Conan Center Index is MIT licensed, this whole folder is also MIT licensed for
consistency (see [LICENSE](LICENSE)), recipes unique to this project included.

## Adding new Conan packages

Follow the instructions in [CONTRIBUTING](../../../CONTRIBUTING.md#building-conan-packages).

## Tracking upstream Conan Center Index state

[`conan-center-index-upstream.json`](conan-center-index-upstream.json) is the source of
truth for which upstream CCI SHA each `cci` recipe was last synced from: see
[CONTRIBUTING.md](../../../CONTRIBUTING.md#building-conan-packages) for the
`aswfdocker conandiff` workflow (checking, merging, and migrating). The `# From: ...`
header comments still present in some recipe files are legacy: no tooling reads them, and
they are removed whenever a recipe is modified.
