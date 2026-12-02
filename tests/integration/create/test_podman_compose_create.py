# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path() -> str:
    return os.path.join(test_path(), "create", "docker-compose.yml")


class TestComposeCreate(unittest.TestCase, RunSubprocessMixin):
    def compose(self, *args: str) -> bytes:
        return self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path(),
            *args,
        ])[0]

    def statuses(self) -> bytes:
        return self.compose("ps", "--format", "{{.Names}} {{.State}}")

    def test_create(self) -> None:
        try:
            self.compose("create", "web")
            self.assertEqual(self.statuses(), b"create_db_1 created\ncreate_web_1 created\n")

            ids = self.compose("ps", "--format", "{{.ID}}")
            self.compose("create", "web")
            self.assertEqual(self.compose("ps", "--format", "{{.ID}}"), ids)

            self.compose("start", "web")
            self.assertEqual(self.statuses(), b"create_db_1 running\ncreate_web_1 running\n")

            self.compose("create", "--force-recreate", "web")
            self.assertEqual(self.statuses(), b"create_db_1 running\ncreate_web_1 created\n")
        finally:
            self.compose("down", "-t", "0")
