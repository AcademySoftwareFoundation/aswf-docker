# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for files shared between the Conan recipes
"""

import pathlib
import unittest

_RECIPES = (
    pathlib.Path(__file__).resolve().parents[3] / "packages" / "conan" / "recipes"
)


class TestSharedTestPackageFiles(unittest.TestCase):
    def test_python_test_copies_identical(self) -> None:
        """Every test_package/aswf_python_test.py is a copy of the same file"""
        copies = sorted(_RECIPES.glob("*/test_package/aswf_python_test.py"))
        self.assertGreater(len(copies), 1)
        reference = copies[0].read_bytes()
        different = [
            str(p.relative_to(_RECIPES)) for p in copies if p.read_bytes() != reference
        ]
        self.assertEqual(
            different, [], f"differ from {copies[0].relative_to(_RECIPES)}"
        )

    def test_python_test_imported(self) -> None:
        """A test_package with aswf_python_test.py uses it, and only those import it"""
        for conanfile in sorted(_RECIPES.glob("*/test_package/conanfile.py")):
            with self.subTest(recipe=conanfile.parent.parent.name):
                imports = "from aswf_python_test import" in conanfile.read_text()
                has_copy = (conanfile.parent / "aswf_python_test.py").exists()
                self.assertEqual(imports, has_copy)
