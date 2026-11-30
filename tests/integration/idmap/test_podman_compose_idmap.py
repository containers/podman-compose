# SPDX-License-Identifier: GPL-2.0

import json
import os
import unittest

from packaging import version

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import get_podman_version
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


class TestPodmanComposeIdmap(unittest.TestCase, RunSubprocessMixin):
    @unittest.skipIf(
        get_podman_version() < version.parse("4.9.0"),
        "podman-4.3.1 fails with 'idmap: invalid mount option'.",
    )
    def test_idmap(self) -> None:
        compose_path = os.path.join(test_path(), "idmap", "docker-compose.yml")
        try:
            # don't start: create records idmap in any mode, rootless start ignores it or fails
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "up",
                "--no-start",
            ])

            out, _ = self.run_subprocess_assert_returncode([
                "podman",
                "inspect",
                "idmap_idmap_1",
            ])
            idmap_options = {
                m["Destination"]: [o for o in m["Options"] if o.startswith("idmap")]
                for m in json.loads(out)[0]["Mounts"]
            }
            self.assertEqual(
                idmap_options,
                {
                    "/mnt/short_bind": ["idmap"],
                    "/mnt/short_volume": ["idmap"],
                    "/mnt/long_bind": ["idmap=uids=0-1-10;gids=0-1-10"],
                },
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_path,
                "down",
                "-v",
            ])
