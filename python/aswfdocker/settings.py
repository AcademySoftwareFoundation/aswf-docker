# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import os
import stat

import click
import yaml

# The settings file holds a GitHub access token: owner read/write only, as ssh
# requires of private keys.
SETTINGS_FILE_MODE = 0o600


class InsecureSettingsError(click.ClickException):
    """The settings file can be read or written by its group or others."""


class Settings:
    def __init__(self, settings_path="~/.aswfdocker", load=True):
        self.settings_path = os.path.expanduser(settings_path)
        self.github_access_token = ""
        if load:
            self.load()

    def load(self):
        if not os.path.exists(self.settings_path):
            return
        with open(self.settings_path, encoding="utf-8") as f:
            # Checked on the open file, so it's the file being read.
            mode = os.fstat(f.fileno()).st_mode
            if os.name == "posix" and mode & (stat.S_IRWXG | stat.S_IRWXO):
                raise InsecureSettingsError(
                    f"{self.settings_path} holds a GitHub access token but has "
                    f"permissions {stat.filemode(mode)[1:]}: it must not be "
                    f"accessible by its group or others. Run "
                    f"'chmod 600 {self.settings_path}', or save the token "
                    f"again with 'aswfdocker settings'."
                )
            data = yaml.load(f, Loader=yaml.FullLoader) or {}
            self.github_access_token = data.get("github_access_token", "")

    def save(self):
        data = {"github_access_token": self.github_access_token}
        # Created owner-only, so the token is never readable by others, even
        # briefly; an existing file's permissions are tightened before
        # writing.
        fd = os.open(
            self.settings_path,
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
            SETTINGS_FILE_MODE,
        )
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            if os.name == "posix":
                os.fchmod(fd, SETTINGS_FILE_MODE)
            yaml.dump(data, f)
