# SPDX-License-Identifier: GPL-2.0

import argparse
import unittest
from typing import Any
from unittest import mock

from podman_compose import PodmanCompose
from podman_compose import compose_run


def create_run_compose_mock() -> tuple[PodmanCompose, mock.AsyncMock]:
    compose = PodmanCompose()
    compose.project_name = "test_project"
    compose.dirname = "test_dirname"
    compose.default_net = None
    compose.all_services = {"web"}
    compose.container_names_by_service = {"web": ["test_project_web_1"]}
    compose.container_by_name = {
        "test_project_web_1": {
            "name": "test_project_web_1",
            "service_name": "web",
            "image": "busybox",
            "_deps": [],
        }
    }
    compose.commands = {"build": mock.AsyncMock()}
    compose.podman = mock.Mock()
    compose.podman.output = mock.AsyncMock(return_value=b"")
    podman_run_mock = mock.AsyncMock(return_value=0)
    compose.podman.run = podman_run_mock
    return compose, podman_run_mock


def create_run_args(**overrides: Any) -> argparse.Namespace:
    defaults: dict[str, Any] = {
        "build": False,
        "cnt_command": ["cat"],
        "detach": False,
        "entrypoint": None,
        "env": None,
        "name": "run_container",
        "no_deps": True,
        "publish": None,
        "rm": False,
        "service": "web",
        "service_ports": False,
        "tty": False,
        "user": None,
        "volume": None,
        "workdir": None,
    }
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


class TestComposeRun(unittest.IsolatedAsyncioTestCase):
    async def test_run_no_tty_keeps_interactive_flag(self) -> None:
        compose, podman_run_mock = create_run_compose_mock()
        args = create_run_args(tty=False, detach=False)

        with mock.patch("podman_compose.create_pods", new=mock.AsyncMock()):
            with mock.patch("podman_compose.sys.exit") as mock_exit:
                await compose_run(compose, args)

        mock_exit.assert_called_once_with(0)
        podman_run_mock.assert_awaited_once_with(
            [],
            "run",
            [
                "--name=run_container",
                "-i",
                "--network=bridge:alias=web",
                "busybox",
                "cat",
            ],
            pass_stdin=True,
        )

    async def test_run_detach_with_rm_and_tty_default(self) -> None:
        compose, podman_run_mock = create_run_compose_mock()
        args = create_run_args(tty=True, detach=True, rm=True)

        with mock.patch("podman_compose.create_pods", new=mock.AsyncMock()):
            with mock.patch("podman_compose.sys.exit") as mock_exit:
                await compose_run(compose, args)

        mock_exit.assert_called_once_with(0)
        podman_run_mock.assert_awaited_once_with(
            [],
            "run",
            [
                "--name=run_container",
                "--rm",
                "-d",
                "--network=bridge:alias=web",
                "busybox",
                "cat",
            ],
            pass_stdin=True,
        )
