# SPDX-License-Identifier: GPL-2.0

import io
import os
import unittest
from unittest import mock

from podman_compose import PodmanCompose
from podman_compose import podman_compose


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

    def test_tty_default_autodetection(self) -> None:
        cases = [
            (True, True, True),
            (True, False, False),
            (False, True, False),
            (False, False, False),
        ]
        for cmd in ("run", "exec"):
            for stdin_tty, stdout_tty, expected_tty in cases:
                with self.subTest(cmd=cmd, stdin_tty=stdin_tty, stdout_tty=stdout_tty):
                    with mock.patch("sys.stdin.isatty", return_value=stdin_tty):
                        with mock.patch("sys.stdout.isatty", return_value=stdout_tty):
                            args = podman_compose._parse_args(  # pylint: disable=protected-access
                                [cmd, "web"]
                            )
                    self.assertEqual(args.tty, expected_tty)

    def test_tty_explicit_flags(self) -> None:
        for cmd in ("run", "exec"):
            for flag, initial_tty, expected_tty in [
                ("-T", True, False),
                ("--no-tty", True, False),
                ("-t", False, True),
                ("--tty", False, True),
            ]:
                with self.subTest(cmd=cmd, flag=flag):
                    with mock.patch("sys.stdin.isatty", return_value=initial_tty):
                        with mock.patch("sys.stdout.isatty", return_value=initial_tty):
                            args = podman_compose._parse_args(  # pylint: disable=protected-access
                                [cmd, flag, "web"]
                            )
                    self.assertEqual(args.tty, expected_tty)

    def test_tty_flags_mutually_exclusive(self) -> None:
        for cmd in ("run", "exec"):
            for no_tty_flag in ("-T", "--no-tty"):
                for tty_flag in ("-t", "--tty"):
                    with self.subTest(cmd=cmd, no_tty_flag=no_tty_flag, tty_flag=tty_flag):
                        stderr = io.StringIO()
                        with mock.patch("sys.stderr", stderr):
                            with self.assertRaises(SystemExit):
                                podman_compose._parse_args(  # pylint: disable=protected-access
                                    [cmd, no_tty_flag, tty_flag, "web"]
                                )
                        self.assertIn("not allowed with argument", stderr.getvalue())
