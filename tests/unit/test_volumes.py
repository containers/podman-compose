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

    def test_idmap(self) -> None:
        self.assertEqual(
            parse_short_mount("/foo/bar:/baz:idmap", "/"),
            {
                "type": "bind",
                "source": "/foo/bar",
                "target": "/baz",
                "x-podman.idmap": True,
                "bind": {
                    "propagation": "",
                },
            },
        )

    def test_idmap_with_mapping(self) -> None:
        self.assertEqual(
            parse_short_mount("/foo/bar:/baz:ro,idmap=uids=0-1-10#10-11-10;gids=0-100-10,U", "/"),
            {
                "type": "bind",
                "source": "/foo/bar",
                "target": "/baz",
                "read_only": True,
                "x-podman.idmap": "uids=0-1-10#10-11-10;gids=0-100-10",
                "bind": {
                    "propagation": "U",
                },
            },
        )

    def test_idmap_set_twice(self) -> None:
        with self.assertRaisesRegex(ValueError, "idmap mount option can only be set once"):
            parse_short_mount("/foo/bar:/baz:idmap=uids=0-1-10,idmap", "/")

    def test_idmap_invalid_mapping(self) -> None:
        for mapping in ("", "off", "0", "1", "false", "true"):
            with self.subTest(mapping=mapping):
                with self.assertRaisesRegex(ValueError, "invalid idmap mapping"):
                    parse_short_mount(f"/foo/bar:/baz:idmap={mapping}", "/")
