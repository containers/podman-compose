# SPDX-License-Identifier: GPL-2.0
from __future__ import annotations

import argparse
import os
import tempfile
import unittest
from unittest import mock

from parameterized import parameterized

from podman_compose import PodmanCompose


def parse_in_dir(
    dir_name: str, name: str | None = None, env_name: str | None = None
) -> PodmanCompose:
    with tempfile.TemporaryDirectory() as tmp_dir:
        project_dir = os.path.join(tmp_dir, dir_name)
        os.mkdir(project_dir)
        compose_file = os.path.join(project_dir, "docker-compose.yaml")
        with open(compose_file, "w", encoding="utf-8") as f:
            if name:
                f.write(f"name: {name}\n")
            f.write("services:\n  web:\n    image: busybox\n")

        podman_compose = PodmanCompose()
        podman_compose.global_args = argparse.Namespace(
            file=[compose_file],
            project_name=None,
            env_file=None,
            profile=[],
            in_pod="false",
            pod_args=None,
            no_normalize=False,
        )
        with mock.patch.dict(os.environ):
            os.environ.pop("COMPOSE_PROJECT_NAME", None)
            os.environ.pop("COMPOSE_PROJECT_DIR", None)
            if env_name:
                os.environ["COMPOSE_PROJECT_NAME"] = env_name
            podman_compose._parse_compose_file()
        return podman_compose


class TestProjectName(unittest.TestCase):
    @parameterized.expand([
        ("plain", "myproject", "myproject"),
        ("uppercase", "MyProject", "myproject"),
        ("leading_underscore", "_test", "test"),
        ("leading_separators", "__-x_Y", "x_y"),
        ("inner_separators_kept", "a_-b", "a_-b"),
    ])
    def test_project_name_from_dir(self, _: str, dir_name: str, expected: str) -> None:
        self.assertEqual(parse_in_dir(dir_name).project_name, expected)

    def test_project_name_only_separators_is_error(self) -> None:
        with self.assertRaises(RuntimeError):
            parse_in_dir("-_-")

    def test_project_name_from_name_element(self) -> None:
        self.assertEqual(parse_in_dir("dir", name="_foo").project_name, "foo")

    def test_project_name_from_env_keeps_leading_separators(self) -> None:
        self.assertEqual(parse_in_dir("dir", env_name="_foo").project_name, "_foo")
