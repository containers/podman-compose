# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


class TestBuildNetwork(unittest.TestCase, RunSubprocessMixin):
    def test_build_network_none(self) -> None:
        compose_path = os.path.join(test_path(), "build_network/docker-compose.yml")

        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "build",
                "--no-cache",
            ])

            out, _ = self.run_subprocess_assert_returncode([
                "podman",
                "run",
                "--rm",
                "my-busybox-build-network-none",
                "cat",
                "/interfaces",
            ])
            self.assertEqual(out.decode().split(), ["lo"])
        finally:
            self.run_subprocess([
                "podman",
                "rmi",
                "my-busybox-build-network-none",
            ])
