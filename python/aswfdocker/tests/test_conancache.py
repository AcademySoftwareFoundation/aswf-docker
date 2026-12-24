# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for the Conan cache state of image builds
"""

import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from aswfdocker import buildorder, conancache, index


def _listing(*packages):
    """A `conan list --format=json` listing of (ref, package revision) pairs."""
    cache = {}
    for ref, prev in packages:
        cache[ref] = {
            "revisions": {
                "rrev": {
                    "timestamp": 1.0,
                    "packages": {
                        "pkgid": {"revisions": {prev: {"timestamp": 2.0}}, "info": {}}
                    },
                }
            }
        }
    return {"Local Cache": cache}


class TestStateFromListing(unittest.TestCase):
    def _state(self, listing):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "list.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(listing, f)
            return conancache._state_from_listing(path)

    def test_same_packages_same_state_in_any_order(self):
        a = self._state(_listing(("a/1@o/c", "p1"), ("b/1@o/c", "p2")))
        b = self._state(_listing(("b/1@o/c", "p2"), ("a/1@o/c", "p1")))
        self.assertEqual(a, b)
        self.assertEqual(a[1], 2)

    def test_rebuilt_package_changes_state(self):
        before = self._state(_listing(("a/1@o/c", "p1")))
        after = self._state(_listing(("a/1@o/c", "p1-rebuilt")))
        self.assertNotEqual(before[0], after[0])

    def test_empty_cache(self):
        self.assertEqual(self._state({"Local Cache": {}})[1], 0)


class TestCacheStates(unittest.TestCase):
    def setUp(self):
        idx = index.Index()
        self.v2026 = idx.version_info("2026")
        self.v2027 = idx.version_info("2027")

    def _fake_docker(self, missing_images=(), bake_fails=False, listings=None):
        """A subprocess.run stand-in for `docker image inspect` and the bake
        call, which writes each target's listing where bake would."""
        calls = []

        def run(cmd, **_kwargs):
            calls.append(cmd)
            if cmd[:3] == ["docker", "image", "inspect"]:
                return subprocess.CompletedProcess(
                    cmd, 1 if cmd[3] in missing_images else 0, b"", b""
                )
            if bake_fails:
                return subprocess.CompletedProcess(cmd, 1, "", "boom")
            outputs = [
                arg.split("dest=", 1)[1] for arg in cmd if ".output=type=local" in arg
            ]
            for dest in outputs:
                release = os.path.basename(dest)
                # Created beforehand by cache_states().
                self.assertTrue(os.path.isdir(dest))
                with open(
                    os.path.join(dest, buildorder.BUILD_ORDER_FILENAME),
                    "w",
                    encoding="utf-8",
                ) as f:
                    json.dump((listings or {}).get(release, _listing()), f)
            return subprocess.CompletedProcess(cmd, 0, "", "")

        return run, calls

    def _states(self, run, version_infos):
        with patch.object(conancache.subprocess, "run", side_effect=run):
            return conancache.cache_states(
                "/repo", "aswftesting", "aswftesting", version_infos
            )

    def test_one_parallel_query_per_release(self):
        run, calls = self._fake_docker(
            listings={
                self.v2026.release: _listing(("a/1@o/c", "p1")),
                self.v2027.release: _listing(("a/1@o/c", "p2")),
            }
        )
        # 2027 twice, e.g. from two of its clang versions.
        states = self._states(run, [self.v2026, self.v2027, self.v2027])
        self.assertEqual(set(states), {self.v2026.release, self.v2027.release})
        self.assertNotEqual(states[self.v2026.release], states[self.v2027.release])
        bakes = [c for c in calls if c[:3] == ["docker", "buildx", "bake"]]
        self.assertEqual(len(bakes), 1)
        with patch.object(conancache.subprocess, "run", side_effect=run):
            again = conancache.cache_states(
                "/repo", "aswftesting", "aswftesting", [self.v2026, self.v2027]
            )
        self.assertEqual(states, again)

    def test_lists_only_the_release_channel(self):
        bake_dict = conancache._bake_dict("aswftesting", "aswftesting", [self.v2027])
        (target,) = bake_dict["target"].values()
        self.assertIn(
            f"*/*@aswftesting/{self.v2027.conan_channel}#*:*#*",
            target["args"]["ASWF_CONAN_GRAPH_SCRIPT"],
        )
        self.assertEqual(target["target"], "ci-conan-graph-output")
        self.assertTrue(target["args"]["ASWF_CONAN_NONCE"])

    def test_missing_builder_image_reinstalls_without_pulling(self):
        image = f"aswftesting/ci-baseos-gl-conan:{self.v2027.release}"
        run, calls = self._fake_docker(missing_images=(image,))
        states = self._states(run, [self.v2026, self.v2027])
        self.assertTrue(states[self.v2027.release])
        bakes = [c for c in calls if c[:3] == ["docker", "buildx", "bake"]]
        self.assertEqual(len(bakes), 1)
        self.assertNotIn(conancache._target_name(self.v2027.release), bakes[0])
        # Unknown states are new every time.
        self.assertNotEqual(
            states[self.v2027.release],
            self._states(run, [self.v2027])[self.v2027.release],
        )

    def test_failed_query_reinstalls(self):
        run, _ = self._fake_docker(bake_fails=True)
        with self.assertLogs(conancache.logger, "WARNING"):
            states = self._states(run, [self.v2026, self.v2027])
        self.assertEqual(len(set(states.values())), 2)
