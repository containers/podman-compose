# SPDX-License-Identifier: GPL-2.0

import os
import shlex
import subprocess
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path() -> str:
    """Returns the path to the compose file used for this test module"""
    base_path = os.path.join(test_path(), "run_tty")
    return os.path.join(base_path, "docker-compose.yml")


def is_util_linux_script_available() -> bool:
    try:
        return (
            subprocess.run(
                ["script", "--version"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            ).returncode
            == 0
        )
    except FileNotFoundError:
        return False


class TestComposeRunTty(unittest.TestCase, RunSubprocessMixin):
    def setUp(self) -> None:
        self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path(),
            "build",
        ])

    def tearDown(self) -> None:
        self.run_subprocess([
            podman_compose_path(),
            "-f",
            compose_yaml_path(),
            "down",
            "-t",
            "0",
        ])

    def test_run_autodetected_no_tty(self) -> None:
        self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path(),
                "run",
                "--rm",
                "web1",
                "tty",
                "-s",
            ],
            expected_returncode=1,  # exit code 1 == no tty
        )

    def test_run_detach_with_rm(self) -> None:
        self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path(),
            "run",
            "-d",
            "--rm",
            "web1",
            "true",
        ])

    def test_run_with_script_tty(self) -> None:
        if not is_util_linux_script_available():
            self.skipTest("util-linux 'script' command is not available")

        cases = [
            ([], 0),
            (["--no-tty"], 1),
            (["-T"], 1),
            (["--tty"], 0),
            (["-t"], 0),
        ]
        for extra_flags, expected_rc in cases:
            with self.subTest(extra_flags=extra_flags):
                cmd = [
                    podman_compose_path(),
                    "-f",
                    compose_yaml_path(),
                    "run",
                    "--rm",
                    *extra_flags,
                    "web1",
                    "tty",
                    "-s",
                ]
                self.run_subprocess_assert_returncode(
                    [
                        "script",
                        "--return",
                        "--quiet",
                        "--log-out",
                        "/dev/null",
                        "--command",
                        shlex.join(cmd),
                    ],
                    expected_returncode=expected_rc,
                )
