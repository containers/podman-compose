# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path() -> str:
    return os.path.join(test_path(), "ps_services", "docker-compose.yml")


class TestPsServices(unittest.TestCase, RunSubprocessMixin):
    def ps(self, *args: str) -> list[str]:
        out, _ = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path(),
            "ps",
            *args,
        ])
        return out.decode().splitlines()

    def test_ps_services(self) -> None:
        compose = [podman_compose_path(), "-f", compose_yaml_path()]
        try:
            self.run_subprocess_assert_returncode([*compose, "up", "-d"])

            lines = self.ps("web")
            self.assertEqual(sum("ps_services_web_1" in line for line in lines), 1)
            self.assertFalse(any("ps_services_db_1" in line for line in lines))

            lines = self.ps("web", "db")
            self.assertTrue(any("ps_services_web_1" in line for line in lines))
            self.assertTrue(any("ps_services_db_1" in line for line in lines))

            # like docker compose, --services skips services whose containers have exited
            self.assertEqual(self.ps("--services"), ["db", "web"])
            self.assertTrue(any("ps_services_stopped_1" in line for line in self.ps()))
            self.assertEqual(self.ps("--services", "web"), ["web"])

            self.assertEqual(self.ps("--services", "--format", "json"), ["db", "web"])

            all_ids = self.ps("-q")
            self.assertEqual(len(all_ids), 3)
            self.assertEqual(self.ps("--services", "-q"), all_ids)

            web_ids = self.ps("-q", "web")
            self.assertEqual(len(web_ids), 1)
            self.assertEqual(
                self.ps("--format", "{{.ID}} {{.Names}}", "web"),
                [f"{web_ids[0]} ps_services_web_1"],
            )

            out, err, returncode = self.run_subprocess([*compose, "ps", "missing"])
            self.assertEqual(returncode, 1)
            self.assertEqual(out, b"")
            self.assertEqual(err.decode().strip(), "WARNING:__main__:missing services [missing]")
        finally:
            self.run_subprocess_assert_returncode([*compose, "down", "-t", "0"])

    def test_ps_scaled_service(self) -> None:
        compose = [podman_compose_path(), "-f", compose_yaml_path()]
        try:
            self.run_subprocess_assert_returncode([*compose, "up", "-d", "--scale", "web=3"])

            lines = self.ps("web")
            self.assertEqual(len(lines), 4)  # header + 3 replicas
            self.assertEqual(len(self.ps("db")), 2)  # header + 1 container
        finally:
            self.run_subprocess_assert_returncode([*compose, "down", "-t", "0"])
            # down only knows about the first replica
            self.run_subprocess_assert_returncode([
                "podman",
                "rm",
                "-f",
                "ps_services_web_2",
                "ps_services_web_3",
            ])
