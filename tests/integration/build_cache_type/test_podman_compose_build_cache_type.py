# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


class TestBuildCacheType(unittest.TestCase, RunSubprocessMixin):
    def test_cache_type_entries_are_skipped(self) -> None:
        compose_path = os.path.join(test_path(), "build_cache_type/docker-compose.yml")

        try:
            _, error = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "build",
            ])
            warnings = [line for line in error.decode().splitlines() if line.startswith("WARNING:")]
            self.assertEqual(
                warnings,
                [
                    "WARNING:__main__:cache_from: ignoring cache entry 'type=gha': "
                    "podman only accepts image repositories",
                    "WARNING:__main__:cache_to: ignoring cache entry 'type=gha': "
                    "podman only accepts image repositories",
                ],
            )

            output, _ = self.run_subprocess_assert_returncode([
                "podman",
                "image",
                "inspect",
                "-f",
                "{{.RepoTags}}",
                "build-cache-type-test",
            ])
            self.assertEqual(output.decode().strip(), "[localhost/build-cache-type-test:latest]")
        finally:
            self.run_subprocess(["podman", "rmi", "build-cache-type-test"])
