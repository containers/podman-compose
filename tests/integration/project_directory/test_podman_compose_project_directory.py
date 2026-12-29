# SPDX-License-Identifier: GPL-2.0

import os
import shutil
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Optional

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path

BASE_DIR = os.path.dirname(__file__)
COMPOSE_DIR = os.path.realpath(os.path.join(BASE_DIR, "compose"))
COMPOSE_FILE = os.path.join(COMPOSE_DIR, "docker-compose.yml")


def expected_config(base_dir: str, project_name: str, from_dotenv: str) -> str:
    return textwrap.dedent(f"""\
        services:
          test:
            image: nopush/podman-compose-test
            command: sleep infinity
            environment:
              FROM_DOTENV: {from_dotenv}
            volumes:
            - {base_dir}/data:/container/data
            networks:
              default: null
        networks:
          default:
            name: {project_name}_default

        """)


class TestProjectDirectory(unittest.TestCase, RunSubprocessMixin):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.realpath(tmp.name)
        self.project_dir = os.path.join(self.root, "project")
        self.cwd = os.path.join(self.root, "cwd")
        os.mkdir(self.project_dir)
        os.mkdir(self.cwd)

    def write(self, path: str, content: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def run_config(
        self,
        *args: str,
        env: Optional[dict[str, str]] = None,
        input: Optional[bytes] = None,
    ) -> str:
        out, _ = self.run_subprocess_assert_returncode(
            ["python3", podman_compose_path(), *args, "config"],
            env=env or {},
            cwd=Path(self.cwd),
            input=input,
        )
        return out.decode("utf-8")

    def test_project_directory_changes_base_for_paths_and_dotenv(self) -> None:
        self.write(os.path.join(self.project_dir, ".env"), "FROM_DOTENV=project\n")

        out = self.run_config("-f", COMPOSE_FILE, "--project-directory", self.project_dir)

        self.assertEqual(out, expected_config(self.project_dir, "project", "project"))

    def test_relative_env_file_is_resolved_from_current_directory(self) -> None:
        self.write(os.path.join(self.project_dir, ".env"), "FROM_DOTENV=project\n")
        self.write(os.path.join(self.cwd, "custom.env"), "FROM_DOTENV=custom\n")

        out = self.run_config(
            "-f", COMPOSE_FILE, "--project-directory", self.project_dir, "--env-file", "custom.env"
        )

        self.assertEqual(out, expected_config(self.project_dir, "project", "custom"))

    def test_default_uses_compose_file_directory(self) -> None:
        out = self.run_config("-f", COMPOSE_FILE)

        self.assertEqual(out, expected_config(COMPOSE_DIR, "compose", "unset"))

    def test_compose_file_found_in_parent_keeps_project_directory(self) -> None:
        shutil.copy(COMPOSE_FILE, os.path.join(self.root, "docker-compose.yml"))

        out = self.run_config("--project-directory", self.project_dir)

        self.assertEqual(out, expected_config(self.project_dir, "project", "unset"))

    def test_compose_file_env_is_resolved_from_current_directory(self) -> None:
        os.mkdir(os.path.join(self.cwd, "stack"))
        shutil.copy(COMPOSE_FILE, os.path.join(self.cwd, "stack", "compose.yml"))

        out = self.run_config(
            "--project-directory",
            self.project_dir,
            env={**os.environ, "COMPOSE_FILE": "stack/compose.yml"},
        )

        self.assertEqual(out, expected_config(self.project_dir, "project", "unset"))

    def test_relative_compose_file_is_resolved_from_current_directory(self) -> None:
        os.mkdir(os.path.join(self.cwd, "stack"))
        shutil.copy(COMPOSE_FILE, os.path.join(self.cwd, "stack", "compose.yml"))

        out = self.run_config("-f", "stack/compose.yml", "--project-directory", self.project_dir)

        self.assertEqual(out, expected_config(self.project_dir, "project", "unset"))

    def test_compose_file_from_stdin(self) -> None:
        with open(COMPOSE_FILE, "rb") as src:
            compose_content = src.read()

        out = self.run_config(
            "-f", "-", "--project-directory", self.project_dir, input=compose_content
        )

        self.assertEqual(out, expected_config(self.project_dir, "project", "unset"))

    def test_missing_project_directory_fails(self) -> None:
        self.run_subprocess_assert_returncode(
            [
                "python3",
                podman_compose_path(),
                "-f",
                COMPOSE_FILE,
                "--project-directory",
                os.path.join(self.root, "nonexistent"),
                "config",
            ],
            expected_returncode=1,
        )
