# SPDX-License-Identifier: GPL-2.0

import json
import os
import re
import unittest
from typing import Any

from parameterized import parameterized

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path(name: str = "docker-compose") -> str:
    return os.path.join(test_path(), "remove_orphans", f"{name}.yaml")


class TestComposeRemoveOrphans(unittest.TestCase, RunSubprocessMixin):
    def get_containers(self) -> list[dict[str, Any]]:
        out, _ = self.run_subprocess_assert_returncode([
            "podman",
            "ps",
            "-a",
            "--filter",
            "label=io.podman.compose.project=remove_orphans",
            "--format",
            "json",
        ])
        return json.loads(out)

    def get_container_ids(self) -> dict[str, str]:
        return {c["Names"][0]: c["Id"] for c in self.get_containers()}

    @parameterized.expand([
        (
            ["up", "-d", "--force-recreate", "--remove-orphans", "--no-deps", "service1"],
            {"service1", "service2", "service3", "debug"},
            {"service1"},
        ),
        (["up", "-d", "--remove-orphans"], {"service1", "service2", "service3", "debug"}, set()),
        (
            ["down", "-t", "0", "--remove-orphans", "service3"],
            {"service1", "service2", "debug"},
            set(),
        ),
        (["down", "-t", "0", "--remove-orphans"], {"debug"}, set()),
    ])
    def test_remove_orphans(
        self, command_args: list[str], expect_services: set[str], expect_recreated: set[str]
    ) -> None:
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_yaml_path("docker-compose_orphan"),
                "up",
                "-d",
            ])
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_yaml_path(),
                "--profile",
                "debug",
                "up",
                "-d",
            ])
            ids_before = self.get_container_ids()
            self.assertIn("remove_orphans_orphan_1", ids_before)

            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_yaml_path(),
                *command_args,
            ])

            ids_after = self.get_container_ids()
            self.assertEqual(set(ids_after), {f"remove_orphans_{s}_1" for s in expect_services})
            for s in expect_services:
                name = f"remove_orphans_{s}_1"
                if s in expect_recreated:
                    self.assertNotEqual(ids_after[name], ids_before[name])
                else:
                    self.assertEqual(ids_after[name], ids_before[name])
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_yaml_path(),
                "--profile",
                "debug",
                "down",
                "-t",
                "0",
                "--remove-orphans",
            ])

    def test_one_off_containers(self) -> None:
        def compose(*args: str) -> None:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_yaml_path(),
                *args,
            ])

        def one_off_services() -> set[str]:
            return {
                c["Labels"]["io.podman.compose.service"]
                for c in self.get_containers()
                if re.search(r"_tmp\d+$", c["Names"][0])
            }

        try:
            compose("up", "-d")
            compose("run", "-d", "service2")
            compose("run", "-d", "service3")
            self.assertEqual(one_off_services(), {"service2", "service3"})

            compose("up", "-d", "--remove-orphans")
            self.assertEqual(one_off_services(), {"service2", "service3"})

            compose("down", "-t", "0", "--remove-orphans", "service3")
            self.assertEqual(one_off_services(), {"service2"})

            compose("down", "-t", "0", "--remove-orphans")
            self.assertEqual(self.get_container_ids(), {})
        finally:
            compose("down", "-t", "0", "--remove-orphans")
