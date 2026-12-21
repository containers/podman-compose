# SPDX-License-Identifier: GPL-2.0
# pylint: disable=redefined-outer-name
import unittest

from podman_compose import parse_short_mount


class ParseShortMountTests(unittest.TestCase):
    def test_multi_propagation(self) -> None:
        self.assertEqual(
            parse_short_mount("/foo/bar:/baz:U,Z", "/"),
            {
                "type": "bind",
                "source": "/foo/bar",
                "target": "/baz",
                "bind": {
                    "propagation": "U,Z",
                },
            },
        )

    def test_volume_nocopy(self) -> None:
        self.assertEqual(
            parse_short_mount("volname:/data:nocopy", "/"),
            {
                "type": "volume",
                "source": "volname",
                "target": "/data",
                "volume": {
                    "nocopy": True,
                },
                "bind": {
                    "propagation": "",
                },
            },
        )

    def test_bind_nocopy_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_short_mount("/host:/data:nocopy", "/")
