# SPDX-License-Identifier: GPL-2.0

from __future__ import annotations

import argparse
import os
import tempfile
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import PodmanCompose
from podman_compose import resolve_ansi


class TestResolveAnsi(unittest.TestCase):
    @parameterized.expand([
        ("default_terminal", None, None, True, "always"),
        ("default_not_terminal", None, None, False, "never"),
        ("auto_terminal", "auto", None, True, "always"),
        ("auto_not_terminal", "auto", None, False, "never"),
        ("never_terminal", "never", None, True, "never"),
        ("always_not_terminal", "always", None, False, "always"),
        ("env_never_terminal", None, "never", True, "never"),
        ("env_always_not_terminal", None, "always", False, "always"),
        ("env_auto_not_terminal", None, "auto", False, "never"),
        ("env_empty_terminal", None, "", True, "always"),
        ("flag_overrides_env", "never", "always", True, "never"),
    ])
    def test_resolve_ansi(
        self,
        _: str,
        ansi: str | None,
        compose_ansi: str | None,
        is_terminal: bool,
        expected: str,
    ) -> None:
        with mock.patch("sys.stdout.isatty", return_value=is_terminal):
            self.assertEqual(resolve_ansi(ansi, compose_ansi), expected)

    def test_resolve_ansi_without_stdout(self) -> None:
        with mock.patch("sys.stdout", None):
            self.assertEqual(resolve_ansi(None, None), "never")

    @parameterized.expand([
        ("uppercase", "NEVER"),
        ("unknown", "bogus"),
    ])
    def test_resolve_ansi_invalid_env(self, _: str, value: str) -> None:
        with mock.patch("sys.stdout.isatty", return_value=True):
            with self.assertLogs("podman_compose", level="WARNING") as logs:
                result = resolve_ansi(None, value)
        self.assertEqual(result, "never")
        self.assertEqual(
            logs.output,
            [
                f'WARNING:podman_compose:invalid COMPOSE_ANSI value "{value}", using "never" '
                "(valid values: never, always, auto)"
            ],
        )


class TestComposeAnsiSource(unittest.TestCase):
    @parameterized.expand([
        ("dotenv", "always", None, "always"),
        ("shell_overrides_dotenv", "always", "never", "never"),
        ("not_set", None, None, None),
    ])
    def test_compose_ansi_ignores_run_env(
        self, _: str, dotenv: str | None, shell: str | None, expected: str | None
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            compose_file = os.path.join(tmp_dir, "docker-compose.yaml")
            with open(compose_file, "w", encoding="utf-8") as f:
                f.write("services:\n  app:\n    image: busybox\n")
            if dotenv is not None:
                with open(os.path.join(tmp_dir, ".env"), "w", encoding="utf-8") as f:
                    f.write(f"COMPOSE_ANSI={dotenv}\n")

            compose = PodmanCompose()
            compose.global_args = argparse.Namespace(
                file=[compose_file],
                project_name="test_proj",
                env_file=None,
                profile=[],
                in_pod="false",
                pod_args=None,
                no_normalize=False,
                env=["COMPOSE_ANSI=bogus"],
            )
            with mock.patch.dict(os.environ):
                os.environ.pop("COMPOSE_ANSI", None)
                if shell is not None:
                    os.environ["COMPOSE_ANSI"] = shell
                compose._parse_compose_file()  # pylint: disable=protected-access

        self.assertEqual(compose.compose_ansi, expected)
        self.assertEqual(compose.environ["COMPOSE_ANSI"], "bogus")
