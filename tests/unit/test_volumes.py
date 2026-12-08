# SPDX-License-Identifier: GPL-2.0
# pylint: disable=redefined-outer-name
import ntpath
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import assert_volume
from podman_compose import get_secret_args
from podman_compose import normalize_service_final
from podman_compose import parse_short_mount
from podman_compose import resolve_bind_source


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


class WindowsBindSourceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.os = mock.MagicMock()
        self.os.name = "nt"
        self.os.path = ntpath
        patcher = mock.patch("podman_compose.os", self.os)
        patcher.start()
        self.addCleanup(patcher.stop)

    @parameterized.expand([
        ("machine_path", "/mnt/e/data", "/mnt/e/data"),
        ("relative", "./data", "D:\\proj\\data"),
        ("drive_backslash", "C:\\data", "C:\\data"),
        ("drive_slash", "C:/data", "C:\\data"),
    ])
    def test_resolve_bind_source(self, _: str, src: str, expected: str) -> None:
        self.assertEqual(resolve_bind_source("D:\\proj", src), expected)

    def test_parse_short_mount_keeps_machine_path(self) -> None:
        mount = parse_short_mount("/mnt/e/data:/data", "D:\\proj")
        self.assertEqual(mount["source"], "/mnt/e/data")

    def test_normalize_service_final_keeps_machine_path(self) -> None:
        service = {
            "volumes": [
                "/mnt/e/data:/data",
                {"type": "bind", "source": "/mnt/d/logs", "target": "/logs"},
                "./cache:/cache",
            ]
        }
        self.assertEqual(
            normalize_service_final(service, "D:\\proj")["volumes"],
            [
                "/mnt/e/data:/data",
                {"type": "bind", "source": "/mnt/d/logs", "target": "/logs"},
                "D:\\proj\\cache:/cache",
            ],
        )

    async def test_assert_volume_does_not_create_machine_path_on_host(self) -> None:
        compose = mock.Mock(dirname="D:\\proj")
        mount_dict = {"type": "bind", "source": "/mnt/e/data", "target": "/data"}
        await assert_volume(compose, mount_dict)
        self.assertEqual(mount_dict["source"], "/mnt/e/data")
        self.os.makedirs.assert_not_called()

    def test_secret_file_keeps_machine_path(self) -> None:
        compose = mock.Mock(dirname="D:\\proj", declared_secrets={"s": {"file": "/mnt/e/s.txt"}})
        cnt = {"_service": "web"}
        self.assertEqual(
            get_secret_args(compose, cnt, "s"),
            ["--volume", "/mnt/e/s.txt:/run/secrets/s:ro,rprivate,rbind"],
        )
        self.assertEqual(
            get_secret_args(compose, cnt, "s", podman_is_building=True),
            ["--secret", "id=s,src=/mnt/e/s.txt"],
        )
