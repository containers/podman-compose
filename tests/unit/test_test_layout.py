# SPDX-License-Identifier: GPL-2.0
from __future__ import annotations

import unittest
from pathlib import Path


class TestTestLayout(unittest.TestCase):
    def test_every_test_directory_has_init_py(self) -> None:
        tests_root = Path(__file__).resolve().parent.parent
        directories: set[Path] = set()
        for test_file in tests_root.rglob("test*.py"):
            directories.update(
                parent for parent in test_file.parents if tests_root in parent.parents
            )
        missing = sorted(
            str(directory.relative_to(tests_root.parent))
            for directory in directories
            if not (directory / "__init__.py").exists()
        )
        self.assertEqual(missing, [], "__init__.py is required for unittest discovery")
