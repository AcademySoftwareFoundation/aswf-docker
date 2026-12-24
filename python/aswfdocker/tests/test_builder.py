# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for the build command
"""

import datetime
import json
import os
import unittest
import logging
import tempfile
from unittest.mock import patch

from click.testing import CliRunner

from aswfdocker import builder, buildorder, aswfinfo, index, constants, groupinfo
from aswfdocker.cli import aswfdocker


class TestBuilder(unittest.TestCase):
    def setUp(self):
        self.maxDiff = None
        self.build_info = aswfinfo.ASWFInfo(
            repo_uri="notauri", source_branch="testing", aswf_version="2024.123"
        )

    @patch.object(builder.sys, "platform", "darwin")
    def test_bake_dict_sets_linux_amd64_platform_on_macos(self):
        """Match CI arch on Docker Desktop (Apple Silicon defaults to linux/arm64)."""
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        baked = b.make_bake_dict(False)
        self.assertEqual(
            baked["target"]["ci-base-2027"]["platforms"],
            ["linux/amd64"],
        )

    def test_bake_dict_omits_platforms_when_not_darwin(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        for plat in ("linux", "win32"):
            with patch.object(builder.sys, "platform", plat):
                baked = b.make_bake_dict(False)
            self.assertNotIn(
                "platforms",
                baked["target"]["ci-base-2027"],
                msg=f"host sys.platform={plat!r}",
            )

    def test_package_opentimelineio_2027_dict(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["vfx"],
                versions=["2027"],
                type_=constants.ImageType.PACKAGE,
                targets=[],
            ),
        )
        opentimelineio_version = _version_for(
            constants.ImageType.PACKAGE, "opentimelineio", "2027"
        )
        baked = b.make_bake_dict(False)
        target = baked["target"]["ci-package-opentimelineio-2027"]
        self.assertIn("ASWF_OPENTIMELINEIO_VERSION", target["args"])
        # tags may not make much sense for Conan packages
        self.assertEqual(
            target["tags"],
            [
                f"{constants.DOCKER_REGISTRY}/aswflocaltesting/ci-baseos-gl-conan:"
                + index.Index().version_info("2027").release
            ],
        )
        self.assertEqual(opentimelineio_version, "2027")
        self.assertEqual(target["args"]["ASWF_VERSION"], "2027")
        self.assertEqual(target["args"]["ASWF_VFXPLATFORM_VERSION"], "2027")
        self.assertEqual(
            target["args"]["ASWF_CONAN_CHANNEL"],
            index.Index().version_info("2027").conan_channel,
        )
        self.assertEqual(target["dockerfile"], "packages/common/Dockerfile")

    def test_package_remote_args_follow_environment(self):
        group_info = groupinfo.GroupInfo(
            names=["vfx"],
            versions=["2027"],
            type_=constants.ImageType.PACKAGE,
            targets=["opentimelineio"],
        )
        for env, expected in (
            ({}, "--no-remote"),
            # package_org for this test's build_info is aswftesting
            ({"GITHUB_ACTIONS": "true"}, "--remote aswftesting"),
        ):
            with patch.dict(os.environ, env):
                if not env:
                    os.environ.pop("GITHUB_ACTIONS", None)
                baked = builder.Builder(self.build_info, group_info).make_bake_dict(
                    False
                )
            args = baked["target"]["ci-package-opentimelineio-2027"]["args"]
            self.assertEqual(args["ASWF_CONAN_REMOTE_ARGS"], expected)
            self.assertNotIn("ASWF_CONAN_NO_REMOTE", args)

    def test_package_conan_verbosity_follows_environment(self):
        group_info = groupinfo.GroupInfo(
            names=["vfx"],
            versions=["2027"],
            type_=constants.ImageType.PACKAGE,
            targets=["opentimelineio"],
        )
        for github_actions, verbosity, expected in (
            ("false", "auto", "status"),
            ("true", "auto", "notice"),
            ("true", "verbose", "verbose"),
        ):
            with patch.dict(os.environ, {"GITHUB_ACTIONS": github_actions}):
                baked = builder.Builder(
                    self.build_info, group_info, conan_verbosity=verbosity
                ).make_bake_dict(False)
            args = baked["target"]["ci-package-opentimelineio-2027"]["args"]
            self.assertEqual(args["ASWF_CONAN_VERBOSITY"], expected)

    def test_package_builds_get_a_fresh_nonce_per_run(self):
        # Without it BuildKit replays a `conan create` the plan decided must
        # run (e.g. --force-rebuild with unchanged recipes/settings).
        group_info = groupinfo.GroupInfo(
            names=["vfx"],
            versions=["2027"],
            type_=constants.ImageType.PACKAGE,
            targets=["opentimelineio"],
        )
        nonces = [
            builder.Builder(self.build_info, group_info).make_bake_dict(False)[
                "target"
            ]["ci-package-opentimelineio-2027"]["args"]["ASWF_CONAN_NONCE"]
            for _ in range(2)
        ]
        self.assertTrue(all(nonces))
        self.assertNotEqual(nonces[0], nonces[1])

    def test_only_package_uploads_get_artifactory_credentials(self):
        # Downloads are anonymous, so nothing else needs the secrets.
        for type_, names, image, push, expected in (
            (
                constants.ImageType.PACKAGE,
                ["vfx"],
                "ci-package-opentimelineio",
                True,
                True,
            ),
            (
                constants.ImageType.PACKAGE,
                ["vfx"],
                "ci-package-opentimelineio",
                False,
                False,
            ),
            (constants.ImageType.IMAGE, ["base"], "ci-base", True, False),
        ):
            group_info = groupinfo.GroupInfo(
                names=names,
                versions=["2027"],
                type_=type_,
                targets=(
                    ["opentimelineio"] if type_ == constants.ImageType.PACKAGE else []
                ),
            )
            target = builder.Builder(
                self.build_info, group_info, push=push
            ).make_bake_dict(False)["target"][f"{image}-2027"]
            self.assertEqual("secret" in target, expected, (type_, push))

    def test_image_builds_get_no_nonce(self):
        # Replaying cached image layers is fine, and keeps image builds fast.
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        self.assertNotIn(
            "ASWF_CONAN_NONCE",
            b.make_bake_dict(False)["target"]["ci-base-2027"]["args"],
        )

    @patch.object(builder.utils, "git_provenance")
    def test_package_builds_get_git_provenance(self, mock_provenance):
        provenance = {
            "ASWF_GIT_SHA": "abc123",
            "ASWF_GIT_DIRTY": "true",
            "ASWF_GIT_DIFF_HASH": "f00d",
        }
        mock_provenance.return_value = provenance
        group_info = groupinfo.GroupInfo(
            names=["vfx"],
            versions=["2027"],
            type_=constants.ImageType.PACKAGE,
            targets=["opentimelineio", "openexr"],
        )
        targets = builder.Builder(self.build_info, group_info).make_bake_dict(False)[
            "target"
        ]
        for target in ("ci-package-opentimelineio-2027", "ci-package-openexr-2027"):
            self.assertLessEqual(provenance.items(), targets[target]["args"].items())
        # Computed once per run, not per target.
        mock_provenance.assert_called_once()

    @patch.object(builder.utils, "git_provenance")
    def test_image_builds_get_no_git_provenance(self, mock_provenance):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        args = b.make_bake_dict(False)["target"]["ci-base-2027"]["args"]
        self.assertNotIn("ASWF_GIT_SHA", args)
        mock_provenance.assert_not_called()

    def test_image_base_2027_dict(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        base_version = _version_for(constants.ImageType.IMAGE, "base", "2027")
        baked = b.make_bake_dict(False)
        self.assertEqual(
            baked["target"]["ci-base-2027"]["tags"],
            _tags("ci-base", ["2027", base_version], "2027"),
        )
        self.assertEqual(
            baked["target"]["ci-base-2027"]["args"]["ASWF_VERSION"], base_version
        )

    @patch.object(builder.sys, "platform", "linux")
    def test_image_openvdb_clang_dict(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=[
                    index.Index().get_group_from_image(
                        constants.ImageType.IMAGE, "openvdb"
                    )
                ],
                versions=["2027-clang22"],
                type_=constants.ImageType.IMAGE,
                targets=["openvdb"],
            ),
            # Explicit, so the expected args don't depend on GITHUB_ACTIONS.
            conan_remote=constants.CONAN_REMOTE_LOCAL,
        )
        openvdb_version = _version_for(
            constants.ImageType.IMAGE, "openvdb", "2027-clang22"
        )
        self.assertEqual(
            b.make_bake_dict(False),
            {
                "group": {"default": {"targets": ["ci-openvdb-2027-clang22"]}},
                "target": {
                    "ci-openvdb-2027-clang22": _expected_image_target(
                        "openvdb",
                        "2027-clang22",
                        openvdb_version,
                        # a clang variant is also tagged with its VFX year
                        _tags(
                            "ci-openvdb",
                            ["2027", "2027-clang22", openvdb_version],
                            "2027-clang22",
                        ),
                    ),
                },
            },
        )

    @patch.object(builder.sys, "platform", "linux")
    def test_image_base_2026_2027_dict(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2026", "2027"],
                type_=constants.ImageType.IMAGE,
                targets=["base"],
            ),
            # Explicit, so the expected args don't depend on GITHUB_ACTIONS.
            conan_remote=constants.CONAN_REMOTE_LOCAL,
        )
        expected_targets = {}
        for year in ("2026", "2027"):
            base_version = _version_for(constants.ImageType.IMAGE, "base", year)
            expected_targets[f"ci-base-{year}"] = _expected_image_target(
                "base", year, base_version, _tags("ci-base", [year, base_version], year)
            )
        self.assertEqual(
            b.make_bake_dict(False),
            {
                "group": {"default": {"targets": ["ci-base-2026", "ci-base-2027"]}},
                "target": expected_targets,
            },
        )

    def test_image_common_year_selects_every_clang_version(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["common"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        targets = b.make_bake_dict(False)["target"]
        year = index.Index().version_info("2027")
        majors = list(year.clang_versions)
        self.assertEqual(
            sorted(targets), sorted(f"ci-common-2027-clang{m}" for m in majors)
        )
        for major in majors:
            args = targets[f"ci-common-2027-clang{major}"]["args"]
            self.assertEqual(args["ASWF_CLANG_MAJOR_VERSION"], major)
            self.assertEqual(args["ASWF_VFXPLATFORM_VERSION"], "2027")
            self.assertEqual(args["ASWF_CONAN_CHANNEL"], year.conan_channel)

    def test_image_common_legacy_tags(self):
        # ci-common keeps its pre-2028 ci_common version tags alongside the
        # VFX Platform year ones, only the newest clang getting the bare one.
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["common"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
        )
        targets = b.make_bake_dict(False)["target"]
        majors = list(index.Index().version_info("2027").clang_versions)
        oldest, newest = majors[0], majors[-1]
        for major, tags in (
            (oldest, [f"2027-clang{oldest}"]),
            (newest, ["2027", f"2027-clang{newest}"]),
        ):
            version = _version_for(
                constants.ImageType.IMAGE, "common", f"2027-clang{major}"
            )
            legacy = [f"7{tag[4:]}" for tag in [*tags, version]]
            self.assertEqual(
                targets[f"ci-common-2027-clang{major}"]["tags"],
                _tags("ci-common", [*tags, version, *legacy], f"2027-clang{major}"),
            )

    def test_image_base_has_no_legacy_tags(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["base"],
                versions=["2027"],
                type_=constants.ImageType.IMAGE,
                targets=["base"],
            ),
        )
        for tag in b.make_bake_dict(False)["target"]["ci-base-2027"]["tags"]:
            self.assertNotIn(":7", tag)

    def test_package_clang_built_per_clang_version(self):
        b = builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=["common"],
                versions=["2027"],
                type_=constants.ImageType.PACKAGE,
                targets=[],
            ),
        )
        targets = b.make_bake_dict(False)["target"]
        year = index.Index().version_info("2027")
        self.assertEqual(
            sorted(t for t in targets if t.startswith("ci-package-clang-")),
            sorted(f"ci-package-clang-2027-clang{m}" for m in year.clang_versions),
        )
        # The rest of the group is built once for the year
        self.assertIn("ci-package-cmake-2027", targets)
        for major, full in year.clang_versions.items():
            args = targets[f"ci-package-clang-2027-clang{major}"]["args"]
            self.assertEqual(args["ASWF_PKG_VERSION"], full)
            self.assertEqual(args["ASWF_CONAN_CHANNEL"], year.conan_channel)


def _version_for(image_type, name, major_version):
    """The full version of `name` built for `major_version`, from versions.yaml."""
    return next(
        v
        for v in index.Index().iter_versions(image_type, name)
        if v.split(".")[0] == major_version
    )


def _tags(image, tags, major_version):
    """Expected image tags: `tags` plus the version's own extra tags (e.g.
    "latest"/"draft"), which change from year to year in versions.yaml."""
    extra = index.Index().version_info(major_version).tags
    return [
        f"{constants.DOCKER_REGISTRY}/aswflocaltesting/{image}:{tag}"
        for tag in [*tags, *extra]
    ]


def _expected_image_target(image, major_version, image_version, tags):
    """The bake target make_bake_dict() should produce for an IMAGE build:
    its fixed args, overlaid by every package version the version pins
    (versions.yaml's all_package_versions)."""
    version_info = index.Index().version_info(major_version)
    args = {
        "ASWF_ORG": "aswflocaltesting",
        "ASWF_PKG_ORG": "aswftesting",
        "ASWF_VFXPLATFORM_VERSION": version_info.major_version,
        "ASWF_VFXPLATFORM_MINOR_VERSION": version_info.minor_version,
        "ASWF_CONAN_PROFILE": version_info.conan_profile,
        "ASWF_CONAN_CHANNEL": version_info.conan_channel,
        "ASWF_CONAN_HOME": constants.ASWF_CONAN_HOME,
        "ASWF_VERSION": image_version,
        "ASWF_CONAN_REMOTE_ARGS": "--no-remote",
        "ASWF_IMAGE_REBUILD_GENERATION": "",
        "ASWF_CONAN_CACHE_STATE": "",
        **version_info.all_package_versions,
    }
    return {
        "context": ".",
        "dockerfile": f"ci-{image}/Dockerfile",
        "args": args,
        "labels": {
            "org.opencontainers.image.created": constants.DEV_BUILD_DATE,
            "org.opencontainers.image.revision": constants.DEV_BUILD_DATE,
        },
        "tags": tags,
        "output": ["type=docker"],
    }


def _all_members_need_build(*args, **_kwargs):
    """Stands in for buildorder.compute_build_order() (which runs Docker):
    a flat graph in which every member needs building."""
    members = args[4]
    order = buildorder.BuildOrder([[name for name, _ in members]])
    order.need_build = {name for name, _ in members}
    return order


class TestImageRebuild(unittest.TestCase):
    """--force-rebuild, --force-reinstall-packages and the Conan cache state
    of image builds."""

    def setUp(self):
        self.build_info = aswfinfo.ASWFInfo(
            repo_uri="notauri", source_branch="testing", aswf_version="2024.123"
        )

    def _image_builder(self, names, versions, **kwargs):
        return builder.Builder(
            self.build_info,
            groupinfo.GroupInfo(
                names=names,
                versions=versions,
                type_=constants.ImageType.IMAGE,
                targets=[],
            ),
            **kwargs,
        )

    def test_image_builds_reuse_cached_layers_by_default(self):
        target = self._image_builder(["common"], ["2027"]).make_bake_dict(False)[
            "target"
        ]
        for name, t in target.items():
            self.assertEqual(t["args"]["ASWF_IMAGE_REBUILD_GENERATION"], "", name)
            self.assertEqual(t["args"]["ASWF_CONAN_CACHE_STATE"], "", name)
            self.assertNotIn(builder.REBUILD_GENERATION_LABEL, t["labels"], name)
            self.assertNotIn("pull", t, name)

    @patch.object(
        builder.buildlog,
        "utc_now",
        return_value=datetime.datetime(
            2026, 12, 23, 3, 40, 28, tzinfo=datetime.timezone.utc
        ),
    )
    def test_force_rebuild_rebuilds_images_and_pulls_external_bases(self, _now):
        b = self._image_builder(["common", "base"], ["2027"], rebuild_images=True)
        b.read_rebuild_generations = True
        with patch.object(builder, "_local_image_label") as mock_label:
            targets = b.make_bake_dict(False)["target"]
        # A forced rebuild never reuses the local image's generation.
        mock_label.assert_not_called()
        for name, t in targets.items():
            self.assertEqual(
                t["args"]["ASWF_IMAGE_REBUILD_GENERATION"], "20261223T034028Z", name
            )
            self.assertEqual(
                t["labels"][builder.REBUILD_GENERATION_LABEL], "20261223T034028Z", name
            )
            # Base images are pulled into the local image store beforehand,
            # never by bake (see builder.py).
            self.assertNotIn("pull", t, name)
        # ci-common is FROM nvidia/cuda, ci-base FROM our own ci-common, which
        # may only exist locally.
        args = targets[f"ci-common-2027-clang{_clangs('2027')[0]}"]["args"]
        self.assertEqual(
            b.base_images_to_pull,
            {
                f"{args['ASWF_BASEOS_IMAGE']}:{args['ASWF_CUDA_VERSION']}"
                f"-runtime-{args['ASWF_BASEOS_DISTRO']}"
            },
        )
        self.assertTrue(
            all(i.startswith("nvidia/cuda:") for i in b.base_images_to_pull)
        )

    def test_image_builds_reuse_their_local_image_rebuild_generation(self):
        b = self._image_builder(["common"], ["2027"])
        b.read_rebuild_generations = True
        clangs = list(index.Index().version_info("2027").clang_versions)
        minor = index.Index().version_info("2027").minor_version
        local = {
            # Only one of the year's images was --force-rebuild.
            f"ci-common:2027-clang{clangs[0]}.{minor}": "20261223T034028Z",
        }

        def label(image, name):
            self.assertEqual(name, builder.REBUILD_GENERATION_LABEL)
            return next((v for k, v in local.items() if image.endswith(k)), "")

        with patch.object(
            builder, "_local_image_label", side_effect=label
        ) as mock_label:
            targets = b.make_bake_dict(False)["target"]
        # Each image's precise tag, with the release's minor version.
        self.assertEqual(
            sorted(c.args[0].rsplit(":", 1)[1] for c in mock_label.call_args_list),
            sorted(f"2027-clang{c}.{minor}" for c in clangs),
        )
        forced = targets[f"ci-common-2027-clang{clangs[0]}"]
        self.assertEqual(
            forced["args"]["ASWF_IMAGE_REBUILD_GENERATION"], "20261223T034028Z"
        )
        # Carried forward, so the next build finds it again.
        self.assertEqual(
            forced["labels"][builder.REBUILD_GENERATION_LABEL], "20261223T034028Z"
        )
        self.assertNotIn("pull", forced)
        for clang in clangs[1:]:
            other = targets[f"ci-common-2027-clang{clang}"]
            self.assertEqual(other["args"]["ASWF_IMAGE_REBUILD_GENERATION"], "")
            self.assertNotIn(builder.REBUILD_GENERATION_LABEL, other["labels"])

    @patch.object(builder, "_local_image_label", return_value="")
    @patch.object(builder.conancache, "cache_states", return_value={})
    def test_rebuild_generation_read_only_for_real_local_builds(
        self, _mock_states, mock_label
    ):
        for github_actions, dry_run, expected in (
            ("false", False, True),
            ("true", False, False),
            ("false", True, False),
        ):
            b = self._image_builder(["common"], ["2027"])
            with (
                patch.dict(os.environ, {"GITHUB_ACTIONS": github_actions}),
                patch.object(builder.Builder, "_build_group"),
            ):
                b.build(dry_run=dry_run, progress="plain")
            self.assertEqual(b.read_rebuild_generations, expected)
            self.assertEqual(mock_label.called, expected)
            mock_label.reset_mock()

    @patch.object(builder.conancache, "cache_states")
    def test_image_builds_get_each_release_conan_cache_state(self, mock_states):
        mock_states.return_value = {
            index.Index().version_info("2026").release: "state2026",
            index.Index().version_info("2027").release: "state2027",
        }
        b = self._image_builder(["base"], ["2026", "2027"])
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "false"}):
            b._set_conan_cache_states(dry_run=False, progress="plain")
        mock_states.assert_called_once()
        targets = b.make_bake_dict(False)["target"]
        self.assertEqual(
            targets["ci-base-2026"]["args"]["ASWF_CONAN_CACHE_STATE"], "state2026"
        )
        self.assertEqual(
            targets["ci-base-2027"]["args"]["ASWF_CONAN_CACHE_STATE"], "state2027"
        )

    @patch.object(builder.conancache, "cache_states")
    def test_conan_cache_state_not_queried(self, mock_states):
        cases = (
            # Reinstalls whatever the cache holds.
            ({"reinstall_packages": True}, "false", False),
            # No layer cache to go stale on GitHub Actions runners.
            ({}, "true", False),
            ({}, "false", True),
        )
        for kwargs, github_actions, dry_run in cases:
            b = self._image_builder(["base"], ["2026", "2027"], **kwargs)
            with patch.dict(os.environ, {"GITHUB_ACTIONS": github_actions}):
                b._set_conan_cache_states(dry_run=dry_run, progress="plain")
            states = {
                t["args"]["ASWF_CONAN_CACHE_STATE"]
                for t in b.make_bake_dict(False)["target"].values()
            }
            if kwargs:
                # One new value per run, the same for every release.
                self.assertEqual(len(states), 1)
                self.assertNotIn("", states)
            else:
                self.assertEqual(states, {""})
        mock_states.assert_not_called()


