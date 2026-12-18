# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for the `conan aswf-invisible-requires` custom command
(packages/conan/settings/extensions/commands/cmd_aswf_invisible_requires.py).

Like the deployer, that module lives outside the aswfdocker package and is
loaded by Conan from $CONAN_HOME/extensions/commands, so it's loaded here
by file path.
"""

import importlib.util
import os
import unittest

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_MODULE_PATH = os.path.join(
    _REPO_ROOT,
    "packages",
    "conan",
    "settings",
    "extensions",
    "commands",
    "cmd_aswf_invisible_requires.py",
)


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "cmd_aswf_invisible_requires", _MODULE_PATH
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_CHANNEL = "@aswf/vfx2027_5"


def _edge(name, version, *, direct=True, visible=True, build=False, test=False):
    # A requirement as `conan graph info --format=json` serializes it: its
    # "ref" has no revision.
    return {
        "ref": f"{name}/{version}{_CHANNEL}",
        "direct": direct,
        "visible": visible,
        "build": build,
        "test": test,
    }


def _node(name, version, dependencies=None, context="host"):
    # A node's own "ref" has its revision.
    return {
        "ref": f"{name}/{version}{_CHANNEL}#rrev",
        "context": context,
        "dependencies": dependencies or {},
    }


def _graph(nodes):
    return {"graph": {"nodes": nodes, "root": {"0": "None"}}}


def _root(dependencies):
    return {"ref": "conanfile", "context": "host", "dependencies": dependencies}


class TestInvisibleRequires(unittest.TestCase):
    def setUp(self):
        self.module = _load_module()

    def test_adds_invisible_direct_host_requirement(self):
        # openimageio requires nanobind with visible=False: it's in the
        # graph, but not among the image's conanfile.txt dependencies.
        graph = _graph(
            {
                "0": _root(
                    {
                        "1": _edge("openimageio", "3.2.3.0"),
                        "3": _edge("fmt", "12.2.1", direct=False),
                    }
                ),
                "1": _node(
                    "openimageio",
                    "3.2.3.0",
                    {
                        "2": _edge("nanobind", "3.1.0", visible=False),
                        "3": _edge("fmt", "12.2.1"),
                    },
                ),
                "2": _node("nanobind", "3.1.0"),
                "3": _node("fmt", "12.2.1"),
            }
        )
        self.assertEqual(
            self.module.invisible_requires(graph, "openimageio"),
            [f"nanobind/3.1.0{_CHANNEL}"],
        )

    def test_skips_requirements_root_already_has(self):
        # ci-ocio lists glew in its conanfile.txt itself.
        graph = _graph(
            {
                "0": _root(
                    {"1": _edge("glew", "2.1.0"), "2": _edge("opencolorio", "2.6.0")}
                ),
                "1": _node("glew", "2.1.0"),
                "2": _node(
                    "opencolorio", "2.6.0", {"1": _edge("glew", "2.1.0", visible=False)}
                ),
            }
        )
        self.assertEqual(self.module.invisible_requires(graph, "opencolorio"), [])

    def test_skips_transitive_build_and_test_requirements(self):
        graph = _graph(
            {
                "0": _root({"1": _edge("openexr", "3.5.5")}),
                "1": _node(
                    "openexr",
                    "3.5.5",
                    {
                        # An invisible requirement of a dependency, needed
                        # to build that dependency, not openexr.
                        "2": _edge("glew", "2.1.0", direct=False, visible=False),
                        "3": _edge("cmake", "4.5.1", visible=False, build=True),
                        "4": _edge("gtest", "1.17.0", visible=False, test=True),
                        "5": _edge("pybind11", "3.1.0", visible=False),
                    },
                ),
            }
        )
        self.assertEqual(
            self.module.invisible_requires(graph, "openexr"),
            [f"pybind11/3.1.0{_CHANNEL}"],
        )

    def test_ignores_build_context_node_of_package(self):
        graph = _graph(
            {
                "0": _root({}),
                "1": _node(
                    "cpython",
                    "3.13.17",
                    {"2": _edge("expat", "2.7.3", visible=False)},
                    context="build",
                ),
            }
        )
        self.assertEqual(self.module.invisible_requires(graph, "cpython"), [])

    def test_package_not_in_graph(self):
        # Images that aren't for building a package (e.g. ci-vfxall).
        graph = _graph(
            {
                "0": _root({"1": _edge("osl", "1.16.2.0")}),
                "1": _node(
                    "osl", "1.16.2.0", {"2": _edge("nanobind", "3.1.0", visible=False)}
                ),
            }
        )
        self.assertEqual(self.module.invisible_requires(graph, "vfxall"), [])

    def test_lists_each_requirement_once(self):
        graph = _graph(
            {
                "0": _root({"1": _edge("osl", "1.16.2.0")}),
                "1": _node(
                    "osl",
                    "1.16.2.0",
                    {
                        "2": _edge("nanobind", "3.1.0", visible=False),
                        "3": _edge("clang", "22.1.8", visible=False),
                    },
                ),
                "4": _node(
                    "osl", "1.16.2.0", {"2": _edge("nanobind", "3.1.0", visible=False)}
                ),
            }
        )
        self.assertEqual(
            self.module.invisible_requires(graph, "osl"),
            [f"nanobind/3.1.0{_CHANNEL}", f"clang/22.1.8{_CHANNEL}"],
        )


if __name__ == "__main__":
    unittest.main()
