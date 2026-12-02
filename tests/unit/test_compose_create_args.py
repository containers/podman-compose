# SPDX-License-Identifier: GPL-2.0

import unittest
from unittest import mock

from podman_compose import PodmanCompose
from podman_compose import compose_create
from podman_compose import podman_compose


class TestComposeCreateArgs(unittest.IsolatedAsyncioTestCase):
    async def test_create_runs_up_without_starting(self) -> None:
        args = podman_compose._parse_args(["create", "--force-recreate", "--scale", "web=2", "web"])
        compose = mock.Mock(spec=PodmanCompose)
        up = mock.AsyncMock(return_value=0)
        compose.commands = {"up": up}

        self.assertEqual(await compose_create(compose, args), 0)

        up_args = up.call_args.args[1]
        self.assertTrue(up_args.no_start)
        self.assertTrue(up_args.detach)
        self.assertFalse(up_args.no_deps)
        self.assertEqual(up_args.no_attach, [])
        self.assertTrue(up_args.force_recreate)
        self.assertEqual(up_args.scale, "web=2")
        self.assertEqual(up_args.services, ["web"])

    def test_create_rejects_up_only_options(self) -> None:
        for option in ("-d", "--no-start", "--no-deps", "--wait", "--abort-on-container-exit"):
            with self.subTest(option=option):
                with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
                    podman_compose._parse_args(["create", option])
