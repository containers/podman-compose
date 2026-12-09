# SPDX-License-Identifier: GPL-2.0

import ntpath
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import csv_field
from podman_compose import mount_paths_contain_colon


class TestMountPathsContainColon(unittest.TestCase):
    @parameterized.expand([
        ("windows_drive", "C:\\proj\\data", False),
        ("windows_drive_and_colon", "C:\\proj\\dir:x", True),
    ])
    def test_mount_paths_contain_colon(self, test_name: str, source: str, expected: bool) -> None:
        with mock.patch("podman_compose.os.path", ntpath):
            self.assertEqual(
                mount_paths_contain_colon({"source": source, "target": "/data"}), expected
            )


class TestCsvField(unittest.TestCase):
    @parameterized.expand([
        ("plain", "source=/a:b", "source=/a:b"),
        ("comma", "source=/a,b", '"source=/a,b"'),
        ("quote", 'source=/a"b', '"source=/a""b"'),
    ])
    def test_csv_field(self, test_name: str, field: str, expected: str) -> None:
        self.assertEqual(csv_field(field), expected)
