# SPDX-License-Identifier: GPL-2.0

import argparse
import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from parameterized import parameterized

from podman_compose import compose_systemd

UNREGISTERED_OUTPUT = """
project 'proj' successfully unregistered

if the service is enabled, you can disable it with:

\t\tsystemctl --user disable 'podman-compose@proj'

"""


class TestComposeSystemdUnregister(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env_patch = mock.patch.dict(os.environ, {"HOME": home.name})
        env_patch.start()
        self.addCleanup(env_patch.stop)
        projects_dir = os.path.join(home.name, ".config/containers/compose/projects")
        os.makedirs(projects_dir)
        self.env_file = os.path.join(projects_dir, "proj.env")
        open(self.env_file, "w", encoding="utf-8").close()
        self.compose = mock.Mock(project_name="proj")
        self.args = argparse.Namespace(action="unregister")

    async def unregister(self, is_active: mock.Mock) -> str:
        out = io.StringIO()
        with mock.patch("podman_compose.subprocess.run", is_active), redirect_stdout(out):
            await compose_systemd(self.compose, self.args)
        return out.getvalue()

    @parameterized.expand([
        ("active", 0, "active\n"),
        ("activating", 3, "activating\n"),
        ("deactivating", 3, "deactivating\n"),
        ("reloading", 0, "reloading\n"),
        ("refreshing", 0, "refreshing\n"),
        ("no_user_bus", 1, ""),
    ])
    async def test_refuses_unless_service_stopped(
        self, _: str, returncode: int, stdout: str
    ) -> None:
        is_active = mock.Mock(return_value=subprocess.CompletedProcess([], returncode, stdout))
        with self.assertRaises(SystemExit), self.assertLogs(level="ERROR"):
            await self.unregister(is_active)
        self.assertEqual(is_active.call_args.args[0][-1], "podman-compose@proj")
        self.assertTrue(os.path.exists(self.env_file))

    @parameterized.expand([
        ("inactive", 3, "inactive\n"),
        ("failed", 3, "failed\n"),
    ])
    async def test_removes_registration(self, _: str, returncode: int, stdout: str) -> None:
        is_active = mock.Mock(return_value=subprocess.CompletedProcess([], returncode, stdout))
        out = await self.unregister(is_active)
        self.assertFalse(os.path.exists(self.env_file))
        self.assertEqual(out, UNREGISTERED_OUTPUT)

    async def test_removes_registration_without_systemctl(self) -> None:
        out = await self.unregister(mock.Mock(side_effect=FileNotFoundError))
        self.assertFalse(os.path.exists(self.env_file))
        self.assertEqual(out, UNREGISTERED_OUTPUT)
