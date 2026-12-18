# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Build log markers, runner hardware and package build timings.

Lines aswfdocker adds to a build log start with MARKER, so they stand out
from the container output and are easy to grep for: no ANSI colors, which
get mangled by some log viewers. On GitHub Actions each package build is
also folded into its own "::group::", whose title is its start banner.
"""

import contextlib
import dataclasses
import datetime
import json
import os
import shutil
import sys
import typing

from aswfdocker import utils

MARKER = ">>>>"

# Conan's -v levels, from least to most verbose.
CONAN_VERBOSITY_LEVELS = (
    "quiet",
    "error",
    "warning",
    "notice",
    "status",
    "verbose",
    "debug",
    "trace",
)
CONAN_VERBOSITY_AUTO = "auto"


def resolve_conan_verbosity(verbosity: str) -> str:
    """The Conan verbosity to build packages with: "auto" is "notice" on
    GitHub Actions, where the live log view stops following a step after
    some 20k lines (Conan's profile dumps and command echoes at "status"
    reach that before the first real build), and Conan's default "status"
    elsewhere. Compiler and build system output shows at every level but
    "quiet"."""
    if verbosity == CONAN_VERBOSITY_AUTO:
        return "notice" if utils.on_github_actions() else "status"
    return verbosity


def conan_prints_profile(verbosity: str) -> bool:
    """Whether `conan create` prints its input profiles at this verbosity."""
    return CONAN_VERBOSITY_LEVELS.index(verbosity) >= CONAN_VERBOSITY_LEVELS.index(
        "status"
    )


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def format_time(when: datetime.datetime) -> str:
    return when.strftime("%Y-%m-%d %H:%M:%S UTC")


def format_duration(seconds: float) -> str:
    """H:MM:SS, e.g. "0:03:12"."""
    return str(datetime.timedelta(seconds=round(seconds)))


def emit(text: str) -> None:
    """Prints a marked line, after anything already logged to stderr."""
    sys.stderr.flush()
    print(f"{MARKER} {text}", flush=True)


@contextlib.contextmanager
def section(title: str) -> typing.Iterator[None]:
    """A marked section start line, folded as a group on GitHub Actions
    (groups don't nest)."""
    sys.stderr.flush()
    if utils.on_github_actions():
        print(f"::group::{MARKER} {title}", flush=True)
        try:
            yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            print("::endgroup::", flush=True)
    else:
        print(f"{MARKER} {title}", flush=True)
        yield


def _read_file(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def runner_info() -> typing.Dict[str, typing.Any]:
    """The build machine's hardware: hosted runners of the same label vary
    in CPU generation, so package build times vary by some 30% between
    runs."""
    cpu_model = ""
    for line in _read_file("/proc/cpuinfo").splitlines():
        if line.startswith("model name"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    memory_gib = None
    for line in _read_file("/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            memory_gib = round(int(line.split()[1]) / (1024 * 1024), 1)
            break
    try:
        disk_free_gib: typing.Optional[float] = round(
            shutil.disk_usage("/").free / (1024**3), 1
        )
    except OSError:
        disk_free_gib = None
    return {
        "cpu_model": cpu_model or "unknown CPU",
        "cpus": os.cpu_count(),
        "memory_gib": memory_gib,
        "disk_free_gib": disk_free_gib,
    }


def describe_runner(info: typing.Dict[str, typing.Any]) -> str:
    parts = [f"{info['cpu_model']}, {info['cpus']} CPUs"]
    if info.get("memory_gib") is not None:
        parts.append(f"{info['memory_gib']} GiB memory")
    if info.get("disk_free_gib") is not None:
        parts.append(f"{info['disk_free_gib']} GiB free disk")
    return ", ".join(parts)


@dataclasses.dataclass
class PackageBuild:
    """One package build's timing, for coarse per-package duration buckets."""

    version: str
    package: str
    package_version: str
    level: int
    start: str
    end: str = ""
    seconds: float = 0.0
    result: str = "running"


@dataclasses.dataclass
class BuildTimings:
    """Every package build of one aswfdocker build run."""

    runner: typing.Dict[str, typing.Any]
    builds: typing.List[PackageBuild] = dataclasses.field(default_factory=list)

    def summary_lines(self) -> typing.List[str]:
        built = sum(1 for b in self.builds if b.result == "built")
        failed = sum(1 for b in self.builds if b.result == "failed")
        total = format_duration(sum(b.seconds for b in self.builds))
        lines = [f"Build summary: {built} built, {failed} failed, in {total}"]
        lines.extend(
            f"  {format_duration(b.seconds):>8}  {b.result:<6}  {b.version} "
            f"{b.package}/{b.package_version}"
            for b in self.builds
        )
        return lines

    def write_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dataclasses.asdict(self), f, indent=2)
            f.write("\n")
