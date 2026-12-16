# SPDX-License-Identifier: GPL-2.0

import argparse
import unittest

from podman_compose import compose_exec_args


class TestComposeExecArgs(unittest.TestCase):
    def test_minimal(self) -> None:
        cnt = get_minimal_container()
        args = get_minimal_args()

        result = compose_exec_args(cnt, "container_name", args)
        expected = ["--interactive", "--tty", "container_name"]
        self.assertEqual(result, expected)

    def test_additional_env_value_equals(self) -> None:
        cnt = get_minimal_container()
        args = get_minimal_args()
        args.env = ["key=valuepart1=valuepart2"]

        result = compose_exec_args(cnt, "container_name", args)
        expected = [
            "--interactive",
            "--tty",
            "--env",
            "key=valuepart1=valuepart2",
            "container_name",
        ]
        self.assertEqual(result, expected)

    def test_bool_env(self) -> None:
        cnt = {"environment": {"KEY": True}}
        args = get_minimal_args()

        result = compose_exec_args(cnt, "container_name", args)
        self.assertEqual(result, ["--interactive", "--tty", "--env", "KEY=true", "container_name"])

    def test_detach(self) -> None:
        cnt = get_minimal_container()
        args = get_minimal_args()
        args.detach = True

        result = compose_exec_args(cnt, "container_name", args)
        expected = ["--detach", "container_name"]
        self.assertEqual(result, expected)


def get_minimal_container() -> dict:
    return {}


def get_minimal_args() -> argparse.Namespace:
    return argparse.Namespace(
        T=None,
        cnt_command=None,
        detach=False,
        env=None,
        privileged=None,
        user=None,
        workdir=None,
    )
