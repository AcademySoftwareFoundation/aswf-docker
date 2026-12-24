# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Main aswfdocker command line implementation using click
"""

import os
import logging

import click

from aswfdocker import (
    builder,
    buildlog,
    buildorder,
    aswfinfo,
    groupinfo,
    constants,
    dockergen as aswf_dockergen,
    index,
    utils,
    settings as aswf_settings,
)
from aswfdocker import conandiff as conandiff_mod
from aswfdocker.cli import release as release_commands
from aswfdocker.cli.options import (
    common_image_options,
    get_group_info,
    pass_build_info,
)


logger = logging.getLogger("build-images")


@click.group()
@click.option(
    "--repo-root",
    "-r",
    envvar="ASWF_REPO_ROOT",
    default=".",
    help="Root of aswf-docker repository",
)
@click.option("--repo-uri", "-u", help="URL of current Git Repository")
@click.option("--source-branch", "-b", help="Current git branch name")
@click.option("--verbose", "-v", is_flag=True, help="Enables verbose mode.")
@click.version_option("1.0")
@click.pass_context
def cli(ctx, repo_root, repo_uri, source_branch, verbose):
    """aswfdocker is a command line interface to build ASWF Docker packages and CI images"""
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    ctx.obj = aswfinfo.ASWFInfo(
        repo_uri=repo_uri,
        source_branch=source_branch,
        repo_root=os.path.abspath(repo_root),
    )


@cli.command()
@common_image_options
@click.option(
    "--push",
    "-p",
    type=click.Choice(["YES", "NO", "AUTO"], case_sensitive=False),
    default="NO",
    help="Push built images to Docker Hub and Conan packages to Artifactory "
    "(GitHub Actions only).",
)
@click.option("--dry-run", "-d", is_flag=True, help="Just logs what would happen.")
@click.option(
    "--progress",
    "-pr",
    type=click.Choice(("auto", "tty", "plain"), case_sensitive=True),
    default="auto",
    help='Set type of progress output for "docker buildx bake" command.',
)
@click.option(
    "--use-conan",
    "-c",
    is_flag=True,
    expose_value=False,
    deprecated="This option is no longer relevant since all packages are built with Conan.",
)
@click.option(
    "--keep-source",
    "-ks",
    is_flag=True,
    expose_value=False,
    deprecated="This option is no longer relevant with Conan 2.",
)
@click.option(
    "--keep-build",
    "-kb",
    is_flag=True,
    expose_value=False,
    deprecated="This option is no longer relevant with Conan 2.",
)
@click.option(
    "--conan-login",
    "-cl",
    is_flag=True,
    expose_value=False,
    deprecated="This option is no longer relevant as authentication is now handled via buildx secrets.",
)
@click.option(
    "--build-missing",
    "-bm",
    is_flag=True,
    help="Instruct Conan to build missing binary packages from source.",
)
@click.option(
    "--conan-remote",
    "-cr",
    default=constants.CONAN_REMOTE_AUTO,
    show_default=True,
    help=f'Conan remote policy. "{constants.CONAN_REMOTE_AUTO}": only the local '
    "Conan cache, except on GitHub Actions where only the remote named after the "
    f'package org (aswf or aswftesting) is used; "{constants.CONAN_REMOTE_LOCAL}": '
    "only the local Conan cache; any other value: only that named remote.",
)
@click.option(
    "--target-to",
    "-tt",
    multiple=True,
    help="PACKAGE builds only: build this package and everything in the group it "
    "transitively requires. Can be specified multiple times.",
)
@click.option(
    "--target-from",
    "-tf",
    multiple=True,
    help="PACKAGE builds only: build this package and everything in the group that "
    "transitively requires it. Can be specified multiple times.",
)
@click.option(
    "--force-rebuild",
    "-fr",
    is_flag=True,
    help="PACKAGE builds: rebuild every selected package even if Conan considers its "
    "binary up to date (e.g. after a system library change). IMAGE builds: rebuild "
    "every step of the selected images instead of reusing cached layers, pulling "
    "their external base image (e.g. nvidia/cuda) again; the Conan and download "
    "caches are kept. The time of the rebuild is recorded in the images' "
    "io.aswf.docker.rebuild-generation label, so later builds reuse its layers.",
)
@click.option(
    "--force-reinstall-packages",
    is_flag=True,
    help="IMAGE builds only: reinstall the Conan packages of the selected images. "
    "Without it, they're reinstalled only when the packages of the image's release "
    "in the local Conan cache changed since the image was last built.",
)
@click.option(
    "--docker-org",
    "-do",
    default="",
    help="The Docker organization (and Conan user/remote) to build for, instead of "
    "the one derived from the repository URI and branch.",
)
@click.option(
    "--conan-verbosity",
    type=click.Choice(
        (buildlog.CONAN_VERBOSITY_AUTO, *buildlog.CONAN_VERBOSITY_LEVELS),
        case_sensitive=True,
    ),
    default=buildlog.CONAN_VERBOSITY_AUTO,
    show_default=True,
    help="PACKAGE builds only: Conan's output level (-v) for conan create/upload. "
    f'"{buildlog.CONAN_VERBOSITY_AUTO}": "notice" on GitHub Actions (then the Conan '
    'profile is logged once per year instead of by every package build), "status" '
    "(Conan's default) elsewhere. Compiler and build system output shows at every "
    'level but "quiet".',
)
@click.option(
    "--timings-file",
    type=click.Path(dir_okay=False, writable=True),
    default=None,
    help="PACKAGE builds only: also write each package build's start and end "
    "time, duration and result, and the build machine's hardware, to this JSON file.",
)
@pass_build_info
def build(
    build_info,
    ci_image_type,
    group,
    version,
    full_name,
    target,
    push,
    dry_run,
    progress,
    build_missing,
    conan_remote,
    target_to,
    target_from,
    force_rebuild,
    force_reinstall_packages,
    docker_org,
    conan_verbosity,
    timings_file,
):
    """Builds a Conan package or ci-image Docker image.

    Conan packages are built in dependency order, skipping packages whose
    binary is already up to date unless --force-rebuild is given.
    """
    if docker_org:
        build_info.set_org(docker_org)
    if push == "YES":
        pushb = True
    elif push == "AUTO":
        pushb = utils.get_docker_push(build_info.repo_uri, build_info.source_branch)
    else:
        pushb = False

    is_package = ci_image_type == constants.ImageType.PACKAGE.name
    if (target_to or target_from) and not is_package and not full_name:
        raise click.BadOptionUsage(
            "--target-to/--target-from",
            "--target-to/--target-from require --ci-image-type PACKAGE",
        )
    if is_package and not group and (target or target_to or target_from):
        # Infer the group(s) from every named package, not just the first.
        idx = index.Index()
        try:
            group = sorted(
                {
                    idx.get_group_from_image(constants.ImageType.PACKAGE, t)
                    for t in (*target, *target_to, *target_from)
                }
            )
        except RuntimeError as e:
            raise click.BadOptionUsage("--target-to/--target-from", e.args[0])

    group_info = get_group_info(
        build_info, ci_image_type, group, version, full_name, target
    )
    if pushb and not utils.on_github_actions():
        raise click.BadOptionUsage(
            "--push",
            "Conan packages and Docker images can only be uploaded to Artifactory "
            "and Docker Hub from GitHub Actions.",
        )
    is_image = group_info.type == constants.ImageType.IMAGE
    if force_reinstall_packages and not is_image:
        raise click.BadOptionUsage(
            "--force-reinstall-packages",
            "--force-reinstall-packages requires --ci-image-type IMAGE",
        )
    selection = None
    if group_info.type == constants.ImageType.PACKAGE:
        # Package builds compute the build order over the whole group, so the
        # targets narrow what gets built rather than which members exist.
        selection = builder.PackageSelection(
            targets=group_info.targets,
            targets_to=target_to,
            targets_from=target_from,
            force=force_rebuild,
        )
        group_info = groupinfo.GroupInfo(
            type_=group_info.type,
            names=group_info.names,
            versions=group_info.versions,
            targets=[],
        )
    elif target_to or target_from:
        raise click.BadOptionUsage(
            "--target-to/--target-from",
            "--target-to/--target-from require --ci-image-type PACKAGE",
        )

    b = builder.Builder(
        build_info=build_info,
        group_info=group_info,
        push=pushb,
        conan_remote=conan_remote,
        conan_verbosity=conan_verbosity,
        timings_file=timings_file,
        rebuild_images=force_rebuild and is_image,
        reinstall_packages=force_reinstall_packages,
    )
    try:
        b.build(
            dry_run=dry_run,
            progress=progress,
            build_missing=build_missing,
            selection=selection,
        )
    except buildorder.BuildOrderError as e:
        raise click.ClickException(str(e))


@cli.command(deprecated="No longer relevant since all packages are built with Conan.")
@click.option("--from", "-f", "from_org", default="aswftesting")
@click.option("--to", "-t", "to_org", default="aswf")
@click.option(
    "--package",
    "-p",
    help="Optional package name to migrate (all packages are migrated by default)",
)
@click.option(
    "--version",
    "-v",
    help="Version of the package to migrate (all versions are migrated by default)",
)
@click.option("--dry-run", "-d", is_flag=True)
def migrate(**_kwargs):
    pass


@cli.command()
@pass_build_info
def getdockerorg(build_info):
    """Prints the current Docker Hub organization to use according to the current repo uri and branch name"""
    click.echo(
        utils.get_docker_org(build_info.repo_uri, build_info.source_branch), nl=False
    )


@cli.command()
@pass_build_info
def getdockerpush(build_info):
    """Prints if the images should be pushed according to the current repo uri and branch name"""
    click.echo(
        (
            "true"
            if utils.get_docker_push(build_info.repo_uri, build_info.source_branch)
            else "false"
        ),
        nl=False,
    )


@cli.command(deprecated="No longer relevant since all packages are built with Conan.")
@click.option(
    "--docker-org",
    "-d",
    default="aswf",
    help="Docker organization",
)
@click.option(
    "--package",
    "-p",
    help="Package name to download",
)
@click.option(
    "--version",
    "-v",
    help="Package version to download",
)
@pass_build_info
def download(*_args, **_kwargs):
    pass


@cli.command()
def packages():
    """Lists all known CI packages in this format: PACKAGEGROUP/ci-package-PACKAGE:VERSION,
    one line for each VFX Platform year (or year and clang version) a package is built for.
    """
    for group, pkgs in index.Index().groups[constants.ImageType.PACKAGE].items():
        for package in pkgs:
            image_name = utils.get_image_name(constants.ImageType.PACKAGE, package)
            for version in index.Index().iter_versions(
                constants.ImageType.PACKAGE, package
            ):
                click.echo(f"{group}/{image_name}:{version}")


@cli.command()
def images():
    """Lists all known CI images in this format: IMAGEGROUP/ci-IMAGE:VERSION"""
    for group, imgs in index.Index().groups[constants.ImageType.IMAGE].items():
        for image in imgs:
            image_name = utils.get_image_name(constants.ImageType.IMAGE, image)
            for version in index.Index().iter_versions(
                constants.ImageType.IMAGE, image
            ):
                click.echo(f"{group}/{image_name}:{version}")


@cli.command()
@click.option(
    "--settings-path",
    "-p",
    default="~/.aswfdocker",
    help="User settings file path.",
)
@click.option(
    "--github-access-token",
    "-g",
    required=True,
    help="GitHub access token generated from https://github.com/settings/tokens",
)
def settings(settings_path, github_access_token):
    """Sets user settings"""
    if not github_access_token.strip():
        raise click.BadParameter(
            "must not be empty", param_hint="'--github-access-token' / '-g'"
        )
    # Not loaded: the token is replaced anyway, and saving it is how a file
    # with too open permissions gets fixed.
    s = aswf_settings.Settings(settings_path=settings_path, load=False)
    s.github_access_token = github_access_token
    s.save()


@cli.command()
@click.pass_context
@click.option(
    "--image-name", "-n", default="all", help='Image name to generate. E.g. "base"'
)
@click.option(
    "--check", "-c", is_flag=True, help="Checks that the current files are up to date."
)
@click.option("--verbose", "-v", is_flag=True, help="Enables verbose mode.")
def dockergen(context, image_name, check, verbose):
    """Generates a Docker file and readme from image data and template"""
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    if image_name == "all":
        imgs = []
        for gimages in index.Index().groups[constants.ImageType.IMAGE].values():
            imgs.extend(gimages)
    else:
        imgs = [image_name]
    if check:
        for image in imgs:
            path, ok = aswf_dockergen.DockerGen(image).check_dockerfile()
            if not ok:
                click.secho(f"{path} is not up to date!", fg="red")
                context.exit(1)
            else:
                click.secho(f"{path} is up to date", fg="green")
            path, ok = aswf_dockergen.DockerGen(image).check_readme()
            if not ok:
                click.secho(f"{path} is not up to date!", fg="red")
                context.exit(1)
            else:
                click.secho(f"{path} is up to date", fg="green")
        for version_key in aswf_dockergen.conan_profile_version_keys(index.Index()):
            path, ok = aswf_dockergen.ConanProfileGen(version_key).check()
            if not ok:
                click.secho(f"{path} is not up to date!", fg="red")
                context.exit(1)
            else:
                click.secho(f"{path} is up to date", fg="green")
    else:
        for image in imgs:
            path = aswf_dockergen.DockerGen(image).generate_dockerfile()
            click.echo(f"Generated {path}")
            path = aswf_dockergen.DockerGen(image).generate_readme()
            click.echo(f"Generated {path}")
        for version_key in aswf_dockergen.conan_profile_version_keys(index.Index()):
            path = aswf_dockergen.ConanProfileGen(version_key).generate()
            click.echo(f"Generated {path}")


@cli.command()
@common_image_options
@click.option(
    "--username",
    "-u",
    help="Docker Hub username.",
)
@click.option(
    "--password",
    "-p",
    envvar="DOCKERHUB_PASSWORD",
    help="Docker Hub password (default: the DOCKERHUB_PASSWORD environment variable).",
)
@click.option(
    "--docker-org",
    "-do",
    default="",
    help="The Docker organization to push the descriptions to, instead of the "
    "one derived from the repository URI and branch.",
)
@pass_build_info
def pushoverview(
    build_info,
    ci_image_type,
    group,
    version,
    full_name,
    target,
    username,
    password,
    docker_org,
):
    """Pushes the Docker Image README file to Docker Hub"""
    if docker_org:
        build_info.set_org(docker_org)
    group_info = get_group_info(
        build_info, ci_image_type, group, version, full_name, target
    )
    if group_info.type == constants.ImageType.PACKAGE:
        click.echo("Package readme do not exist yet.")
        return
    if not utils.on_github_actions():
        raise click.UsageError(
            "Docker Hub descriptions can only be updated from GitHub Actions."
        )
    token = utils.get_dockerhub_token(username, password)
    for image, _ in group_info.iter_images_versions():
        dg = aswf_dockergen.DockerGen(image.replace("ci-", ""))
        if dg.push_overview(build_info.docker_org, token):
            click.secho(
                f"Successfully pushed description to image {build_info.docker_org}/{image}",
                fg="green",
            )
        else:
            click.secho(
                f"Failed to push description to image {build_info.docker_org}/{image}",
                fg="red",
            )
            click.get_current_context().exit(1)


def _echo_merge_result(result, preview=False):
    """Shows how merging a recipe went or, as a preview, how it would go."""
    if result.skipped_reason:
        click.secho(f"{result.recipe}: skipped ({result.skipped_reason})", fg="yellow")
        return
    if result.conflicts:
        outcome = "merge would have conflicts" if preview else "conflicts"
        click.secho(f"{result.recipe}: {outcome}", fg="red")
        for c in result.conflicts:
            click.echo(f"  {c.path}: {c.reason}")
    else:
        outcome = "merge would be clean" if preview else "clean merge"
        click.secho(f"{result.recipe}: {outcome}", fg="green")
    for action, paths in (
        (("would add" if preview else "added"), result.added),
        (("would remove" if preview else "removed"), result.removed),
        (("would merge" if preview else "merged"), result.merged),
    ):
        for path in paths:
            click.echo(f"  {action}: {path}")
    for folder in result.removed_folders:
        click.secho(
            f"  WARNING: upstream removed the {folder} folder this recipe tracks",
            fg="yellow",
        )
    for local_only in result.local_only:
        unused = " (not used by conandata.yml)" if local_only.used is False else ""
        click.echo(f"  not in upstream: {local_only.path}{unused}")
    for path in result.missing_patches:
        click.secho(
            f"  WARNING: conandata.yml uses {path}, which doesn't exist", fg="yellow"
        )
    for dropped in result.dropped_versions:
        click.secho(
            f"  WARNING: upstream dropped {dropped.version}, still used by"
            f" {', '.join(dropped.used_by)}: keep it in conandata.yml,"
            " along with any files it needs (e.g. patches)",
            fg="yellow",
        )
    if result.uncommitted:
        click.secho(
            "  WARNING: uncommitted changes, --merge will need --force", fg="yellow"
        )


def _preview_conandiff_merge(build_info, group, target, branch):
    preview = conandiff_mod.run_conanmerge_preview(
        build_info.repo_root, groups=group, targets=target, branch=branch
    )
    if not preview.diffs:
        click.secho("No upstream changes found for the selected recipes.", fg="green")
    for file_diff in preview.diffs:
        click.secho(
            f"\n{file_diff.recipe}: {file_diff.path} ({file_diff.status})",
            fg="yellow",
        )
        if file_diff.diff:
            click.echo(file_diff.diff)
    for result in preview.results:
        _echo_merge_result(result, preview=True)


def _update_conandiff_manifest(build_info, group, target, branch, merge_report):
    updated = conandiff_mod.run_update_manifest(
        build_info.repo_root,
        groups=group,
        targets=target,
        branch=branch,
        merge_report=merge_report,
    )
    for name in updated:
        click.secho(f"{name}: manifest sha updated", fg="green")
    for result in merge_report.results if merge_report else []:
        if result.skipped_reason:
            click.secho(
                f"{result.recipe}: manifest sha NOT updated, recipe not merged",
                fg="yellow",
            )
        elif result.conflicts:
            click.secho(
                f"{result.recipe}: resolve the merge conflicts before committing",
                fg="yellow",
            )


@cli.command()
@click.option(
    "--group",
    "-g",
    required=False,
    multiple=True,
    help='The name of the group of recipes to check, e.g. "common",'
    " can be specified multiple times.",
)
@click.option(
    "--target",
    "-tg",
    required=False,
    multiple=True,
    help='An optional recipe name to check, e.g. "usd", can be specified multiple times.',
)
@click.option(
    "--branch",
    default=constants.CCI_DEFAULT_BRANCH,
    help=f"GitHub branch to check against (default: {constants.CCI_DEFAULT_BRANCH})",
)
@click.option(
    "--merge",
    "do_merge",
    is_flag=True,
    default=False,
    help="Attempt a 3-way merge of upstream changes into locally-modified recipe files.",
)
@click.option(
    "--update-manifest/--no-update-manifest",
    "update_manifest",
    default=None,
    help="Record the upstream SHA in the manifest for the selected recipes: the"
    " latest one, or with --merge (where it's the default) the one merged from,"
    " even when the merge has conflicts to resolve.",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="With --merge, proceed even if the recipe directory has uncommitted changes.",
)
@click.option(
    "--dry-run",
    "-d",
    is_flag=True,
    default=False,
    help="With --merge, print the upstream file diff (tracked SHA vs current "
    "upstream) and whether it would merge cleanly, without merging.",
)
@pass_build_info
def conandiff(
    build_info,
    group,
    target,
    branch,
    do_merge,
    update_manifest,
    force,
    dry_run,
):
    """Check for outdated vendored Conan recipes against Conan Center Index."""
    if dry_run and update_manifest:  # explicit --update-manifest only
        raise click.UsageError(
            "--dry-run and --update-manifest can't be used together: a dry run"
            " doesn't merge anything to record in the manifest"
        )
    if do_merge and dry_run:
        _preview_conandiff_merge(build_info, group, target, branch)
        return

    # --merge records what it merged in the manifest unless told not to, so
    # it can't be forgotten after resolving conflicts
    if do_merge and update_manifest is None:
        update_manifest = True
    merge_report = None
    if do_merge:
        merge_report = conandiff_mod.run_conanmerge(
            build_info.repo_root,
            groups=group,
            targets=target,
            branch=branch,
            force=force,
        )
        for result in merge_report.results:
            _echo_merge_result(result)

    if update_manifest:
        _update_conandiff_manifest(build_info, group, target, branch, merge_report)

    if do_merge or update_manifest:
        return

    report = conandiff_mod.run_conandiff(
        build_info.repo_root, groups=group, targets=target, branch=branch
    )
    found_outdated = False
    for outdated in report.outdated:
        found_outdated = True
        click.secho("\nFound outdated recipe:", fg="yellow")
        click.echo(f"  Recipe: {outdated.recipe}")
        click.echo(f"  Folder: {outdated.folder}")
        click.echo(f"  Current SHA: {outdated.tracked_sha}")
        click.echo(f"  Found {len(outdated.newer_commits)} newer commits:")
        for commit in outdated.newer_commits:
            click.echo(f"    Commit: {commit.sha}")
            click.echo(
                f"    Diff URL: https://github.com/{constants.CCI_GITHUB_ORG}/"
                f"{constants.CCI_GITHUB_REPO_NAME}/commit/{commit.sha}"
            )
            click.echo(f"    Timestamp: {commit.commit.author.date}")
            if "\n" in commit.commit.message:
                click.echo("    Message:")
                for line in commit.commit.message.split("\n"):
                    click.echo(f"      {line}")
            else:
                click.echo(f"    Message: {commit.commit.message}")
            click.echo()
        click.echo()
    for removed in report.removed:
        found_outdated = True
        click.secho(
            f"Removed upstream: {removed.recipe}/{removed.folder} ({removed.reason})",
            fg="red",
        )
    for error in report.errors:
        click.secho(
            f"Error checking {error.recipe}/{error.folder}: {error.message}", fg="red"
        )

    if not found_outdated:
        click.secho("\nAll recipes are up to date!", fg="green")


# The release commands, in their own module (cli/release.py)
cli.add_command(release_commands.release)
cli.add_command(release_commands.publishreleases)
cli.add_command(release_commands.exportsboms)
