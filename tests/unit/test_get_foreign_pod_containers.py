# SPDX-License-Identifier: GPL-2.0

import subprocess
import unittest
from unittest import mock

from podman_compose import get_foreign_pod_containers


def get_compose(podman_ps_output: bytes) -> mock.Mock:
    compose = mock.Mock()
    compose.container_by_name = {"proj_web_1": {}, "proj_db_1": {}}
    compose.podman.output = mock.AsyncMock(return_value=podman_ps_output)
    return compose


class TestGetForeignPodContainers(unittest.IsolatedAsyncioTestCase):
    async def test_only_own_containers(self) -> None:
        compose = get_compose(b"proj_web_1 false\nproj_db_1 false\n")

        self.assertEqual(await get_foreign_pod_containers(compose, "pod_proj"), set())
        compose.podman.output.assert_awaited_once_with(
            [],
            "ps",
            ["-a", "--filter", "pod=pod_proj", "--format", "{{.Names}} {{.IsInfra}}"],
        )

    async def test_infra_container_is_ignored(self) -> None:
        compose = get_compose(b"proj_web_1 false\nabc123-infra true\n")

        self.assertEqual(await get_foreign_pod_containers(compose, "pod_proj"), set())

    async def test_containers_of_other_compose_file(self) -> None:
        compose = get_compose(b"proj_web_1 false\nother_app_1 false\nother_db_1 false\n")

        self.assertEqual(
            await get_foreign_pod_containers(compose, "pod_proj"),
            {"other_app_1", "other_db_1"},
        )

    async def test_empty_pod(self) -> None:
        compose = get_compose(b"")

        self.assertEqual(await get_foreign_pod_containers(compose, "pod_proj"), set())

    async def test_podman_ps_fails(self) -> None:
        compose = get_compose(b"")
        compose.podman.output.side_effect = subprocess.CalledProcessError(125, "podman ps")

        self.assertIsNone(await get_foreign_pod_containers(compose, "pod_proj"))
