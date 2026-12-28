# SPDX-License-Identifier: GPL-2.0

import os
import unittest
from unittest import mock

from podman_compose import PodmanCompose, default_podman_path


class TestDefaultPodmanPath(unittest.TestCase):
    def test_prefers_podman_when_available(self) -> None:
        with mock.patch(
            "podman_compose.shutil.which",
            side_effect=lambda name: f"/usr/bin/{name}",
        ):
            self.assertEqual(default_podman_path(), "podman")

    def test_falls_back_to_podman_remote(self) -> None:
        paths = {"podman": None, "podman-remote": "/usr/bin/podman-remote"}
        with mock.patch("podman_compose.shutil.which", side_effect=paths.get):
            self.assertEqual(default_podman_path(), "/usr/bin/podman-remote")

    def test_defaults_to_podman_when_neither_available(self) -> None:
        with mock.patch("podman_compose.shutil.which", return_value=None):
            self.assertEqual(default_podman_path(), "podman")


class TestParseArgs(unittest.TestCase):
    def test_compose_env_files(self) -> None:
        compose = PodmanCompose()

        with mock.patch.dict(
            os.environ,
            {"COMPOSE_ENV_FILES": ".env.default,.env.override"},
        ):
            args = compose._parse_args(["--version"])  # pylint: disable=protected-access

        self.assertEqual(args.env_file, [".env.default", ".env.override"])

    def test_env_file_flag_overrides_compose_env_files(self) -> None:
        compose = PodmanCompose()

        with mock.patch.dict(
            os.environ,
            {"COMPOSE_ENV_FILES": ".env.default,.env.override"},
        ):
            args = compose._parse_args(  # pylint: disable=protected-access
                ["--env-file", ".env.cli", "--version"]
            )

        self.assertEqual(args.env_file, [".env.cli"])
