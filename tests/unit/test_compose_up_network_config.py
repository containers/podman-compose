# SPDX-License-Identifier: GPL-2.0

import argparse
import os
import subprocess
import tempfile
import unittest
from typing import Any

from podman_compose import ExistingContainer
from podman_compose import PodmanCompose
from podman_compose import compose_up
from podman_compose import podman_compose

COMPOSE_YAML = """\
services:
  web:
    image: busybox
    networks:
      - br
  db:
    image: busybox
    network_mode: host

networks:
  br:
    internal: true
"""


class FakePodman:
    def __init__(
        self,
        existing_containers: dict[str, ExistingContainer],
        network_name: str,
    ) -> None:
        self.existing = existing_containers
        self.network_name = network_name
        self.network_exists = True
        self.network_config_hash = "hash-of-the-old-configuration"
        self.events: list[tuple[str, Any]] = []

    async def output(self, podman_args: list[str], cmd: str = "", cmd_args: Any = None) -> bytes:
        cmd_args = cmd_args or []
        if cmd == "network":
            if cmd_args[:1] == ["exists"]:
                if self.network_exists:
                    return b""
                raise subprocess.CalledProcessError(1, "podman network exists")
            if cmd_args[:2] == ["inspect", "--format"]:
                if cmd_args[-1] != self.network_name or not self.network_exists:
                    raise subprocess.CalledProcessError(1, "podman network inspect")
                return self.network_config_hash.encode()
            if cmd_args[:1] == ["rm"]:
                self.events.append(("network-rm", cmd_args[1]))
                self.network_exists = False
                return b""
            if cmd_args[:1] == ["create"]:
                self.events.append(("network-create", cmd_args[-1]))
                self.network_exists = True
                self.network_config_hash = next(
                    arg.split("=", 1)[1]
                    for arg in cmd_args
                    if arg.startswith("io.podman.compose.network-config-hash=")
                )
                return b""
        return b""

    async def run(
        self,
        podman_args: list[str],
        cmd: str = "",
        cmd_args: Any = None,
        **kwargs: Any,
    ) -> int:
        self.events.append((cmd, tuple(cmd_args or [])))
        return 0

    async def existing_containers(self, project_name: str) -> dict[str, ExistingContainer]:
        return self.existing


def parse_compose() -> tuple[PodmanCompose, argparse.Namespace]:
    compose = PodmanCompose()
    compose.commands = podman_compose.commands
    with tempfile.TemporaryDirectory() as tmp_dir:
        compose_file = os.path.join(tmp_dir, "compose.yaml")
        with open(compose_file, "w", encoding="utf-8") as f:
            f.write(COMPOSE_YAML)
        args = compose._parse_args([
            "-p",
            "test_net_config",
            "-f",
            compose_file,
            "up",
            "--detach",
            "--no-build",
        ])
        compose.global_args = args
        compose._parse_compose_file()
    return compose, args


def existing_container(
    compose: PodmanCompose,
    name: str,
    service: str,
) -> ExistingContainer:
    return ExistingContainer(
        name=name,
        id="id",
        service_name=service,
        config_hash=compose.config_hash(compose.services[service]),
        image_id="",
        exited=False,
        state="running",
        status="Up",
    )


class TestComposeUpNetworkConfig(unittest.IsolatedAsyncioTestCase):
    async def test_changed_network_config_recreates_network_and_its_containers(self) -> None:
        compose, args = parse_compose()
        web_container = compose.container_names_by_service["web"][0]
        db_container = compose.container_names_by_service["db"][0]
        fake_podman = FakePodman(
            {
                web_container: existing_container(compose, web_container, "web"),
                db_container: existing_container(compose, db_container, "db"),
            },
            "test_net_config_br",
        )
        compose.podman = fake_podman  # type: ignore[assignment]

        await compose_up(compose, args)

        events = fake_podman.events
        network_rm_index = events.index(("network-rm", "test_net_config_br"))
        network_create_index = events.index(("network-create", "test_net_config_br"))
        self.assertLess(network_rm_index, network_create_index)

        self.assertTrue(
            any(event == "stop" and web_container in event_args for event, event_args in events)
        )
        self.assertIn(("rm", (web_container,)), events)
        # db does not use the changed network, so it keeps running
        self.assertFalse(
            any(event == "stop" and db_container in event_args for event, event_args in events)
        )
        self.assertNotIn(("rm", (db_container,)), events)

        web_start_index = min(
            i
            for i, (event, event_args) in enumerate(events)
            if event == "start" and web_container in event_args
        )
        self.assertLess(network_create_index, web_start_index)

    async def test_unchanged_network_config_keeps_network_and_containers(self) -> None:
        compose, args = parse_compose()
        web_container = compose.container_names_by_service["web"][0]
        db_container = compose.container_names_by_service["db"][0]
        fake_podman = FakePodman(
            {
                web_container: existing_container(compose, web_container, "web"),
                db_container: existing_container(compose, db_container, "db"),
            },
            "test_net_config_br",
        )
        compose.podman = fake_podman  # type: ignore[assignment]

        await compose_up(compose, args)
        fake_podman.events.clear()

        await compose_up(compose, args)

        events = fake_podman.events
        self.assertFalse(any(event == "network-rm" for event, _ in events))
        self.assertFalse(any(event == "network-create" for event, _ in events))
        self.assertFalse(any(event == "stop" for event, _ in events))
        self.assertFalse(any(event == "rm" for event, _ in events))
