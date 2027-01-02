# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path(name: str) -> str:
    return os.path.join(test_path(), "up_status_output", name)


class TestUpStatusOutput(unittest.TestCase, RunSubprocessMixin):
    def tearDown(self) -> None:
        for name in (
            "docker-compose.yml",
            "docker-compose-missing-image.yml",
            "docker-compose-health.yml",
            "docker-compose-restart-policy.yml",
            "docker-compose-exits.yml",
        ):
            self.run_subprocess([
                podman_compose_path(),
                "-f",
                compose_yaml_path(name),
                "down",
                "-t",
                "0",
            ])

    @staticmethod
    def status_lines(output: bytes) -> list[str]:
        return [line for line in output.decode().splitlines() if line.startswith(" Container ")]

    def test_up_detached_prints_created_and_started(self) -> None:
        out, err = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path("docker-compose.yml"),
            "up",
            "-d",
        ])
        self.assertEqual(
            self.status_lines(err),
            [
                " Container up_status_output_ok_1 Created",
                " Container up_status_output_ok_1 Started",
            ],
        )
        self.assertEqual(self.status_lines(out), [])

    def test_up_detached_prints_error_and_keeps_exit_code(self) -> None:
        _, err = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path("docker-compose-missing-image.yml"),
                "up",
                "-d",
            ],
            expected_returncode=125,
        )
        lines = self.status_lines(err)
        for name, expected in [
            ("up_status_output_ok_1", ["Created", "Started"]),
            ("up_status_output_missing_1", ["Error"]),
        ]:
            self.assertEqual(
                [line.split()[2] for line in lines if line.split()[1] == name], expected
            )

    def test_second_up_detached_prints_running(self) -> None:
        cmd = [podman_compose_path(), "-f", compose_yaml_path("docker-compose.yml"), "up", "-d"]
        self.run_subprocess_assert_returncode(cmd)
        _, err = self.run_subprocess_assert_returncode(cmd)
        self.assertEqual(self.status_lines(err), [" Container up_status_output_ok_1 Running"])

    def test_up_detached_after_no_start_prints_started(self) -> None:
        base = [podman_compose_path(), "-f", compose_yaml_path("docker-compose.yml"), "up"]
        self.run_subprocess_assert_returncode([*base, "--no-start"])
        _, err = self.run_subprocess_assert_returncode([*base, "-d"])
        self.assertEqual(self.status_lines(err), [" Container up_status_output_ok_1 Started"])

    def test_up_detached_with_healthy_dependency_prints_started_for_both(self) -> None:
        _, err = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path("docker-compose-health.yml"),
            "up",
            "-d",
        ])
        lines = self.status_lines(err)
        for name in ("up_status_output_db_1", "up_status_output_app_1"):
            self.assertEqual(
                [line.split()[2] for line in lines if line.split()[1] == name],
                ["Created", "Started"],
            )

    def test_up_detached_force_recreate_prints_started(self) -> None:
        cmd = [podman_compose_path(), "-f", compose_yaml_path("docker-compose.yml"), "up", "-d"]
        self.run_subprocess_assert_returncode(cmd)
        _, err = self.run_subprocess_assert_returncode([*cmd, "--force-recreate"])
        self.assertEqual(
            self.status_lines(err),
            [
                " Container up_status_output_ok_1 Created",
                " Container up_status_output_ok_1 Started",
            ],
        )

    def test_up_detached_crashing_container_with_restart_policy_prints_started(self) -> None:
        _, err = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path("docker-compose-restart-policy.yml"),
            "up",
            "-d",
        ])
        self.assertEqual(
            self.status_lines(err),
            [
                " Container up_status_output_crashing_1 Created",
                " Container up_status_output_crashing_1 Started",
            ],
        )

    def test_up_dry_run_prints_no_status_lines(self) -> None:
        out, err = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "--dry-run",
            "-f",
            compose_yaml_path("docker-compose.yml"),
            "up",
            "-d",
        ])
        self.assertEqual(self.status_lines(out), [])
        self.assertEqual(self.status_lines(err), [])

    def test_up_attached_prints_only_created(self) -> None:
        _, err = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path("docker-compose-exits.yml"),
                "up",
            ],
            timeout=60,
        )
        self.assertEqual(self.status_lines(err), [" Container up_status_output_once_1 Created"])
