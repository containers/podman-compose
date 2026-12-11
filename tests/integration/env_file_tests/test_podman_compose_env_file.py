# SPDX-License-Identifier: GPL-2.0

import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_base_path() -> str:
    return os.path.join(test_path(), "env_file_tests")


def precedence_compose_path() -> str:
    return os.path.join(compose_base_path(), "project/container-compose.precedence.yaml")


class TestComposeEnvFile(unittest.TestCase, RunSubprocessMixin):
    def test_path_env_file_inline(self) -> None:
        # Test taking env variable value directly from env-file when its path is inline path
        base_path = compose_base_path()
        path_compose_file = os.path.join(base_path, "project/container-compose.yaml")
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "--env-file",
                os.path.join(base_path, "env-files/project-1.env"),
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # takes only value ZZVAR1 as container-compose.yaml file requires
            self.assertEqual(output, b"ZZVAR1=podman-rocks-123\n")
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_path_env_file_inline_many(self) -> None:
        base_path = compose_base_path()
        path_compose_file = os.path.join(
            base_path, "project/container-compose-multiple-env-files.yaml"
        )
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "--env-file",
                os.path.join(base_path, "env-files/project-1.env"),
                "--env-file",
                os.path.join(base_path, "env-files/project-2.env"),
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # ZZVAR1 is overridden by the following --env-file and ZZVAR3 is added
            self.assertEqual(output, b"ZZVAR1=podman-rocks-223\nZZVAR3=podman-rocks-125\n")
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_path_env_file_inline_missing_fails(self) -> None:
        base_path = compose_base_path()
        path_compose_file = os.path.join(base_path, "project/container-compose.yaml")
        out, err = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                path_compose_file,
                "--env-file",
                os.path.join(base_path, "env-files/nonexistent.env"),
                "up",
            ],
            expected_returncode=1,
        )
        self.assertIn(b"Couldn't find env file", err)

    def test_path_env_file_flat_in_compose_file(self) -> None:
        # Test taking env variable value from env-file/project-1.env which was declared in
        # compose file's env_file
        base_path = compose_base_path()
        path_compose_file = os.path.join(base_path, "project/container-compose.env-file-flat.yaml")
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # takes all values with a substring ZZ as container-compose.env-file-flat.yaml
            # file requires
            self.assertEqual(
                output,
                b"ZZVAR1=podman-rocks-123\nZZVAR2=podman-rocks-124\nZZVAR3=podman-rocks-125\n",
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_path_env_file_obj_in_compose_file(self) -> None:
        # take variable value from env-file project-1.env which was declared in compose
        # file's env_file by -path: ...
        base_path = compose_base_path()
        path_compose_file = os.path.join(base_path, "project/container-compose.env-file-obj.yaml")
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # takes all values with a substring ZZ as container-compose.env-file-obj.yaml
            # file requires
            self.assertEqual(
                output,
                b"ZZVAR1=podman-rocks-123\nZZVAR2=podman-rocks-124\nZZVAR3=podman-rocks-125\n",
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_exists_optional_env_file_path_in_compose_file(self) -> None:
        # test taking env variable values from several env-files when one of them is optional
        # and exists
        base_path = compose_base_path()
        path_compose_file = os.path.join(
            base_path, "project/container-compose.env-file-obj-optional-exists.yaml"
        )
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # project-2.env overrides ZZVAR1 and ZZVAR2 from project-1.env
            self.assertEqual(
                output,
                b"ZZVAR1=podman-rocks-223\nZZVAR2=podman-rocks-224\nZZVAR3=podman-rocks-125\n",
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_missing_optional_env_file_path_in_compose_file(self) -> None:
        # test taking env variable values from several env-files when one of them is optional and
        # is missing (silently skip it)
        base_path = compose_base_path()
        path_compose_file = os.path.join(
            base_path, "project/container-compose.env-file-obj-optional-missing.yaml"
        )
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # takes all values with a substring ZZ as container-compose.env-file-obj-optional.yaml
            # file requires
            self.assertEqual(
                output,
                b"ZZVAR1=podman-rocks-123\nZZVAR2=podman-rocks-124\nZZVAR3=podman-rocks-125\n",
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_var_value_inline_overrides_env_file_path_inline(self) -> None:
        # Test overriding env value when value is declared in inline command
        base_path = compose_base_path()
        path_compose_file = os.path.join(base_path, "project/container-compose.yaml")
        try:
            self.run_subprocess_assert_returncode([
                "env",
                "ZZVAR1=podman-rocks-321",
                podman_compose_path(),
                "-f",
                path_compose_file,
                "--env-file",
                os.path.join(base_path, "env-files/project-1.env"),
                "up",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # takes only value ZZVAR1 as container-compose.yaml file requires
            self.assertEqual(output, b"ZZVAR1=podman-rocks-321\n")
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                path_compose_file,
                "down",
            ])

    def test_env_var_value_accessed_in_compose_file_short_syntax(self) -> None:
        # Test that compose file can access the environment variable set in .env file using
        # short syntax, that is: only the name of environment variable is used in "environment:" in
        # compose.yml file and its value is picked up directly from .env file
        # long syntax of environment variables interpolation is tested in
        # tests/integration/interpolation

        base_path = compose_base_path()
        compose_file_path = os.path.join(base_path, "project/container-compose.short_syntax.yaml")
        try:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_file_path,
                "up",
                "-d",
            ])
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_file_path,
                "logs",
                "--no-log-prefix",
                "--no-color",
            ])
            # ZZVAR3 was set in .env file
            self.assertEqual(output, b"ZZVAR3=TEST\n")
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                compose_file_path,
                "down",
            ])

    def up_precedence_and_get_logs(
        self,
        global_args: list[str] = [],
        env: dict[str, str] = {},
        cwd: Optional[Path] = None,
    ) -> bytes:
        base_args = [podman_compose_path(), "-f", precedence_compose_path(), *global_args]
        try:
            self.run_subprocess_assert_returncode([*base_args, "up"], env=env, cwd=cwd)
            output, _ = self.run_subprocess_assert_returncode(
                [*base_args, "logs", "--no-log-prefix", "--no-color"], env=env, cwd=cwd
            )
            return output
        finally:
            self.run_subprocess_assert_returncode([*base_args, "down"], env=env, cwd=cwd)

    def test_precedence_project_dotenv_and_service_env_file(self) -> None:
        # unset ZZ_SHORT (short syntax) is not passed to the container;
        # 'environment' overrides 'env_file' for ZZ_OVERRIDE
        self.assertEqual(
            self.up_precedence_and_get_logs(),
            b"ZZ_DEFAULT=from-dotenv\n"
            b"ZZ_ENV_FILE_ONLY=from-env-file\n"
            b"ZZ_INTERP=from-dotenv\n"
            b"ZZ_OVERRIDE=from-environment\n",
        )

    def test_precedence_dotenv_in_working_directory_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as cwd:
            with open(os.path.join(cwd, ".env"), "w", encoding="utf-8") as f:
                f.write("ZZ_INTERP=from-cwd-dotenv\nZZ_SHORT=from-cwd-dotenv\n")
            self.assertEqual(
                self.up_precedence_and_get_logs(cwd=Path(cwd)),
                b"ZZ_DEFAULT=from-dotenv\n"
                b"ZZ_ENV_FILE_ONLY=from-env-file\n"
                b"ZZ_INTERP=from-dotenv\n"
                b"ZZ_OVERRIDE=from-environment\n",
            )

    def test_precedence_shell_overrides_project_dotenv_but_not_env_file_or_environment(
        self,
    ) -> None:
        self.assertEqual(
            self.up_precedence_and_get_logs(
                env={
                    "ZZ_INTERP": "from-shell",
                    "ZZ_ENV_FILE_ONLY": "from-shell",
                    "ZZ_OVERRIDE": "from-shell",
                }
            ),
            b"ZZ_DEFAULT=from-dotenv\n"
            b"ZZ_ENV_FILE_ONLY=from-env-file\n"
            b"ZZ_INTERP=from-shell\n"
            b"ZZ_OVERRIDE=from-environment\n",
        )

    def test_precedence_short_syntax_takes_value_from_shell(self) -> None:
        self.assertEqual(
            self.up_precedence_and_get_logs(env={"ZZ_SHORT": "from-shell"}),
            b"ZZ_DEFAULT=from-dotenv\n"
            b"ZZ_ENV_FILE_ONLY=from-env-file\n"
            b"ZZ_INTERP=from-dotenv\n"
            b"ZZ_OVERRIDE=from-environment\n"
            b"ZZ_SHORT=from-shell\n",
        )

    def test_precedence_env_file_flag_replaces_project_dotenv(self) -> None:
        # ZZ_DEFAULT is set only in project .env, which is not loaded when --env-file is given
        self.assertEqual(
            self.up_precedence_and_get_logs(
                global_args=[
                    "--env-file",
                    os.path.join(compose_base_path(), "env-files/precedence-flag.env"),
                ]
            ),
            b"ZZ_DEFAULT=from-default\n"
            b"ZZ_ENV_FILE_ONLY=from-env-file\n"
            b"ZZ_INTERP=from-env-file-flag\n"
            b"ZZ_OVERRIDE=from-environment\n",
        )

    def test_precedence_run_e_overrides_environment_and_env_file(self) -> None:
        try:
            output, _ = self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                precedence_compose_path(),
                "run",
                "--rm",
                "-T",
                "-e",
                "ZZ_OVERRIDE=from-run",
                "-e",
                "ZZ_ENV_FILE_ONLY=from-run",
                "app",
            ])
            # 'run' may also print the ID of the newly created network
            self.assertEqual(
                [line for line in output.splitlines() if line.startswith(b"ZZ")],
                [
                    b"ZZ_DEFAULT=from-dotenv",
                    b"ZZ_ENV_FILE_ONLY=from-run",
                    b"ZZ_INTERP=from-dotenv",
                    b"ZZ_OVERRIDE=from-run",
                ],
            )
        finally:
            self.run_subprocess_assert_returncode([
                podman_compose_path(),
                "-f",
                precedence_compose_path(),
                "down",
            ])
