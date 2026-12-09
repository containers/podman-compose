# SPDX-License-Identifier: GPL-2.0

import os
import shutil
import tempfile
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path() -> str:
    return os.path.join(test_path(), "vol", "colon_path", "docker-compose.yml")


class TestComposeVolColonPath(unittest.TestCase, RunSubprocessMixin):
    def test_bind_mount_with_colon_and_comma_in_paths(self) -> None:
        # Created at runtime: a ":" in a committed file name breaks git checkouts on Windows.
        tmp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp_dir, ignore_errors=True)
        source = os.path.join(tmp_dir, "a:b,c")
        os.mkdir(source)
        with open(os.path.join(source, "f.txt"), "w", encoding="utf-8") as f:
            f.write("mounted\n")
        env = {"COLON_PATH_SOURCE": source}

        try:
            out, _ = self.run_subprocess_assert_returncode(
                [podman_compose_path(), "-f", compose_yaml_path(), "run", "--rm", "app"],
                env=env,
            )
            self.assertIn(b"mounted", out)
        finally:
            self.run_subprocess_assert_returncode(
                [podman_compose_path(), "-f", compose_yaml_path(), "down", "-t", "0"],
                env=env,
            )
