# SPDX-License-Identifier: GPL-2.0

import os
import tempfile
import unittest
from pathlib import Path

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path


class TestSystemdList(unittest.TestCase, RunSubprocessMixin):
    def test_list_without_compose_file(self) -> None:
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as cwd:
            projects_dir = os.path.join(home, ".config/containers/compose/projects")
            os.makedirs(projects_dir)
            open(os.path.join(projects_dir, "proj.env"), "w", encoding="utf-8").close()

            for action in ("list", "ls"):
                out, _ = self.run_subprocess_assert_returncode(
                    [podman_compose_path(), "systemd", "-a", action],
                    env={"HOME": home},
                    cwd=Path(cwd),
                )
                self.assertEqual(out.decode(), "proj\n")
