# SPDX-License-Identifier: GPL-2.0

import argparse
import os
import tempfile
import unittest

from podman_compose import PodmanCompose


def parse_compose(compose_yaml: str) -> PodmanCompose:
    with tempfile.TemporaryDirectory() as tmp_dir:
        compose_file = os.path.join(tmp_dir, "docker-compose.yaml")
        with open(compose_file, "w", encoding="utf-8") as f:
            f.write(compose_yaml)

        podman_compose = PodmanCompose()
        podman_compose.global_args = argparse.Namespace(
            file=[compose_file],
            project_name="test_proj",
            env_file=None,
            profile=[],
            in_pod="false",
            pod_args=None,
            no_normalize=False,
        )
        podman_compose._parse_compose_file()
        return podman_compose


class TestExtends(unittest.TestCase):
    def test_chained_extends(self) -> None:
        podman_compose = parse_compose("""
services:
    a:
        image: image-a
        environment:
            FROM_A: "a"
    b:
        extends: a
        image: image-b
    c:
        extends: b
        image: image-c
""")
        services = podman_compose.services
        self.assertEqual(services["b"]["image"], "image-b")
        self.assertEqual(services["c"]["image"], "image-c")
        self.assertEqual(services["c"]["environment"], {"FROM_A": "a"})

    def test_extends_does_not_make_dependents(self) -> None:
        podman_compose = parse_compose("""
services:
    a:
        image: image-a
    b:
        extends: a
    c:
        extends: b
        depends_on:
            - a
""")
        services = podman_compose.services
        self.assertEqual({d.name for d in services["a"].get("_dependents", set())}, {"c"})
        self.assertEqual(services["b"].get("_dependents", set()), set())
        self.assertEqual(services["c"].get("_dependents", set()), set())


if __name__ == "__main__":
    unittest.main()
