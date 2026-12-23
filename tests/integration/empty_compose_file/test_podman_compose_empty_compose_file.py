# SPDX-License-Identifier: GPL-2.0

import os
import unittest

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_path(name: str) -> str:
    return os.path.join(test_path(), "empty_compose_file", name)


class TestEmptyComposeFile(unittest.TestCase, RunSubprocessMixin):
    def test_empty_file_is_accepted_alongside_other_files(self) -> None:
        output, _ = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_path("docker-compose.yml"),
            "-f",
            compose_path("empty.yml"),
            "config",
        ])
        self.assertEqual(
            output.decode(),
            "services:\n"
            "  web:\n"
            "    image: busybox\n"
            "    command:\n"
            "    - sleep\n"
            "    - infinity\n"
            "    networks:\n"
            "      default: null\n"
            "networks:\n"
            "  default:\n"
            "    name: empty_compose_file_default\n\n",
        )

    def test_empty_file_alone_is_rejected(self) -> None:
        _, error = self.run_subprocess_assert_returncode(
            [podman_compose_path(), "-f", compose_path("empty.yml"), "config"],
            expected_returncode=1,
        )
        self.assertEqual(error, b"CRITICAL:__main__:empty compose file\n")

    def test_empty_stdin_is_rejected(self) -> None:
        _, error = self.run_subprocess_assert_returncode(
            [podman_compose_path(), "-f", "-", "config"],
            expected_returncode=1,
            input=b"",
        )
        self.assertEqual(error, b"CRITICAL:__main__:empty compose file\n")

    def test_empty_stdin_is_accepted_alongside_other_files(self) -> None:
        output, _ = self.run_subprocess_assert_returncode(
            [podman_compose_path(), "-f", compose_path("docker-compose.yml"), "-f", "-", "config"],
            input=b"",
        )
        self.assertIn("image: busybox", output.decode())
