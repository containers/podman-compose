# SPDX-License-Identifier: GPL-2.0

import argparse
import unittest
from unittest import mock

from podman_compose import wait_for_container_running_healthy


class TestWaitForContainers(unittest.IsolatedAsyncioTestCase):
    async def test_waits_only_for_selected_services_and_ignores_disabled_checks(self) -> None:
        compose = mock.Mock()
        compose.podman_version = "4.9.3"
        compose.podman.run = mock.AsyncMock()
        compose.podman.output = mock.AsyncMock(return_value=b"healthy\n")
        compose.containers = [
            {"name": "checked", "_service": "a", "healthcheck": {"test": "true"}},
            {"name": "disabled", "_service": "b", "healthcheck": {"disable": True}},
            {"name": "none", "_service": "c", "healthcheck": {"test": ["NONE"]}},
            {"name": "other", "_service": "d"},
        ]

        await wait_for_container_running_healthy(
            compose, argparse.Namespace(wait_timeout=None), {"a", "b", "c"}
        )

        self.assertEqual(
            [c.args[2] for c in compose.podman.run.call_args_list],
            [
                ["--condition=running", "--ignore", "disabled", "none"],
                ["--condition=healthy", "--condition=unhealthy", "--ignore", "checked"],
            ],
        )
