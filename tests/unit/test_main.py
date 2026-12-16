# SPDX-License-Identifier: GPL-2.0

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml
from parameterized import parameterized

import podman_compose
from podman_compose import PodmanComposeError
from podman_compose import main


class TestMain(unittest.TestCase):
    @parameterized.expand([("down",), ("ps",)])
    def test_undefined_dependency_allows_cleanup_and_inspection(self, command: str) -> None:
        with tempfile.TemporaryDirectory() as directory:
            compose_file = Path(directory) / "compose.yaml"
            compose_file.write_text(
                "services:\n  app: {image: nginx, depends_on: [db]}\n",
                encoding="utf-8",
            )
            podman = Path(directory) / "podman"
            podman.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            podman.chmod(0o755)
            result = subprocess.run(
                [
                    sys.executable,
                    podman_compose.__file__,
                    "--dry-run",
                    "--podman-path",
                    str(podman),
                    "-f",
                    str(compose_file),
                    command,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")

    @parameterized.expand([
        ("disabled", []),
        ("enabled", ["--profile", "debug"]),
    ])
    def test_defined_dependency_in_profile(self, _name: str, profile_args: list[str]) -> None:
        with tempfile.TemporaryDirectory() as directory:
            compose_file = Path(directory) / "compose.yaml"
            compose_file.write_text(
                "services:\n"
                "  app: {image: nginx, depends_on: [debugdb]}\n"
                "  debugdb: {image: postgres, profiles: [debug]}\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    podman_compose.__file__,
                    "--dry-run",
                    "--podman-path",
                    str(Path(directory) / "missing-podman"),
                    *profile_args,
                    "-f",
                    str(compose_file),
                    "config",
                ],
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, "COMPOSE_PROFILES": ""},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            config = yaml.safe_load(result.stdout)
            self.assertEqual(
                set(config["services"]), {"app", "debugdb"} if profile_args else {"app"}
            )
            self.assertEqual(
                config["services"]["app"]["depends_on"],
                {"debugdb": {"condition": "service_started"}},
            )

    def test_undefined_dependency_reports_clean_error_before_running_podman(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            compose_file = Path(directory) / "compose.yaml"
            compose_file.write_text(
                "services:\n"
                "  service2:\n"
                "    image: nginx\n"
                "    depends_on:\n"
                "      serviceBLAH:\n"
                "        condition: service_started\n",
                encoding="utf-8",
            )
            for command in (["config"], ["up", "-d"], ["run", "service2"], ["start"], ["restart"]):
                with self.subTest(command=command):
                    result = subprocess.run(
                        [
                            sys.executable,
                            podman_compose.__file__,
                            "--dry-run",
                            "--podman-path",
                            str(Path(directory) / "missing-podman"),
                            "-f",
                            str(compose_file),
                            *command,
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(
                        result.stderr,
                        "Error: Service 'service2' depends on undefined service 'serviceBLAH'\n",
                    )

    @mock.patch("podman_compose.asyncio.run")
    def test_main_shows_clean_error_for_podman_compose_error(self, mocked_run: mock.Mock) -> None:
        def fake_asyncio_run(coro: object) -> None:
            if hasattr(coro, "close"):
                coro.close()  # prevent un-awaited coroutine warnings in this unit test
            raise PodmanComposeError("External network [missing-net] does not exist")

        mocked_run.side_effect = fake_asyncio_run
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as ex:
            main()

        self.assertEqual(ex.exception.code, 1)
        self.assertEqual(
            stderr.getvalue().strip(),
            "Error: External network [missing-net] does not exist",
        )
