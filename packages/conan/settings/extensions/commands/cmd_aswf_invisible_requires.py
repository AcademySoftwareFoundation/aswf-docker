# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""ASWF Conan custom command: `conan aswf-invisible-requires <graph.json>
--package <name>` prints the references of the package's direct
`visible=False` host requirements that the graph's consumer doesn't
already depend on, one per line.

An image for building a package (e.g. ci-oiio for openimageio) holds
everything the package requires, except the package itself: its
conanfile.txt requires the package, and the aswf_deploy deployer deploys
all its dependencies but the package. A requirement declared with
`visible=False` (e.g. openimageio's nanobind, needed only to build its
Python bindings) isn't propagated to the package's consumers, though: it
isn't among the consumer's dependencies, and as the package isn't built,
`conan install` skips its binary. Run between `conan graph info
--format=json` and `conan install`, this gives install_conan_packages.sh
the requirements to add to the image's conanfile.txt, so they're installed,
deployed and in the image's SBOM like any other dependency.

Only direct requirements matter: those of the package's dependencies are
needed to build them, not the package. The added requirements bring their
own dependencies with them.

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


def _name(ref: str) -> str:
    return RecipeReference.loads(ref).name


def invisible_requires(graph: dict, package: str) -> typing.List[str]:
    """The references (without revision, e.g. nanobind/3.1.0@aswf/vfx2027_5)
    of the direct, host, `visible=False` requirements of `package` in a
    `conan graph info --format=json` graph, leaving out those the graph's
    root (the consumer) already depends on."""
    nodes = graph["graph"]["nodes"]
    root_id = next(iter(graph["graph"]["root"]))
    in_root = {_name(dep["ref"]) for dep in nodes[root_id]["dependencies"].values()}
    result = []
    for node_id, node in nodes.items():
        if node_id == root_id or node.get("context") != _HOST_CONTEXT:
            continue
        if _name(node["ref"]) != package:
            continue
        for dep in node["dependencies"].values():
            if dep["visible"] or not dep["direct"] or dep["build"] or dep["test"]:
                continue
            name = _name(dep["ref"])
            if name in in_root or any(_name(r) == name for r in result):
                continue
            result.append(dep["ref"])
    return result


@conan_command(group="ASWF")
def aswf_invisible_requires(conan_api, parser, *args):  # noqa: ARG001 Conan's command signature
    """
    Print a package's direct visible=False requirements its consumer lacks.
    """
    parser.add_argument(
        "graph", help="Graph json file, from `conan graph info --format=json`"
    )
    parser.add_argument(
        "-p",
        "--package",
        required=True,
        help="Name of the package whose requirements to print",
    )
    args = parser.parse_args(*args)
    with open(args.graph, "r", encoding="utf-8") as f:
        graph = json.load(f)
    refs = invisible_requires(graph, args.package)
    for ref in refs:
        cli_out_write(ref)
    ConanOutput().info(
        f"{len(refs)} visible=False requirement(s) of {args.package} to add: "
        + (", ".join(refs) if refs else "none")
    )
