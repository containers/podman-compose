# SPDX-License-Identifier: GPL-2.0
# pylint: disable=redefined-outer-name
import subprocess
import unittest
from unittest import mock

from podman_compose import assert_volume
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


class AssertVolumeTests(unittest.IsolatedAsyncioTestCase):
    async def test_bool_driver_opts(self) -> None:
        compose = mock.Mock()
        compose.project_name = "proj"
        compose.podman.output = mock.AsyncMock(
            side_effect=[subprocess.CalledProcessError(1, "podman"), b"", b""]
        )
        mount_dict = {"type": "volume", "_vol": {"name": "vol", "driver_opts": {"o": True}}}

        await assert_volume(compose, mount_dict)

        self.assertEqual(
            compose.podman.output.call_args_list[1],
            mock.call(
                [],
                "volume",
                [
                    "create",
                    "--label",
                    "io.podman.compose.project=proj",
                    "--label",
                    "com.docker.compose.project=proj",
                    "--opt",
                    "o=true",
                    "vol",
                ],
            ),
        )
