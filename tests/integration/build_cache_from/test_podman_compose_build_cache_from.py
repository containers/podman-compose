# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


class TestBuildCacheFrom(unittest.TestCase, RunSubprocessMixin):
    def test_cache_from_with_tag_and_digest(self) -> None:
        compose_path = os.path.join(test_path(), "build_cache_from/docker-compose.yml")

        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "build",
            ])

            output, _ = self.run_subprocess_assert_returncode([
                "podman",
                "image",
                "inspect",
                "-f",
                "{{.RepoTags}}",
                "build-cache-from-test",
            ])
            self.assertEqual(output.decode().strip(), "[localhost/build-cache-from-test:latest]")
        finally:
            self.run_subprocess_assert_returncode([
                "podman",
                "rmi",
                "build-cache-from-test",
            ])