@patch.object(
    builder.buildorder, "compute_build_order", side_effect=_all_members_need_build
)
class TestBuilderCli(unittest.TestCase):
    def setUp(self):
        self.maxDiff = None
        self._log_handlers = logging.getLogger("").handlers
        logging.getLogger("").handlers = []
        self._i = 0

    def tearDown(self):
        logging.getLogger("").handlers = self._log_handlers

    @staticmethod
    def _would_run(output):
        return [line for line in output.strip().splitlines() if "Would run:" in line]

    def test_builder_cli(self, mock_compute):
        runner = CliRunner()
        result = runner.invoke(
            aswfdocker.cli,
            [
                "build",
                "--ci-image-type",
                "PACKAGE",
                "--version",
                "2027",
                "--target",
                "openexr",
                "--dry-run",
            ],
        )
        self.assertFalse(result.exception, msg=result.output)
        bake_path = os.path.join(
            tempfile.gettempdir(), "docker-bake-PACKAGE-vfx-2027.json"
        )
        # The build order is computed over the whole group, not just the target
        mock_compute.assert_called_once()
        self.assertIn("openexr", [name for name, _ in mock_compute.call_args.args[4]])
        self.assertGreater(len(mock_compute.call_args.args[4]), 1)
        self.assertIn(
            f">>>> 2027 ({index.Index().version_info('2027').conan_channel}): "
            "1 to build, 0 up to date, in 1 dependency level\n"
            ">>>> 2027 level 1/1: 1 to build: openexr\n",
            result.output,
        )
        # 1 - docker buildx bake for the conan packages (no login or upload)
        self.assertEqual(
            self._would_run(result.output),
            [
                f"INFO:aswfdocker.builder:Would run: 'docker buildx bake -f {bake_path} "
                + "--set=*.output=type=cacheonly --set=*.target=ci-conan-package-builder "
                + "--progress auto ci-package-openexr-2027'"
            ],
        )
        self.assertEqual(result.exit_code, 0)

    def test_builder_cli_fromtag(self, _mock_compute):
        runner = CliRunner()
        result = runner.invoke(
            aswfdocker.cli,
            ["build", "--full-name", "aswftesting/ci-common:2027-clang22", "--dry-run"],
        )
        self.assertFalse(result.exception)
        bake_path = os.path.join(
            tempfile.gettempdir(), "docker-bake-IMAGE-common-2027-clang22.json"
        )
        cmd = f"docker buildx bake -f {bake_path} --progress auto"
        self.assertEqual(
            result.output,
            f"INFO:aswfdocker.builder:Would run: '{cmd}'\n",
        )
        self.assertEqual(result.exit_code, 0)

    # Uploading packages is only allowed on GitHub Actions.
    @patch.dict(os.environ, {"GITHUB_ACTIONS": "true"})
    def test_builderlist_cli(self, mock_compute):
        runner = CliRunner()
        result = runner.invoke(
            aswfdocker.cli,
            [
                "build",
                "--ci-image-type",
                "PACKAGE",
                "--version",
                "2025",
                "--version",
                "2026",
                "--target",
                "openexr",
                "--dry-run",
                "--build-missing",
                "--push",
                "YES",
            ],
        )
        self.assertFalse(result.exception, msg=result.output)
        bake_path = os.path.join(
            tempfile.gettempdir(), "docker-bake-PACKAGE-vfx-2025-2026.json"
        )
        # One build order per version
        self.assertEqual(mock_compute.call_count, 2)
        cmds = self._would_run(result.output)
        # We expect 2 steps:
        #   docker buildx to build and upload (2x for each openexr package)
        self.assertEqual(len(cmds), 2)
        self.assertEqual(
            cmds[self._i],
            f"INFO:aswfdocker.builder:Would run: 'docker buildx bake -f {bake_path} "
            + "--set=*.output=type=cacheonly --set=*.target=ci-conan-package-builder "
            + "--progress auto ci-package-openexr-2025'",
        )
        self._i += 1
        self.assertEqual(
            cmds[self._i],
            f"INFO:aswfdocker.builder:Would run: 'docker buildx bake -f {bake_path} "
            + "--set=*.output=type=cacheonly --set=*.target=ci-conan-package-builder "
            + "--progress auto ci-package-openexr-2026'",
        )
        self._i += 1
        self.assertEqual(result.exit_code, 0)

    def test_builder_cli_allversions(self, _mock_compute):
        runner = CliRunner()
        result = runner.invoke(
            aswfdocker.cli,
            ["build", "--group", "common", "--version", "all", "--dry-run"],
        )
        self.assertFalse(result.exception)
        bake_path = os.path.join(
            tempfile.gettempdir(),
            "docker-bake-IMAGE-common-2023-clang14-2023-clang15-2024-clang16"
            "-2024-clang17-2025-clang18-2025-clang19-2026-clang19-2026-clang20"
            "-2027-clang21-2027-clang22.json",
        )
        cmd = f"docker buildx bake -f {bake_path} --progress auto"
        self.assertEqual(
            result.output,
            f"INFO:aswfdocker.builder:Would run: '{cmd}'\n",
        )
        self.assertEqual(result.exit_code, 0)

    @staticmethod
    def _package_build(*args):
        return CliRunner().invoke(
            aswfdocker.cli,
            [
                "build",
                "--ci-image-type",
                "PACKAGE",
                "--version",
                "2027",
                "--dry-run",
                *args,
            ],
        )

    def test_target_to_infers_group(self, mock_compute):
        result = self._package_build("--target-to", "openexr")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        bake_path = os.path.join(
            tempfile.gettempdir(), "docker-bake-PACKAGE-vfx-2027.json"
        )
        mock_compute.assert_called_once()
        self.assertEqual(
            self._would_run(result.output),
            [
                f"INFO:aswfdocker.builder:Would run: 'docker buildx bake -f {bake_path} "
                + "--set=*.output=type=cacheonly --set=*.target=ci-conan-package-builder "
                + "--progress auto ci-package-openexr-2027'"
            ],
        )

    def test_docker_org_overrides_repo_derived_org(self, mock_compute):
        result = self._package_build("--target", "openexr", "--docker-org", "aswf")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        # package_org (the Conan user and remote) follows the Docker org
        self.assertEqual(mock_compute.call_args.args[1:3], ("aswf", "aswf"))

    def test_package_push_refused_outside_github_actions(self, mock_compute):
        with patch.dict(os.environ):
            os.environ.pop("GITHUB_ACTIONS", None)
            result = self._package_build("--target", "openexr", "--push", "YES")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("can only be uploaded", result.output)
        mock_compute.assert_not_called()

    def test_image_push_refused_outside_github_actions(self, _mock_compute):
        with patch.dict(os.environ):
            os.environ.pop("GITHUB_ACTIONS", None)
            result = CliRunner().invoke(
                aswfdocker.cli,
                ["build", "-g", "base", "-v", "2027", "--push", "YES", "--dry-run"],
            )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("can only be uploaded", result.output)

    def test_image_auto_push_refused_outside_github_actions(self, _mock_compute):
        with patch.dict(os.environ):
            os.environ.pop("GITHUB_ACTIONS", None)
            result = CliRunner().invoke(
                aswfdocker.cli,
                [
                    "--repo-uri",
                    constants.MAIN_GITHUB_ASWF_DOCKER_URL,
                    "--source-branch",
                    "refs/heads/main",
                    "build",
                    "-g",
                    "base",
                    "-v",
                    "2027",
                    "--push",
                    "AUTO",
                    "--dry-run",
                ],
            )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("can only be uploaded", result.output)

    @patch.dict(os.environ, {"GITHUB_ACTIONS": "true"})
    def test_image_push_allowed_on_github_actions(self, _mock_compute):
        result = CliRunner().invoke(
            aswfdocker.cli,
            ["build", "-g", "base", "-v", "2027", "--push", "YES", "--dry-run"],
        )
        self.assertEqual(result.exit_code, 0, msg=result.output)

    @staticmethod
    def _clang_needs_cmake(*args, **_kwargs):
        """A graph where clang tool-requires cmake, everything needing a build."""
        names = [name for name, _ in args[4]]
        order = buildorder.BuildOrder([names])
        if "clang" in names and "cmake" in names:
            order.add_edge("clang", "cmake")
        order.need_build = set(names)
        return order

    def _bake_targets(self, output):
        return [cmd.rsplit(" ", 1)[-1].rstrip("'") for cmd in self._would_run(output)]

    def test_common_builds_every_clang_version_once_each(self, mock_compute):
        mock_compute.side_effect = self._clang_needs_cmake
        result = CliRunner().invoke(
            aswfdocker.cli,
            ["build", "-t", "PACKAGE", "-g", "common", "-v", "2027", "--dry-run"],
        )
        self.assertEqual(result.exit_code, 0, msg=result.output)
        majors = list(index.Index().version_info("2027").clang_versions)
        # One build order per clang version, each covering the whole group
        self.assertEqual(mock_compute.call_count, len(majors))
        clang_versions = index.Index().version_info("2027").clang_versions
        for call, major in zip(mock_compute.call_args_list, majors):
            self.assertIn(("clang", clang_versions[major]), call.args[4])
            self.assertIn("cmake", [name for name, _ in call.args[4]])
        # ...but the other packages are only built by the first one
        self.assertEqual(
            self._bake_targets(result.output),
            [
                "ci-package-zlib-2027",
                "ci-package-openssl-2027",
                "ci-package-gnutls-2027",
                "ci-package-cmake-2027",
                "ci-package-ninja-2027",
                *(f"ci-package-clang-2027-clang{m}" for m in majors),
            ],
        )

    def test_target_to_clang_builds_its_dependencies_once(self, mock_compute):
        mock_compute.side_effect = self._clang_needs_cmake
        result = self._package_build("--target-to", "clang")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        majors = list(index.Index().version_info("2027").clang_versions)
        self.assertEqual(
            self._bake_targets(result.output),
            [
                "ci-package-cmake-2027",
                *(f"ci-package-clang-2027-clang{m}" for m in majors),
            ],
        )

    def test_target_clang_refuses_unbuilt_cmake(self, mock_compute):
        mock_compute.side_effect = self._clang_needs_cmake
        result = self._package_build("--target", "clang")
        self.assertEqual(result.exit_code, 1, msg=result.output)
        self.assertEqual(self._would_run(result.output), [])

    def test_single_clang_version(self, mock_compute):
        result = CliRunner().invoke(
            aswfdocker.cli,
            [
                "build",
                "-t",
                "PACKAGE",
                "-g",
                "common",
                "-v",
                "2027-clang22",
                "--dry-run",
            ],
        )
        self.assertEqual(result.exit_code, 0, msg=result.output)
        mock_compute.assert_called_once()
        self.assertEqual(
            self._bake_targets(result.output), ["ci-package-clang-2027-clang22"]
        )

    def test_target_to_rejected_for_images(self, _mock_compute):
        result = CliRunner().invoke(
            aswfdocker.cli,
            ["build", "--version", "2027", "--target-to", "openexr", "--dry-run"],
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("require --ci-image-type PACKAGE", result.output)

    @staticmethod
    def _nothing_needs_build(*args, **kwargs):
        order = _all_members_need_build(*args, **kwargs)
        order.need_build = set()
        return order

    def test_up_to_date_packages_are_skipped(self, mock_compute):
        mock_compute.side_effect = self._nothing_needs_build
        result = self._package_build("--target", "openexr")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertEqual(self._would_run(result.output), [])
        self.assertIn(">>>> 2027 level 1/1: 1 up to date: openexr\n", result.output)

    def test_force_rebuild_builds_up_to_date_packages(self, mock_compute):
        mock_compute.side_effect = self._nothing_needs_build
        result = self._package_build("--target", "openexr", "--force-rebuild")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertEqual(len(self._would_run(result.output)), 1)
        self.assertIn(">>>> 2027 level 1/1: 1 to build: openexr\n", result.output)

    def test_unbuilt_dependency_refuses_with_list(self, mock_compute):
        def imath_needs_build(*args, **_kwargs):
            names = [name for name, _ in args[4]]
            order = buildorder.BuildOrder([names])
            order.add_edge("openexr", "imath")
            order.need_build = {"imath", "openexr"}
            order.refs = {name: {f"{name}/x@aswftesting/vfx2027"} for name in names}
            return order

        mock_compute.side_effect = imath_needs_build
        result = self._package_build("--target", "openexr")
        self.assertEqual(result.exit_code, 1, msg=result.output)
        self.assertIn("imath/x@aswftesting/vfx2027", result.output)
        self.assertEqual(self._would_run(result.output), [])


@patch.object(
    builder.buildorder, "compute_build_order", side_effect=_all_members_need_build
)
class TestPackageBuildLog(unittest.TestCase):
    """Package build banners, GitHub Actions groups and timings (#519)."""

    def setUp(self):
        self._log_handlers = logging.getLogger("").handlers
        logging.getLogger("").handlers = []

    def tearDown(self):
        logging.getLogger("").handlers = self._log_handlers

    @staticmethod
    def _real_build(*args, github_actions=False, run_side_effect=None):
        """A non-dry-run openexr package build, with the docker buildx bake
        call stubbed out."""
        with (
            patch.object(builder.Builder, "_run", side_effect=run_side_effect),
            patch.object(
                builder.buildlog,
                "runner_info",
                return_value={
                    "cpu_model": "Test CPU",
                    "cpus": 4,
                    "memory_gib": 15.6,
                    "disk_free_gib": 100.0,
                },
            ),
        ):
            return CliRunner().invoke(
                aswfdocker.cli,
                [
                    "build",
                    "--ci-image-type",
                    "PACKAGE",
                    "--version",
                    "2027",
                    "--target",
                    "openexr",
                    *args,
                ],
                env={"GITHUB_ACTIONS": "true" if github_actions else "false"},
            )

    @staticmethod
    def _openexr_ref():
        version_info = index.Index().version_info("2027")
        return "openexr/" + version_info.all_package_versions["ASWF_OPENEXR_VERSION"]

    def test_package_build_banners_and_summary(self, _mock_compute):
        result = self._real_build()
        self.assertEqual(result.exit_code, 0, msg=result.output)
        ref = self._openexr_ref()
        out = result.output
        self.assertIn(
            ">>>> Runner: Test CPU, 4 CPUs, 15.6 GiB memory, 100.0 GiB free disk\n",
            out,
        )
        self.assertIn(f">>>> [1/1] 2027: building {ref} (level 1/1) at ", out)
        self.assertRegex(out, rf">>>> \[1/1\] 2027: built {ref} in \d+:\d\d:\d\d\n")
        self.assertIn(">>>> Build summary: 1 built, 0 failed, in ", out)
        self.assertRegex(out, rf">>>>\s+\d+:\d\d:\d\d  built   2027 {ref}\n")
        # The whole build is bracketed by start and end lines, the end one last
        self.assertRegex(
            out, r">>>> Build started at \S+ \S+ UTC: packages \S+ 2027\n>>>> Runner: "
        )
        self.assertRegex(
            out,
            r">>>> Build finished at \S+ \S+ UTC: succeeded in \d+:\d\d:\d\d\n$",
        )
        # Locally: no GitHub Actions groups, and Conan prints the profile itself
        self.assertNotIn("::group::", out)
        self.assertNotIn("Conan profile", out)

    def test_package_build_groups_on_github_actions(self, _mock_compute):
        result = self._real_build(github_actions=True)
        self.assertEqual(result.exit_code, 0, msg=result.output)
        out = result.output
        profile = index.Index().version_info("2027").conan_profile
        # At Conan's "notice" verbosity, the profile is logged once per year
        self.assertRegex(
            out, rf"::group::>>>> Conan profile {profile}\n(.*\n)*\[settings\]"
        )
        self.assertIn(f"::group::>>>> [1/1] 2027: building {self._openexr_ref()}", out)
        self.assertEqual(out.count("::group::"), out.count("::endgroup::"))
        # The end banner shows even when the group is folded
        self.assertRegex(out, r"::endgroup::\n>>>> \[1/1\] 2027: built ")

    def test_failed_package_build_is_reported_and_timed(self, _mock_compute):
        with tempfile.TemporaryDirectory() as tmp:
            timings_file = os.path.join(tmp, "timings.json")
            result = self._real_build(
                "--timings-file",
                timings_file,
                run_side_effect=builder.subprocess.CalledProcessError(1, "docker"),
            )
            self.assertNotEqual(result.exit_code, 0)
            with open(timings_file, encoding="utf-8") as f:
                timings = json.load(f)
        ref = self._openexr_ref()
        self.assertIn(f">>>> [1/1] 2027: FAILED {ref} after ", result.output)
        self.assertIn(">>>> Build summary: 0 built, 1 failed, in ", result.output)
        self.assertRegex(
            result.output,
            r">>>> Build finished at \S+ \S+ UTC: FAILED after \d+:\d\d:\d\d\n",
        )
        self.assertEqual(timings["runner"]["cpu_model"], "Test CPU")
        self.assertEqual(len(timings["builds"]), 1)
        build = timings["builds"][0]
        self.assertEqual(
            (build["version"], f"{build['package']}/{build['package_version']}"),
            ("2027", ref),
        )
        self.assertEqual((build["level"], build["result"]), (1, "failed"))
        self.assertTrue(build["start"] and build["end"])

    def test_dry_run_has_no_banners_or_summary(self, _mock_compute):
        result = TestBuilderCli._package_build("--target", "openexr")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertNotIn("Runner:", result.output)
        self.assertNotIn("building openexr/", result.output)
        self.assertNotIn("Build summary", result.output)
        self.assertNotIn("Build started", result.output)
        self.assertNotIn("Build finished", result.output)


class TestImageBuildLog(unittest.TestCase):
    """Image build banners: one section around the single bake call."""

    def setUp(self):
        self._log_handlers = logging.getLogger("").handlers
        logging.getLogger("").handlers = []

    def tearDown(self):
        logging.getLogger("").handlers = self._log_handlers

    @staticmethod
    def _image_build(*args, github_actions=False, run_side_effect=None):
        """A ci-common 2027 image build, with the docker buildx bake call
        stubbed out."""
        with (
            patch.object(
                builder.Builder, "_run", side_effect=run_side_effect
            ) as mock_run,
            patch.object(builder.conancache, "cache_states", return_value={}),
            patch.object(
                builder.buildlog,
                "runner_info",
                return_value={
                    "cpu_model": "Test CPU",
                    "cpus": 4,
                },
            ),
        ):
            result = CliRunner().invoke(
                aswfdocker.cli,
                [
                    "build",
                    "--ci-image-type",
                    "IMAGE",
                    "--group",
                    "common",
                    "--version",
                    "2027",
                    *args,
                ],
                env={"GITHUB_ACTIONS": "true" if github_actions else "false"},
            )
        return result, mock_run

    def test_image_build_banners(self):
        result, mock_run = self._image_build()
        self.assertEqual(result.exit_code, 0, msg=result.output)
        out = result.output
        self.assertEqual(mock_run.call_count, 1)
        clangs = index.Index().version_info("2027").clang_versions
        count = f"{len(clangs)} image{'' if len(clangs) == 1 else 's'}"
        self.assertIn(">>>> Build started at ", out)
        self.assertIn(": images common 2027\n", out)
        self.assertRegex(out, r">>>> Build finished at .*: succeeded in ")
        self.assertIn(f">>>> common 2027: {count} to build in parallel\n", out)
        for clang in clangs:
            self.assertRegex(
                out,
                rf">>>>   ci-common-2027-clang{clang}: .*/ci-common:2027-clang{clang}, ",
            )
        self.assertIn(f">>>> common 2027: building {count} at ", out)
        self.assertRegex(out, rf">>>> common 2027: built {count} in \d+:\d\d:\d\d\n")
        self.assertNotIn("::group::", out)

    def test_image_build_group_on_github_actions(self):
        result, _ = self._image_build(github_actions=True)
        self.assertEqual(result.exit_code, 0, msg=result.output)
        out = result.output
        self.assertIn("::group::>>>> common 2027: building ", out)
        self.assertEqual(out.count("::group::"), out.count("::endgroup::"))
        self.assertRegex(out, r"::endgroup::\n>>>> common 2027: built ")

    def test_failed_image_build_is_reported(self):
        result, _ = self._image_build(
            run_side_effect=builder.subprocess.CalledProcessError(1, "docker")
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertRegex(
            result.output, r">>>> common 2027: FAILED \d+ images? after \d+:\d\d:\d\d\n"
        )
        self.assertRegex(
            result.output,
            r">>>> Build finished at \S+ \S+ UTC: FAILED after \d+:\d\d:\d\d\n",
        )

    def test_force_reinstall_packages_rejected_for_packages(self):
        result = CliRunner().invoke(
            aswfdocker.cli,
            [
                "build",
                "--ci-image-type",
                "PACKAGE",
                "--version",
                "2027",
                "--target",
                "openexr",
                "--force-reinstall-packages",
                "--dry-run",
            ],
        )
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(
            "--force-reinstall-packages requires --ci-image-type IMAGE", result.output
        )

    def test_image_force_options_reach_the_bake_file(self):
        result, mock_run = self._image_build(
            "--force-rebuild", "--force-reinstall-packages", "--dry-run"
        )
        self.assertEqual(result.exit_code, 0, msg=result.output)
        bake_path = os.path.join(
            tempfile.gettempdir(), "docker-bake-IMAGE-common-2027.json"
        )
        with open(bake_path, encoding="utf-8") as f:
            targets = json.load(f)["target"]
        for name, t in targets.items():
            self.assertNotEqual(t["args"]["ASWF_IMAGE_REBUILD_GENERATION"], "", name)
            self.assertNotEqual(t["args"]["ASWF_CONAN_CACHE_STATE"], "", name)
            self.assertNotIn("pull", t, name)
        args = next(iter(targets.values()))["args"]
        # The base image is pulled first, then the images are built.
        self.assertEqual(
            mock_run.call_args_list[0].args[0],
            [
                "docker",
                "pull",
                f"{args['ASWF_BASEOS_IMAGE']}:{args['ASWF_CUDA_VERSION']}"
                f"-runtime-{args['ASWF_BASEOS_DISTRO']}",
            ],
        )
        self.assertEqual(
            mock_run.call_args_list[-1].args[0][:3], ["docker", "buildx", "bake"]
        )

    def test_image_dry_run_has_no_banners(self):
        result, mock_run = self._image_build("--dry-run")
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertNotIn(">>>>", result.output)
        self.assertTrue(mock_run.call_args.kwargs["dry_run"])


def _clangs(year):
    return list(index.Index().version_info(year).clang_versions)
