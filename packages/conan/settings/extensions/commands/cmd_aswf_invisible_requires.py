# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""ASWF Conan custom command: `conan aswf-invisible-requires <graph.json>
--package <name>` prints, one per line, the references of the `visible=False`
host requirements an image needs but that the graph's consumer (the image's
conanfile.txt) doesn't already depend on:

- every direct `visible=False` requirement of the package the image is for,
- the direct `visible=False` shared-library requirements of every package
  the image deploys.

A requirement declared with `visible=False` isn't propagated to the
package's consumers: it isn't among the consumer's dependencies, and if the
requiring package isn't built, `conan install` skips its binary. Run between
`conan graph info --format=json` and `conan install`, this gives
install_conan_packages.sh the requirements to add to the image's
conanfile.txt, so they're installed, deployed and in the image's SBOM like
any other dependency.

An image for building a package (e.g. ci-oiio for openimageio) holds
everything the package requires, except the package itself: its
conanfile.txt requires the package, and the aswf_deploy deployer deploys all
its dependencies but the package. So it needs all the package's invisible
requirements, e.g. openimageio's nanobind, needed only to build its Python
bindings.

The packages an image deploys need their invisible requirements that are
shared libraries at runtime, as their own libraries and executables link
them, e.g. opencolorio's glew, which ocioconvert and ociodisplay link but
which is kept invisible so that consumers of the OpenColorIO library don't
link OpenGL. Their other invisible requirements (header-only or static
libraries, tools) were only needed to build them.

Only direct requirements matter: the added requirements bring their own
dependencies with them.

Like aswf_deploy.py, this module must stay import-free of the `aswfdocker`
pip package: it runs inside the build container, where only Conan is
installed.

The references go to stdout, informational output to stderr (ConanOutput).
"""

import json
import typing

from conan.api.model import RecipeReference
from conan.api.output import ConanOutput, cli_out_write
from conan.cli.command import conan_command

_HOST_CONTEXT = "host"
_SHARED_LIBRARY = "shared-library"


def _name(ref: str) -> str:
    return RecipeReference.loads(ref).name


def invisible_requires(graph: dict, package: str) -> typing.List[str]:
    """The references (without revision, e.g. nanobind/3.1.0@aswf/vfx2027_5)
    of the direct, host, `visible=False` requirements in a `conan graph info
    --format=json` graph of `package` (all of them) and of the packages the
    graph's root (the consumer) depends on (shared libraries only), leaving
    out those the root already depends on."""
    nodes = graph["graph"]["nodes"]
    root_id = next(iter(graph["graph"]["root"]))
    root_deps = nodes[root_id]["dependencies"]
    in_root = {_name(dep["ref"]) for dep in root_deps.values()}
    deployed = {
        node_id
        for node_id, dep in root_deps.items()
        if not dep["build"] and not dep["test"]
    }
    result = []
    for node_id, node in nodes.items():
        if node_id == root_id or node.get("context") != _HOST_CONTEXT:
            continue
        is_package = _name(node["ref"]) == package
        if not is_package and node_id not in deployed:
            continue
        for dep_id, dep in node["dependencies"].items():
            if dep["visible"] or not dep["direct"] or dep["build"] or dep["test"]:
                continue
            if (
                not is_package
                and nodes.get(dep_id, {}).get("package_type") != _SHARED_LIBRARY
            ):
                continue
            name = _name(dep["ref"])
            if name in in_root or any(_name(r) == name for r in result):
                continue
            result.append(dep["ref"])
    return result


@conan_command(group="ASWF")
def aswf_invisible_requires(conan_api, parser, *args):  # noqa: ARG001 Conan's command signature
    """
    Print the visible=False requirements an image's conanfile.txt lacks.
    """
    parser.add_argument(
        "graph", help="Graph json file, from `conan graph info --format=json`"
    )
    parser.add_argument(
        "-p",
        "--package",
        required=True,
        help="Name of the package the image is for (all its visible=False requirements are printed)",
    )
    args = parser.parse_args(*args)
    with open(args.graph, "r", encoding="utf-8") as f:
        graph = json.load(f)
    refs = invisible_requires(graph, args.package)
    for ref in refs:
        cli_out_write(ref)
    ConanOutput().info(
        f"{len(refs)} visible=False requirement(s) to add for {args.package}: "
        + (", ".join(refs) if refs else "none")
    )
