# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for the build log markers, runner info and build timings
"""

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from aswfdocker import buildlog


def _github_actions(on: bool):
    return patch.dict(os.environ, {"GITHUB_ACTIONS": "true" if on else "false"})


class TestConanVerbosity(unittest.TestCase):
    def test_auto_is_notice_on_github_actions(self):
        with _github_actions(True):
            self.assertEqual(buildlog.resolve_conan_verbosity("auto"), "notice")

    def test_auto_is_status_elsewhere(self):
        with _github_actions(False):
            self.assertEqual(buildlog.resolve_conan_verbosity("auto"), "status")

    def test_explicit_level_is_kept(self):
        with _github_actions(True):
            self.assertEqual(buildlog.resolve_conan_verbosity("verbose"), "verbose")

    def test_conan_prints_profile_from_status(self):
        self.assertFalse(buildlog.conan_prints_profile("notice"))
        self.assertTrue(buildlog.conan_prints_profile("status"))
        self.assertTrue(buildlog.conan_prints_profile("trace"))


class TestFormatting(unittest.TestCase):
    def test_format_duration(self):
        self.assertEqual(buildlog.format_duration(192.4), "0:03:12")
        self.assertEqual(buildlog.format_duration(3 * 3600 + 6 * 60), "3:06:00")

    def test_emit_marks_line(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            buildlog.emit("hello")
        self.assertEqual(out.getvalue(), ">>>> hello\n")

    def test_section_is_a_plain_line_locally(self):
        out = io.StringIO()
        with _github_actions(False), contextlib.redirect_stdout(out):
            with buildlog.section("title"):
                print("inside")
        self.assertEqual(out.getvalue(), ">>>> title\ninside\n")

    def test_section_is_a_group_on_github_actions(self):
        out = io.StringIO()
        with _github_actions(True), contextlib.redirect_stdout(out):
            with buildlog.section("title"):
                print("inside")
        self.assertEqual(out.getvalue(), "::group::>>>> title\ninside\n::endgroup::\n")

    def test_group_is_closed_on_error(self):
        out = io.StringIO()
        with _github_actions(True), contextlib.redirect_stdout(out):
            with self.assertRaises(RuntimeError):
                with buildlog.section("title"):
                    raise RuntimeError("boom")
        self.assertTrue(out.getvalue().endswith("::endgroup::\n"))


class TestRunnerInfo(unittest.TestCase):
    def test_runner_info_keys(self):
        info = buildlog.runner_info()
        self.assertEqual(
            set(info), {"cpu_model", "cpus", "memory_gib", "disk_free_gib"}
        )
        self.assertTrue(info["cpu_model"])

    def test_describe_runner(self):
        self.assertEqual(
            buildlog.describe_runner(
                {
                    "cpu_model": "AMD EPYC 7763 64-Core Processor",
                    "cpus": 8,
                    "memory_gib": 31.3,
                    "disk_free_gib": None,
                }
            ),
            "AMD EPYC 7763 64-Core Processor, 8 CPUs, 31.3 GiB memory",
        )


class TestBuildTimings(unittest.TestCase):
    def setUp(self):
        self.timings = buildlog.BuildTimings(runner={"cpu_model": "x", "cpus": 2})
        self.timings.builds = [
            buildlog.PackageBuild("2027", "zlib", "1.4", 1, "t0", "t1", 12.0, "built"),
            buildlog.PackageBuild(
                "2027", "openexr", "3.5.5", 2, "t1", "t2", 200.0, "failed"
            ),
        ]

    def test_summary_lines(self):
        self.assertEqual(
            self.timings.summary_lines(),
            [
                "Build summary: 1 built, 1 failed, in 0:03:32",
                "   0:00:12  built   2027 zlib/1.4",
                "   0:03:20  failed  2027 openexr/3.5.5",
            ],
        )

    def test_write_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "timings.json")
            self.timings.write_json(path)
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        self.assertEqual(data["runner"], {"cpu_model": "x", "cpus": 2})
        self.assertEqual(data["builds"][1]["package"], "openexr")
        self.assertEqual(data["builds"][1]["seconds"], 200.0)
        self.assertEqual(data["builds"][1]["result"], "failed")
