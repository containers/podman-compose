# SPDX-License-Identifier: GPL-2.0


import os
import unittest
from unittest import mock

from parameterized import parameterized

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


class TestLogs(unittest.TestCase, RunSubprocessMixin):
    @parameterized.expand([
        (
            "all_services_no_flag",
            [],
            [
                b'',
                b'\x1b[1;32m[test1_1]|\x1b[0m \x1b[37mtest1\x1b[0m',
                b'\x1b[1;33m[test2_1]|\x1b[0m \x1b[37mtest2\x1b[0m',
                b'\x1b[1;34m[test3_1]|\x1b[0m \x1b[37mtest3\x1b[0m',
                b'\x1b[1;35m[custom_name]|\x1b[0m \x1b[37mtest4\x1b[0m',
            ],
        ),
        (
            "all_services_flag_no_color",
            ["--no-color"],
            [
                b'',
                b'\x1b[0m[custom_name]|\x1b[0m test4',
                b'\x1b[0m[test1_1]|\x1b[0m test1',
                b'\x1b[0m[test2_1]|\x1b[0m test2',
                b'\x1b[0m[test3_1]|\x1b[0m test3',
            ],
        ),
        (
            "all_services_flag_no_log_prefix",
            ["--no-log-prefix"],
            [
                b'',
                b'\x1b[37mtest1\x1b[0m',
                b'\x1b[37mtest2\x1b[0m',
                b'\x1b[37mtest3\x1b[0m',
                b'\x1b[37mtest4\x1b[0m',
            ],
        ),
        (
            "all_services_flag_no_color_no_log_prefix",
            ["--no-color", "--no-log-prefix"],
            [b'', b'test1', b'test2', b'test3', b'test4'],
        ),
        (
            "one_service_no_flag",
            ["test1"],
            [b'', b'\x1b[1;32m[test1_1]|\x1b[0m \x1b[37mtest1\x1b[0m'],
        ),
        (
            "one_service_flag_no_color",
            ["test1", "--no-color"],
            [b'', b'\x1b[0m[test1_1]|\x1b[0m test1'],
        ),
        (
            "one_service_flag_no_log_prefix",
            ["test1", "--no-log-prefix"],
            [b'', b'\x1b[37mtest1\x1b[0m'],
        ),
        (
            "one_service_flag_no_color_no_log_prefix",
            ["test1", "--no-color", "--no-log-prefix"],
            [b'', b'test1'],
        ),
        (
            "two_services_no_flag",
            ["test2", "test3"],
            [
                b'',
                b'\x1b[1;33m[test2_1]|\x1b[0m \x1b[37mtest2\x1b[0m',
                b'\x1b[1;34m[test3_1]|\x1b[0m \x1b[37mtest3\x1b[0m',
            ],
        ),
        (
            "two_services_flag_no_color",
            ["test2", "test3", "--no-color"],
            [b'', b'\x1b[0m[test2_1]|\x1b[0m test2', b'\x1b[0m[test3_1]|\x1b[0m test3'],
        ),
        (
            "two_services_flag_no_log_prefix",
            ["test2", "test3", "--no-log-prefix"],
            [b'', b'\x1b[37mtest2\x1b[0m', b'\x1b[37mtest3\x1b[0m'],
        ),
        (
            "two_services_flag_no_color_no_log_prefix",
            ["test2", "test3", "--no-color", "--no-log-prefix"],
            [b'', b'test2', b'test3'],
        ),
        (
            "custom_container_name",
            ["test2", "test4"],
            [
                b'',
                b'\x1b[1;33m[test2_1]|\x1b[0m \x1b[37mtest2\x1b[0m',
                b'\x1b[1;35m[custom_name]|\x1b[0m \x1b[37mtest4\x1b[0m',
            ],
        ),
    ])
    def test_logs(
        self, test_name: str, additional_args: list[str], expected_log: list[bytes]
    ) -> None:
        compose_path = os.path.join(test_path(), "logs/docker-compose.yml")

        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "up",
                "-d",
            ])
            command_args = [
                podman_compose_path(),
                "--ansi",
                "always",
                "-f",
                compose_path,
                "logs",
            ]
            command_args.extend(additional_args)
            out, _ = self.run_subprocess_assert_returncode(command_args)
            lines = out.split(b'\n')
            lines.sort()
            self.assertEqual(lines, expected_log)
        finally:
            out, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
            ])

    @parameterized.expand([
        ("ansi_never", ["--ansi", "never"]),
        ("no_ansi", ["--no-ansi"]),
        ("ansi_auto_not_terminal", ["--ansi", "auto"]),
        ("default_not_terminal", []),
    ])
    def test_logs_without_ansi(self, test_name: str, global_args: list[str]) -> None:
        compose_path = os.path.join(test_path(), "logs/docker-compose.yml")

        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "up",
                "-d",
            ])
            out, _ = self.run_subprocess_assert_returncode(
                [
                    podman_compose_path(),
                    *global_args,
                    "-f",
                    compose_path,
                    "logs",
                ],
                env={"COMPOSE_ANSI": ""},
            )
            lines = out.split(b'\n')
            lines.sort()
            self.assertEqual(
                lines,
                [
                    b'',
                    b'[custom_name]| test4',
                    b'[test1_1]| test1',
                    b'[test2_1]| test2',
                    b'[test3_1]| test3',
                ],
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
            ])

    def test_logs_compose_ansi_from_env_file(self) -> None:
        compose_path = os.path.join(test_path(), "logs/docker-compose.yml")
        env_file = os.path.join(test_path(), "logs/ansi_always.env")

        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "up",
                "-d",
            ])
            with mock.patch.dict(os.environ):
                os.environ.pop("COMPOSE_ANSI", None)
                out, _ = self.run_subprocess_assert_returncode([
                    podman_compose_path(),
                    "--env-file",
                    env_file,
                    "-f",
                    compose_path,
                    "logs",
                    "test1",
                ])
            self.assertEqual(
                out.split(b'\n'),
                [b'\x1b[1;32m[test1_1]|\x1b[0m \x1b[37mtest1\x1b[0m', b''],
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
            ])

    def test_up_ansi_never(self) -> None:
        compose_path = os.path.join(test_path(), "logs/docker-compose.yml")

        try:
            out, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "--ansi",
                "never",
                "-f",
                compose_path,
                "up",
                "test1",
            ])

            lines = [
                line
                for line in out.decode().splitlines()
                if not (len(line) == 64 and all(c in "0123456789abcdef" for c in line))
            ]
            self.assertEqual(lines, ["[test1] | test1"])
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
            ])

    def test_up_no_attach_suppresses_selected_service_output(self) -> None:
        compose_path = os.path.join(test_path(), "logs/docker-compose.yml")

        try:
            out, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "--ansi",
                "always",
                "-f",
                compose_path,
                "up",
                "--no-attach",
                "test2",
            ])

            lines = [
                line
                for line in out.decode().splitlines()
                if not (len(line) == 64 and all(c in "0123456789abcdef" for c in line))
            ]
            lines.sort()
            self.assertEqual(
                lines,
                [
                    "\x1b[1;32m[test1] |\x1b[0m test1",
                    "\x1b[1;34m[test3] |\x1b[0m test3",
                    "\x1b[1;35m[test4] |\x1b[0m test4",
                ],
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
            ])
