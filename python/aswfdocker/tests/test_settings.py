# Copyright (c) Contributors to the aswf-docker Project. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
"""
Tests for user settings
"""

import unittest
import tempfile
import os
import logging
import shutil
import stat

from click.testing import CliRunner

from aswfdocker import settings
from aswfdocker.cli import aswfdocker


class TestSettingsCli(unittest.TestCase):
    def setUp(self):
        self._log_handlers = logging.getLogger("").handlers
        logging.getLogger("").handlers = []

    def tearDown(self):
        logging.getLogger("").handlers = self._log_handlers

    def test_settings_cli(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdirname:
            settings_path = os.path.join(tmpdirname, "tmpsettings.yaml")
            result = runner.invoke(
                aswfdocker.cli,
                [
                    "settings",
                    "--github-access-token",
                    "foobar",
                    "--settings-path",
                    settings_path,
                ],
            )
            self.assertEqual(result.output, "")
            self.assertEqual(result.exit_code, 0)
            s = settings.Settings(settings_path=settings_path)
            self.assertEqual(s.github_access_token, "foobar")
            self.assertEqual(stat.S_IMODE(os.stat(settings_path).st_mode), 0o600)

    def test_settings_cli_missing_token(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdirname:
            settings_path = os.path.join(tmpdirname, "tmpsettings.yaml")
            result = runner.invoke(
                aswfdocker.cli,
                ["settings", "--settings-path", settings_path],
            )
            self.assertNotEqual(result.exit_code, 0)
            self.assertFalse(os.path.exists(settings_path))

    def test_settings_cli_empty_token(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdirname:
            settings_path = os.path.join(tmpdirname, "tmpsettings.yaml")
            result = runner.invoke(
                aswfdocker.cli,
                [
                    "settings",
                    "--github-access-token",
                    "",
                    "--settings-path",
                    settings_path,
                ],
            )
            self.assertNotEqual(result.exit_code, 0)
            self.assertFalse(os.path.exists(settings_path))


@unittest.skipUnless(os.name == "posix", "POSIX file permissions")
class TestSettingsPermissions(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmpdir)
        self.settings_path = os.path.join(tmpdir, "tmpsettings.yaml")

    def _write(self, mode):
        with open(self.settings_path, "w", encoding="utf-8") as f:
            f.write("github_access_token: foobar\n")
        os.chmod(self.settings_path, mode)

    def test_save_creates_owner_only(self):
        old_umask = os.umask(0)
        try:
            s = settings.Settings(settings_path=self.settings_path)
            s.github_access_token = "foobar"
            s.save()
        finally:
            os.umask(old_umask)
        self.assertEqual(stat.S_IMODE(os.stat(self.settings_path).st_mode), 0o600)

    def test_save_tightens_existing_file(self):
        self._write(0o644)
        s = settings.Settings(settings_path=self.settings_path, load=False)
        s.github_access_token = "barfoo"
        s.save()
        self.assertEqual(stat.S_IMODE(os.stat(self.settings_path).st_mode), 0o600)
        s = settings.Settings(settings_path=self.settings_path)
        self.assertEqual(s.github_access_token, "barfoo")

    def test_load_owner_only(self):
        for mode in (0o600, 0o400):
            self._write(mode)
            s = settings.Settings(settings_path=self.settings_path)
            self.assertEqual(s.github_access_token, "foobar")

    def test_load_refuses_group_or_other_access(self):
        for mode in (0o640, 0o620, 0o604, 0o602, 0o644, 0o660, 0o666):
            self._write(mode)
            with self.assertRaises(settings.InsecureSettingsError, msg=oct(mode)):
                settings.Settings(settings_path=self.settings_path)

    def test_load_missing_file(self):
        s = settings.Settings(settings_path=self.settings_path)
        self.assertEqual(s.github_access_token, "")

    def test_settings_cli_fixes_insecure_file(self):
        self._write(0o644)
        result = CliRunner().invoke(
            aswfdocker.cli,
            [
                "settings",
                "--github-access-token",
                "barfoo",
                "--settings-path",
                self.settings_path,
            ],
        )
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(stat.S_IMODE(os.stat(self.settings_path).st_mode), 0o600)
        s = settings.Settings(settings_path=self.settings_path)
        self.assertEqual(s.github_access_token, "barfoo")
