# SPDX-License-Identifier: GPL-2.0

import ntpath
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import normalize_service_final


class TestNormalizeFinalVolumes(unittest.TestCase):
    @parameterized.expand([
        ("/app/node_modules",),
        ("/app/node_modules:ro",),
    ])
    def test_anonymous_volume_is_not_rewritten_on_windows(self, volume: str) -> None:
        with mock.patch("os.path", ntpath):
            service = normalize_service_final({"volumes": [volume]}, "C:\\project")

        self.assertEqual(service["volumes"], [volume])
