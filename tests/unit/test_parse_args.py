# SPDX-License-Identifier: GPL-2.0

import os
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import PodmanCompose
from podman_compose import PodmanComposeError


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

    @parameterized.expand([
        ("default_terminal", [], True, "always"),
        ("default_not_terminal", [], False, "never"),
        ("auto_terminal", ["--ansi", "auto"], True, "always"),
        ("auto_not_terminal", ["--ansi", "auto"], False, "never"),
        ("never_terminal", ["--ansi", "never"], True, "never"),
        ("always_not_terminal", ["--ansi", "always"], False, "always"),
    ])
    def test_ansi(self, _: str, argv: list[str], is_terminal: bool, expected: str) -> None:
        compose = PodmanCompose()
        with mock.patch("sys.stdout.isatty", return_value=is_terminal):
            args = compose._parse_args(argv + ["--version"])  # pylint: disable=protected-access
        self.assertEqual(args.ansi, expected)

    def test_ansi_default_without_stdout(self) -> None:
        compose = PodmanCompose()
        with mock.patch.dict(os.environ, {"COMPOSE_ANSI": ""}):
            with mock.patch("sys.stdout", None):
                args = compose._parse_args(["--version"])  # pylint: disable=protected-access
        self.assertEqual(args.ansi, "never")

    @parameterized.expand([
        ("no_ansi", ["--no-ansi"]),
        ("no_ansi_with_ansi_auto", ["--no-ansi", "--ansi", "auto"]),
    ])
    def test_no_ansi(self, _: str, argv: list[str]) -> None:
        compose = PodmanCompose()
        with mock.patch("sys.stdout.isatty", return_value=True):
            with self.assertLogs("podman_compose", level="WARNING") as logs:
                args = compose._parse_args(argv + ["--version"])  # pylint: disable=protected-access
        self.assertEqual(args.ansi, "never")
        self.assertEqual(
            logs.output,
            [
                "WARNING:podman_compose:option '--no-ansi' is DEPRECATED ! "
                "Please use '--ansi' instead."
            ],
        )

    @parameterized.expand([
        ("never", "never"),
        ("always", "always"),
    ])
    def test_ansi_and_no_ansi_conflict(self, _: str, ansi: str) -> None:
        compose = PodmanCompose()
        with self.assertRaises(PodmanComposeError) as cm:
            compose._parse_args(  # pylint: disable=protected-access
                ["--ansi", ansi, "--no-ansi", "--version"]
            )
        self.assertEqual(
            str(cm.exception),
            'cannot specify DEPRECATED "--no-ansi" and "--ansi". Please use only "--ansi"',
        )

    def test_ansi_invalid_value(self) -> None:
        compose = PodmanCompose()
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            compose._parse_args(["--ansi", "bogus", "--version"])  # pylint: disable=protected-access
