# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
CI Image and Package Builder
"""

import functools
import json
import logging
import subprocess
import os
import re
import sys
import tempfile
import typing
import uuid

import yaml

from aswfdocker import (
    bake,
    buildlog,
    buildorder,
    conancache,
    constants,
    aswfinfo,
    utils,
    groupinfo,
    index,
)

logger = logging.getLogger(__name__)

# The UTC time of an image's last --force-rebuild, see
# ASWF_IMAGE_REBUILD_GENERATION in ci-image-dockerfile.jinja2.
REBUILD_GENERATION_LABEL = "io.aswf.docker.rebuild-generation"


class PackageSelection(typing.NamedTuple):
    """Which members of a package group to build; see buildorder.plan_build().
    Empty target lists select the whole group."""

    targets: typing.Sequence[str] = ()
    targets_to: typing.Sequence[str] = ()
    targets_from: typing.Sequence[str] = ()
    force: bool = False


class Builder:
    """Builder generates a "docker buildx bake" json file to drive the parallel builds of Docker images."""

    def __init__(
        self,
        build_info: aswfinfo.ASWFInfo,
        group_info: groupinfo.GroupInfo,
        push: bool = False,
        conan_remote: str = constants.CONAN_REMOTE_AUTO,
        conan_verbosity: str = buildlog.CONAN_VERBOSITY_AUTO,
        timings_file: typing.Optional[str] = None,
        rebuild_images: bool = False,
        reinstall_packages: bool = False,
    ):
        self.push = push
        self.build_info = build_info
        self.group_info = group_info
        self.index = index.Index()
        self.conan_remote = utils.resolve_conan_remote(
            conan_remote, build_info.package_org
        )
        # See ASWF_CONAN_NONCE in packages/common/Dockerfile: the build plan
        # has already decided every package bake runs must build, so BuildKit
        # must never replay one from its layer cache.
        self.conan_nonce = uuid.uuid4().hex
        self._git_provenance_cache: typing.Optional[typing.Dict[str, str]] = None
        self.conan_verbosity = buildlog.resolve_conan_verbosity(conan_verbosity)
        # Where to also write the package build timings as JSON, if anywhere.
        self.timings_file = timings_file
        # Image builds: see ASWF_IMAGE_REBUILD_GENERATION and
        # ASWF_CONAN_CACHE_STATE in ci-image-dockerfile.jinja2.
        self.forced_rebuild_generation = (
            buildlog.utc_now().strftime("%Y%m%dT%H%M%SZ") if rebuild_images else ""
        )
        # Whether to reuse each image's rebuild generation from its local
        # image's label, set by build(); otherwise it's empty unless forced.
        self.read_rebuild_generations = False
        # External base images (e.g. nvidia/cuda:...) of the images a
        # --force-rebuild rebuilds, which _build_images() pulls first.
        self.base_images_to_pull: typing.Set[str] = set()
        self.reinstall_packages = reinstall_packages
        # {release: state} from conancache.cache_states(), set by build().
        self.conan_cache_states: typing.Dict[str, str] = {}

    def _git_provenance(self) -> typing.Dict[str, str]:
        if self._git_provenance_cache is None:
            self._git_provenance_cache = utils.git_provenance(utils.get_git_top_level())
        return self._git_provenance_cache

    def make_bake_dict(
        self,
        build_missing: bool,
    ) -> typing.Dict[str, dict]:
        root: typing.Dict[str, dict] = {}
        root["target"] = {}
        for image, version in self.group_info.iter_images_versions():
            major_version = utils.get_major_version(version)
            version_info = self.index.version_info(major_version)
            if self.group_info.type == constants.ImageType.PACKAGE:
                # tags may not make much sense for Conan packages
                tags = [
                    f"{constants.DOCKER_REGISTRY}/{self.build_info.docker_org}"
                    + f"/ci-baseos-gl-conan:{version_info.release}"
                ]
                docker_file = constants.CONAN_PACKAGE_DOCKERFILE
            else:
                tags = version_info.get_tags(version, self.build_info.docker_org, image)
                docker_file = f"{image}/Dockerfile"

            args = utils.common_conan_bake_args(
                self.build_info.docker_org,
                self.build_info.package_org,
                version_info,
            )
            args["ASWF_VERSION"] = version
            # Both package builds (conan create) and image builds (conan
            # install) resolve packages, so both get the remote policy.
            args["ASWF_CONAN_REMOTE_ARGS"] = " ".join(
                utils.conan_remote_args(self.conan_remote)
            )
            if self.group_info.type == constants.ImageType.PACKAGE:
                # params as env var needed for conan build
                args.update(
                    {
                        "ASWF_PKG_NAME": image.replace("ci-package-", ""),
                        "ASWF_PKG_VERSION": version_info.all_package_versions.get(
                            utils.package_version_key(image.replace("ci-package-", ""))
                        ),
                        "ASWF_CONAN_BUILD_MISSING": (
                            "--build=missing" if build_missing else ""
                        ),
                        "ASWF_CONAN_PUSH": "TRUE" if self.push else "",
                        "ASWF_CONAN_NONCE": self.conan_nonce,
                        "ASWF_CONAN_VERBOSITY": self.conan_verbosity,
                        # Recorded in each built package's Conan metadata by
                        # the hook_aswf_provenance hook, for image SBOMs.
                        **self._git_provenance(),
                    }
                )
            else:
                generation = self._rebuild_generation(tags, version)
                args["ASWF_IMAGE_REBUILD_GENERATION"] = generation
                args["ASWF_CONAN_CACHE_STATE"] = self.conan_cache_states.get(
                    version_info.release, ""
                )
            args.update(version_info.all_package_versions)
            target_dict: typing.Dict[str, typing.Any] = {
                "context": ".",
                "dockerfile": docker_file,
                "args": args,
                "labels": {
                    "org.opencontainers.image.created": self.build_info.build_date,
                    "org.opencontainers.image.revision": self.build_info.vcs_ref,
                },
                "tags": tags,
                "output": ["type=registry,push=true" if self.push else "type=docker"],
            }
            if args.get("ASWF_IMAGE_REBUILD_GENERATION"):
                # Where later builds find it, see _rebuild_generation().
                target_dict["labels"][REBUILD_GENERATION_LABEL] = args[
                    "ASWF_IMAGE_REBUILD_GENERATION"
                ]
            # Artifactory downloads are anonymous: only package uploads need
            # the credentials.
            if self.group_info.type == constants.ImageType.PACKAGE and self.push:
                target_dict["secret"] = [
                    "id=conan_login_username,env=CONAN_LOGIN_USERNAME",
                    "id=conan_password,env=CONAN_PASSWORD",
                ]
            # Rebuilt images also get their base image again, unless it's one
            # of ours (e.g. ci-common), which may only exist locally. Pulled
            # into the local image store rather than with bake's "pull": BuildKit
            # keys a base image resolved from the registry differently from the
            # same image in the local store, so normal builds (which use the
            # local store) would never reuse the layers of the rebuild.
            if self.forced_rebuild_generation:
                base = _external_base(utils.get_git_top_level(), image, args)
                if base:
                    self.base_images_to_pull.add(base)
            # Docker Desktop on Apple Silicon defaults to linux/arm64; pin amd64 to match CI.
            if sys.platform == "darwin":
                target_dict["platforms"] = ["linux/amd64"]
            root["target"][f"{image}-{major_version}"] = target_dict

        root["group"] = {"default": {"targets": list(root["target"].keys())}}
        return root

    def make_bake_jsonfile(
        self,
        build_missing: bool,
    ) -> typing.Optional[str]:
        d = self.make_bake_dict(build_missing)
        if not d["group"]["default"]["targets"]:
            return None
        groups = "-".join(self.group_info.names)
        versions = "-".join(self.group_info.versions)
        path = os.path.join(
            tempfile.gettempdir(),
            f"docker-bake-{self.group_info.type.name}-{groups}-{versions}.json",
        )
        bake.write_bake_jsonfile(path, d)
        return path

    def _run(self, cmd: typing.List[str], dry_run: bool):
        if dry_run:
            logger.info("Would run: '%s'", " ".join(cmd))
        else:
            logger.info("Building: '%s'", " ".join(cmd))
            subprocess.run(cmd, check=True, cwd=self.build_info.repo_root)

    def _build_conan_package(
        self,
        image,
        version,
        dry_run,
        progress,
        bake_jsonfile,
    ):
        major_version = utils.get_major_version(version)

        # buildx bake --set allows us to override settings in the bake file and avoid having
        #   to rewrite it.
        # output=type=cacheonly : no container is produced, we only want the cache containing
        #   the output of conan builds
        # target=ci-conan-package-builder : see packages/common/Dockerfile for the Conan
        #   build container which runs:
        #
        # - conan create
        # - conan upload main version (conditional)
        #
        runcmd = bake.bake_command(
            bake_jsonfile,
            build_targets=[f"ci-package-{image}-{major_version}"],
            overrides={
                "output": "type=cacheonly",
                "target": "ci-conan-package-builder",
            },
            progress=progress,
        )

        self._run(
            runcmd,
            dry_run=dry_run,
        )

    def build(
        self,
        dry_run: bool = False,
        progress: str = "",
        build_missing=False,
        selection: typing.Optional[PackageSelection] = None,
    ) -> None:
        images_and_versions = []
        for image, version in self.group_info.iter_images_versions(get_image=True):
            images_and_versions.append((image, version))

        if not images_and_versions:
            return

        if self.group_info.type == constants.ImageType.IMAGE:
            self._set_conan_cache_states(dry_run, progress)
            # Like the Conan cache state: GitHub Actions runners have no
            # cached layers to reuse.
            self.read_rebuild_generations = not (dry_run or utils.on_github_actions())
            if self.forced_rebuild_generation:
                buildlog.emit(
                    f"Rebuilding every step of the images: rebuild generation "
                    f"{self.forced_rebuild_generation}"
                )
        path = self.make_bake_jsonfile(build_missing)
        if not path:
            return
        if dry_run:
            self._build_group(path, images_and_versions, True, progress, selection)
            return
        # Start and end lines, so it's clear from the tail of a log whether
        # the whole build is over
        kind = (
            "images"
            if self.group_info.type == constants.ImageType.IMAGE
            else "packages"
        )
        what = (
            f"{kind} {' '.join(self.group_info.names)} "
            f"{' '.join(self.group_info.versions)}"
        )
        start = buildlog.utc_now()
        buildlog.emit(f"Build started at {buildlog.format_time(start)}: {what}")
        result = "FAILED after"
        try:
            buildlog.emit(f"Runner: {buildlog.describe_runner(buildlog.runner_info())}")
            self._build_group(path, images_and_versions, False, progress, selection)
            result = "succeeded in"
        except KeyboardInterrupt:
            result = "INTERRUPTED after"
            raise
        finally:
            end = buildlog.utc_now()
            duration = buildlog.format_duration((end - start).total_seconds())
            buildlog.emit(
                f"Build finished at {buildlog.format_time(end)}: {result} {duration}"
            )

    def _rebuild_generation(self, tags: typing.Sequence[str], version: str) -> str:
        """The image's ASWF_IMAGE_REBUILD_GENERATION: new with --force-rebuild,
        otherwise the one its local image was built with, so builds reuse the
        layers of the last --force-rebuild instead of replaying older ones."""
        if self.forced_rebuild_generation:
            return self.forced_rebuild_generation
        if not self.read_rebuild_generations:
            return ""
        # The tag with the release's minor version, e.g. ci-common:2027-clang22.5
        tag = next(
            (t for t in tags if t.endswith(f":{version}")),
            tags[0],
        )
        generation = _local_image_label(tag, REBUILD_GENERATION_LABEL)
        logger.info("%s: rebuild generation %s", tag, generation or "none")
        return generation

    def _set_conan_cache_states(self, dry_run: bool, progress: str) -> None:
        """Sets the ASWF_CONAN_CACHE_STATE of each release of the images."""
        version_infos = [
            self.index.version_info(utils.get_major_version(version))
            for _, version in self.group_info.iter_images_versions()
        ]
        releases = sorted({v.release for v in version_infos})
        if self.reinstall_packages:
            # --force-reinstall-packages: whatever the cache holds.
            nonce = uuid.uuid4().hex
            self.conan_cache_states = {release: nonce for release in releases}
        elif utils.on_github_actions():
            # Runners start without a layer cache, so nothing can be stale.
            self.conan_cache_states = {}
        elif dry_run:
            logger.debug("Would query the Conan cache state of %s", " ".join(releases))
        else:
            self.conan_cache_states = conancache.cache_states(
                self.build_info.repo_root,
                self.build_info.docker_org,
                self.build_info.package_org,
                version_infos,
                progress or "plain",
            )

    def _build_group(
        self,
        path: str,
        images_and_versions: typing.Sequence[typing.Tuple[str, str]],
        dry_run: bool,
        progress: str,
        selection: typing.Optional[PackageSelection],
    ) -> None:
        if self.group_info.type == constants.ImageType.IMAGE:
            self._build_images(path, dry_run, progress)
        else:
            self._build_conan_packages(
                images_and_versions,
                path,
                dry_run,
                progress,
                selection or PackageSelection(),
            )

    def _build_images(self, bake_jsonfile: str, dry_run: bool, progress: str) -> None:
        """Builds every image target of the bake file in a single (parallel)
        docker buildx bake call. Their output is interleaved, so the whole
        call is one log section: the images it builds with their tags are
        listed first, and an end banner gives its result and duration."""
        runcmd = bake.bake_command(
            bake_jsonfile, build_targets=[], overrides={}, progress=progress
        )
        for base in sorted(self.base_images_to_pull):
            if not dry_run:
                buildlog.emit(f"Pulling base image {base}")
            self._run(["docker", "pull", base], dry_run=dry_run)
        if dry_run:
            self._run(runcmd, dry_run=True)
            return
        with open(bake_jsonfile, encoding="utf-8") as f:
            targets = json.load(f)["target"]
        what = f"{' '.join(self.group_info.names)} {' '.join(self.group_info.versions)}"
        count = f"{len(targets)} image{'' if len(targets) == 1 else 's'}"
        buildlog.emit(f"{what}: {count} to build in parallel")
        for name in sorted(targets):
            buildlog.emit(f"  {name}: {', '.join(targets[name].get('tags', []))}")
        start = buildlog.utc_now()
        result = "FAILED"
        try:
            with buildlog.section(
                f"{what}: building {count} at {buildlog.format_time(start)}"
            ):
                self._run(runcmd, dry_run=False)
            result = "built"
        finally:
            duration = buildlog.format_duration(
                (buildlog.utc_now() - start).total_seconds()
            )
            buildlog.emit(
                f"{what}: {result} {count} "
                f"{'in' if result == 'built' else 'after'} {duration}"
            )

    def _conan_build_passes(
        self, images_and_versions: typing.Sequence[typing.Tuple[str, str]]
    ) -> typing.Iterator[typing.Tuple[str, typing.List[typing.Tuple[str, str]]]]:
        """Splits the (package, version) pairs to build into build passes:
        one per year, or, when per-clang packages (see per_clang_packages in
        versions.yaml) are included, one per clang version of that year.
        Each pass holds the year's other packages too, so that its build
        order covers dependencies between them (e.g. clang tool-requiring
        cmake). Yields (pass version, its (package, version) pairs)."""
        by_year: typing.Dict[str, typing.List[typing.Tuple[str, str]]] = {}
        for image, version in images_and_versions:
            year = utils.get_major_version(version).split("-")[0]
            by_year.setdefault(year, []).append((image, version))
        for year, pairs in by_year.items():
            per_clang: typing.Dict[str, typing.List[typing.Tuple[str, str]]] = {}
            others = []
            for image, version in pairs:
                major_version = utils.get_major_version(version)
                if image in self.index.per_clang_packages:
                    per_clang.setdefault(major_version, []).append((image, version))
                else:
                    others.append((image, version))
            if not per_clang:
                yield year, others
            for clang_version, clang_pairs in per_clang.items():
                yield clang_version, others + clang_pairs

    def _build_conan_packages(
        self,
        images_and_versions: typing.Sequence[typing.Tuple[str, str]],
        bake_jsonfile: str,
        dry_run: bool,
        progress: str,
        selection: PackageSelection,
    ) -> None:
        """Builds the selected members of the group, pass by pass (see
        _conan_build_passes()), in the order Conan's dependency graph
        dictates, skipping packages whose binary is already up to date
        (unless forced) or that an earlier pass of the same year builds.
        The graph is computed even for a dry run: it's the only way to know
        what would be built."""
        repo_root = utils.get_git_top_level()
        with_recipes = []
        for image, version in images_and_versions:
            if not os.path.exists(
                os.path.join(repo_root, "packages", "conan", "recipes", image)
            ):
                logger.warning("Recipe for %s not found: skipping!", image)
                continue
            with_recipes.append((image, version))

        timings = buildlog.BuildTimings(runner=buildlog.runner_info())
        try:
            self._build_conan_passes(
                repo_root,
                with_recipes,
                bake_jsonfile,
                dry_run,
                progress,
                selection,
                timings,
            )
        finally:
            if timings.builds:
                self._report_timings(timings)

    def _report_timings(self, timings: buildlog.BuildTimings) -> None:
        """Logs how long each package build took, and writes it all to
        the timings file if any."""
        for line in timings.summary_lines():
            buildlog.emit(line)
        if self.timings_file:
            timings.write_json(self.timings_file)
            logger.info("Package build timings written to %s", self.timings_file)

    def _build_conan_passes(
        self,
        repo_root: str,
        with_recipes: typing.Sequence[typing.Tuple[str, str]],
        bake_jsonfile: str,
        dry_run: bool,
        progress: str,
        selection: PackageSelection,
        timings: buildlog.BuildTimings,
    ) -> None:
        # Per year: packages an earlier pass builds (per-clang ones excluded,
        # as each pass builds a different version of them).
        done: typing.Dict[str, typing.Set[str]] = {}
        for pass_version, pairs in self._conan_build_passes(with_recipes):
            versions = dict(pairs)
            version_info = self.index.version_info(pass_version)
            year_done = done.setdefault(version_info.major_version, set())
            channel = version_info.conan_channel
            members = [
                (
                    image,
                    version_info.all_package_versions[utils.package_version_key(image)],
                )
                for image in versions
            ]

            logger.info(
                "Computing Conan build order for %s (%s)", pass_version, channel
            )
            order = buildorder.compute_build_order(
                repo_root,
                self.build_info.docker_org,
                self.build_info.package_org,
                version_info,
                members,
                conan_remote=self.conan_remote,
            )
            plan = buildorder.plan_build(
                order,
                list(versions),
                selection.targets,
                selection.targets_to,
                selection.targets_from,
                selection.force,
                done=year_done,
            )
            levels = self._log_build_plan(pass_version, channel, order, plan)
            year_done.update(
                image
                for image in plan.to_build
                if image not in self.index.per_clang_packages
            )
            if plan.to_build and not dry_run:
                self._log_profile(repo_root, str(version_info.conan_profile))
            # As of Conan 2.18, parallel builds are still not supported and can result in
            # database lock failures, so we have to build sequentially.
            for number, image in enumerate(plan.to_build, start=1):
                if dry_run:
                    self._build_conan_package(
                        image, versions[image], dry_run, progress, bake_jsonfile
                    )
                    continue
                self._timed_conan_package_build(
                    timings,
                    f"[{number}/{len(plan.to_build)}] {pass_version}",
                    buildlog.PackageBuild(
                        version=pass_version,
                        package=image,
                        package_version=dict(members)[image],
                        level=levels[image],
                        start="",
                    ),
                    len(set(levels.values())),
                    functools.partial(
                        self._build_conan_package,
                        image,
                        versions[image],
                        dry_run,
                        progress,
                        bake_jsonfile,
                    ),
                )

    @staticmethod
    def _log_build_plan(
        pass_version: str,
        channel: str,
        order: buildorder.BuildOrder,
        plan: buildorder.BuildPlan,
    ) -> typing.Dict[str, int]:
        """Logs the packages a build pass builds and finds up to date, by
        dependency level (a level only depends on earlier ones). Returns
        each package's level number, counting only levels with any of
        them."""
        grouped = order.group_by_level([*plan.to_build, *plan.up_to_date])
        buildlog.emit(
            f"{pass_version} ({channel}): {len(plan.to_build)} to build, "
            f"{len(plan.up_to_date)} up to date, "
            f"in {len(grouped)} dependency level{'' if len(grouped) == 1 else 's'}"
        )
        levels: typing.Dict[str, int] = {}
        for number, names in enumerate(grouped, start=1):
            to_build = [n for n in names if n in plan.to_build]
            up_to_date = [n for n in names if n not in plan.to_build]
            parts = []
            if to_build:
                parts.append(f"{len(to_build)} to build: {', '.join(to_build)}")
            if up_to_date:
                parts.append(f"{len(up_to_date)} up to date: {', '.join(up_to_date)}")
            buildlog.emit(
                f"{pass_version} level {number}/{len(grouped)}: {'; '.join(parts)}"
            )
            levels.update((n, number) for n in names)
        return levels

    def _log_profile(self, repo_root: str, profile: str) -> None:
        """Logs a build pass's Conan profile once, when the Conan verbosity
        is too low for `conan create` to print it for every package."""
        if buildlog.conan_prints_profile(self.conan_verbosity):
            return
        path = os.path.join(
            repo_root, "packages", "conan", "settings", "profiles", profile
        )
        with buildlog.section(f"Conan profile {profile}"):
            try:
                with open(path, encoding="utf-8") as f:
                    print(f.read(), end="", flush=True)
            except OSError as e:
                logger.warning("Can't read Conan profile %s: %s", path, e)

    @staticmethod
    def _timed_conan_package_build(
        timings: buildlog.BuildTimings,
        prefix: str,
        record: buildlog.PackageBuild,
        level_count: int,
        build: typing.Callable[[], None],
    ) -> None:
        """Runs one package build between start and end banners (folded
        into a group on GitHub Actions), recording its duration."""
        ref = f"{record.package}/{record.package_version}"
        start = buildlog.utc_now()
        record.start = start.isoformat(timespec="seconds")
        timings.builds.append(record)
        try:
            with buildlog.section(
                f"{prefix}: building {ref} (level {record.level}/{level_count}) "
                f"at {buildlog.format_time(start)}"
            ):
                build()
            record.result = "built"
        except BaseException:
            record.result = "failed"
            raise
        finally:
            end = buildlog.utc_now()
            record.end = end.isoformat(timespec="seconds")
            record.seconds = round((end - start).total_seconds(), 1)
            duration = buildlog.format_duration(record.seconds)
            if record.result == "built":
                buildlog.emit(f"{prefix}: built {ref} in {duration}")
            else:
                buildlog.emit(f"{prefix}: FAILED {ref} after {duration}")


@functools.lru_cache(maxsize=None)
def _docker_from(repo_root: str, image: str) -> str:
    """The image's FROM: docker_from in its image.yaml, e.g.
    ${ASWF_BASEOS_IMAGE}:${ASWF_CUDA_VERSION}-runtime-${ASWF_BASEOS_DISTRO}."""
    with open(os.path.join(repo_root, image, "image.yaml"), encoding="utf-8") as f:
        return str(yaml.safe_load(f).get("docker_from", ""))


def _external_base(
    repo_root: str, image: str, args: typing.Mapping[str, str]
) -> typing.Optional[str]:
    """The image's base image with the build args filled in, if it's someone
    else's (e.g. nvidia/cuda:13.1.2-runtime-rockylinux9) rather than one of
    ours, built FROM ${ASWF_ORG}/..."""
    docker_from = _docker_from(repo_root, image)
    if not docker_from or docker_from.startswith("${ASWF_ORG}/"):
        return None
    return re.sub(r"\$\{(\w+)\}", lambda m: str(args[m.group(1)]), docker_from)


def _local_image_label(image: str, label: str) -> str:
    """The label of a local image, empty if the image or label is missing."""
    result = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{json .Config.Labels}}", image],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    try:
        labels = json.loads(result.stdout) or {}
    except json.JSONDecodeError:
        return ""
    return str(labels.get(label, ""))
