# SPDX-License-Identifier: GPL-2.0

import argparse
import unittest

from podman_compose import PodmanCompose
from podman_compose import compose_run_update_container_from_args


class TestComposeRunUpdateContainerFromArgs(unittest.TestCase):
    def test_minimal(self) -> None:
        cnt = get_minimal_container()
        compose = get_minimal_compose()
        args = get_minimal_args()

        compose_run_update_container_from_args(compose, cnt, args)

        expected_cnt = {"name": "default_name", "tty": True}
        self.assertEqual(cnt, expected_cnt)

    def test_additional_env_value_equals(self) -> None:
        cnt = get_minimal_container()
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.env = ["key=valuepart1=valuepart2"]

        compose_run_update_container_from_args(compose, cnt, args)

        expected_cnt = {
            "environment": {
                "key": "valuepart1=valuepart2",
            },
            "name": "default_name",
            "tty": True,
        }
        self.assertEqual(cnt, expected_cnt)

    def test_publish_ports(self) -> None:
        cnt = get_minimal_container()
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.publish = ["1111", "2222:2222"]

        compose_run_update_container_from_args(compose, cnt, args)

        expected_cnt = {
            "name": "default_name",
            "ports": ["1111", "2222:2222"],
            "tty": True,
        }
        self.assertEqual(cnt, expected_cnt)

    def test_container_name_from_compose(self) -> None:
        cnt = {"container_name": "compose_custom_name"}
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.name = None

        compose_run_update_container_from_args(compose, cnt, args)

        expected_cnt = {
            "container_name": "compose_custom_name",
            "name": "compose_custom_name",
            "tty": True,
        }
        self.assertEqual(cnt, expected_cnt)

    def test_cli_name_overrides_container_name(self) -> None:
        cnt = {"container_name": "compose_custom_name"}
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.name = "cli_override_name"

        compose_run_update_container_from_args(compose, cnt, args)

        expected_cnt = {
            "container_name": "compose_custom_name",
            "name": "cli_override_name",
            "tty": True,
        }
        self.assertEqual(cnt, expected_cnt)

    def test_fallback_to_generated_name(self) -> None:
        cnt = get_minimal_container()
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.name = None

        compose_run_update_container_from_args(compose, cnt, args)

        self.assertTrue(cnt["name"].startswith("test_project_test_service_tmp"))
        self.assertEqual(cnt["tty"], True)

    def test_no_tty_overrides_service_tty(self) -> None:
        cnt = {"tty": True}
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.tty = False

        compose_run_update_container_from_args(compose, cnt, args)

        self.assertEqual(cnt, {"name": "default_name", "tty": False})

    def test_detach_disables_tty(self) -> None:
        cnt = {"tty": True}
        compose = get_minimal_compose()
        args = get_minimal_args()
        args.detach = True
        args.tty = True

        compose_run_update_container_from_args(compose, cnt, args)

        self.assertEqual(cnt, {"name": "default_name", "tty": False})


def get_minimal_container() -> dict:
    return {}


def get_minimal_compose() -> PodmanCompose:
    compose = PodmanCompose()
    compose.project_name = "test_project"
    return compose


def get_minimal_args() -> argparse.Namespace:
    return argparse.Namespace(
        tty=True,
        detach=False,
        cnt_command=None,
        entrypoint=None,
        env=None,
        name="default_name",
        rm=None,
        service="test_service",
        publish=None,
        service_ports=None,
        user=None,
        volume=None,
        workdir=None,
    )
