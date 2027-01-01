# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
The state of each release's packages in the local Conan cache, so image
builds reinstall their Conan packages when those changed.

An image installs its Conan packages from the Conan cache mount of its
year (id=aswf-conan-cache-<year>), whose contents BuildKit never looks at:
its layer cache keys that step on its command, ARGs and bind-mounted files
only. So after packages were rebuilt locally, an image build would replay
the cached install of the older packages. builder.py passes the state computed here as
the ASWF_CONAN_CACHE_STATE build ARG of that step (see
ci-image-dockerfile.jinja2), so it reruns whenever the state changed.

The state is a hash of `conan list` of every package revision in the
release's Conan channel (e.g. vfx2027_5): any package of the release built,
rebuilt or removed reinstalls the packages of all of the release's images,
which is quick, and packages of other releases don't. It's listed in one
`docker buildx bake` call, running every release's query in parallel in
packages/common/Dockerfile's ci-conan-graph-output path like buildorder.py,
in the release's ci-baseos-gl-conan image.
"""

import hashlib
import json
import logging
import os
import subprocess
import tempfile
import typing
import uuid

from aswfdocker import bake, buildlog, buildorder, constants, utils, versioninfo

logger = logging.getLogger(__name__)


def _list_script(package_org: str, channel: str) -> str:
    return f'conan list "*/*@{package_org}/{channel}#*:*#*" --format=json'


def _builder_image(docker_org: str, version_info: versioninfo.VersionInfo) -> str:
    # The FROM of packages/common/Dockerfile's ci-conan-package-builder stage.
    return f"{docker_org}/ci-baseos-gl-conan:{version_info.release}"


def _image_exists(image: str) -> bool:
    return (
        subprocess.run(
            ["docker", "image", "inspect", image],
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )


def _target_name(release: str) -> str:
    return f"ci-conan-cache-state-{release.replace('.', '_')}"


def _bake_dict(
    docker_org: str,
    package_org: str,
    version_infos: typing.Sequence[versioninfo.VersionInfo],
) -> dict:
    # See ASWF_CONAN_NONCE in packages/common/Dockerfile: the query must
    # run every time, never replay a previous run's output.
    nonce = uuid.uuid4().hex
    targets = {}
    for version_info in version_infos:
        args = utils.common_conan_bake_args(docker_org, package_org, version_info)
        args["ASWF_CONAN_GRAPH_SCRIPT"] = _list_script(
            package_org, version_info.conan_channel
        )
        args["ASWF_CONAN_NONCE"] = nonce
        targets[_target_name(version_info.release)] = {
            "context": ".",
            "dockerfile": constants.CONAN_PACKAGE_DOCKERFILE,
            "target": "ci-conan-graph-output",
            "args": args,
        }
    return {"target": targets}


def _bake_command(
    bake_jsonfile: str,
    version_infos: typing.Sequence[versioninfo.VersionInfo],
    output_root: str,
    progress: str,
) -> typing.List[str]:
    cmd = bake.bake_command(
        bake_jsonfile, build_targets=[], overrides={}, progress=progress
    )
    # Into directories created beforehand, like buildorder.py: buildx (e.g.
    # 0.39) refuses to create them in a directory outside its working
    # directory without --allow=fs.write=<directory>.
    for version_info in version_infos:
        dest = os.path.join(output_root, version_info.release)
        os.makedirs(dest, exist_ok=True)
        cmd.append(
            f"--set={_target_name(version_info.release)}.output=type=local,dest={dest}"
        )
    cmd += [_target_name(v.release) for v in version_infos]
    return cmd


def _state_from_listing(path: str) -> typing.Tuple[str, int]:
    """The state (a hash of the listing) and the number of packages."""
    with open(path, encoding="utf-8") as f:
        listing = json.load(f)
    cache = listing.get("Local Cache", {})
    packages = sum(
        len(revision.get("packages", {}))
        for recipe in cache.values()
        for revision in recipe.get("revisions", {}).values()
    )
    canonical = json.dumps(cache, sort_keys=True).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16], packages


def cache_states(
    repo_root: str,
    docker_org: str,
    package_org: str,
    version_infos: typing.Iterable[versioninfo.VersionInfo],
    progress: str = "plain",
) -> typing.Dict[str, str]:
    """{release: state} for every release of `version_infos`.

    A release whose state can't be known (no local ci-baseos-gl-conan image
    to list it in, or the query failed) gets a new random state, reinstalling
    its packages: an unneeded reinstall is quick, while a missed one leaves
    images with older packages.
    """
    by_release = {v.release: v for v in version_infos}
    states = {}
    to_query = []
    for release, version_info in sorted(by_release.items()):
        image = _builder_image(docker_org, version_info)
        if _image_exists(image):
            to_query.append(version_info)
        else:
            # Without the image, packages of the release can't have been
            # built locally, and listing them would pull it.
            buildlog.emit(
                f"Conan cache state {release}: unknown, no local {image} image: "
                "reinstalling its Conan packages"
            )
            states[release] = uuid.uuid4().hex
    if not to_query:
        return states

    with tempfile.TemporaryDirectory() as tmpdir:
        bake_jsonfile = os.path.join(tmpdir, "docker-bake-conan-cache-state.json")
        bake.write_bake_jsonfile(
            bake_jsonfile, _bake_dict(docker_org, package_org, to_query)
        )
        cmd = _bake_command(bake_jsonfile, to_query, tmpdir, progress)
        logger.info("Querying the Conan cache: '%s'", " ".join(cmd))
        result = subprocess.run(
            cmd, cwd=repo_root, capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            logger.warning(
                "Could not list the Conan cache (exit %d):\n%s",
                result.returncode,
                result.stderr,
            )
        for version_info in to_query:
            release = version_info.release
            path = os.path.join(tmpdir, release, buildorder.BUILD_ORDER_FILENAME)
            try:
                if result.returncode != 0:
                    raise OSError("query failed")
                state, packages = _state_from_listing(path)
            except (OSError, ValueError) as exc:
                logger.warning("No Conan cache listing for %s: %s", release, exc)
                buildlog.emit(
                    f"Conan cache state {release}: unknown: reinstalling its "
                    "Conan packages"
                )
                states[release] = uuid.uuid4().hex
                continue
            buildlog.emit(
                f"Conan cache state {release}: {state} "
                f"({packages} packages in {version_info.conan_channel})"
            )
            states[release] = state
    return states
