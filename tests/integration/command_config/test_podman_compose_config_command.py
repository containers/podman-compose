# SPDX-License-Identifier: GPL-2.0

import json
import os
import textwrap
import unittest

import yaml
from parameterized import parameterized

from tests.integration.test_utils import RunSubprocessMixin
from tests.integration.test_utils import podman_compose_path
from tests.integration.test_utils import test_path


def compose_yaml_path(scenario: str) -> str:
    return os.path.join(
        os.path.join(test_path(), "command_config"), f"docker-compose{scenario}.yaml"
    )


class TestConfigCommand(unittest.TestCase, RunSubprocessMixin):
    def test_config_quiet(self) -> None:
        """
        Tests podman-compose config command with the --quiet flag.
        """
        config_cmd = [
            "coverage",
            "run",
            podman_compose_path(),
            "-f",
            compose_yaml_path("_quiet"),
            "config",
            "--quiet",
        ]

        out, _ = self.run_subprocess_assert_returncode(config_cmd)
        self.assertEqual(out.decode("utf-8"), "")

    def test_config_short_syntax_env(self) -> None:
        out, _ = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path("_short_syntax"),
                "config",
            ],
            0,
        )
        expected = textwrap.dedent("""\
            services:
              app:
                image: nopush/podman-compose-test
                command:
                - /bin/busybox
                - sh
                - -c
                - env | grep ZZVAR3
                environment:
                  ZZVAR3: TEST
                networks:
                  default: null
            networks:
              default:
                name: command_config_default

            """)
        self.assertEqual(out.decode("utf-8"), expected)

    def test_config_omits_version_and_warns(self) -> None:
        config_cmd = [
            "coverage",
            "run",
            podman_compose_path(),
            "-f",
            compose_yaml_path(""),
            "config",
        ]

        out, err = self.run_subprocess_assert_returncode(config_cmd)
        self.assertIn(
            b'the attribute `version` is obsolete, it will be ignored, '
            b'please remove it to avoid potential confusion\n',
            err,
        )
        self.assertEqual(
            out.decode("utf-8"),
            'services:\n'
            '  test:\n'
            '    image: nopush/podman-compose-test\n'
            '    networks:\n'
            '      default: null\n'
            'networks:\n'
            '  default:\n'
            '    name: command_config_default\n'
            '\n',
        )

    def test_config_format_json(self) -> None:
        out, _ = self.run_subprocess_assert_returncode([
            podman_compose_path(),
            "-f",
            compose_yaml_path("_short_syntax"),
            "config",
            "--format=json",
        ])
        self.assertEqual(
            json.loads(out),
            {
                "services": {
                    "app": {
                        "image": "nopush/podman-compose-test",
                        "command": ["/bin/busybox", "sh", "-c", "env | grep ZZVAR3"],
                        "environment": {"ZZVAR3": "TEST"},
                        "networks": {"default": None},
                    }
                },
                "networks": {"default": {"name": "command_config_default"}},
            },
        )

    @parameterized.expand([
        ("utf8", "utf-8", "Grüße", "Łódź"),
        ("cp1252", "cp1252", "Gr\\u00fc\\u00dfe", "\\u0141\\u00f3d\\u017a"),
    ])
    def test_config_format_json_non_ascii(
        self, test_name: str, encoding: str, greeting: str, city: str
    ) -> None:
        out, _ = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path("_non_ascii"),
                "config",
                "--format",
                "json",
            ],
            env={"PYTHONIOENCODING": encoding},
        )
        self.assertEqual(
            out.decode(encoding),
            textwrap.dedent(f"""\
                {{
                  "services": {{
                    "app": {{
                      "image": "nopush/podman-compose-test",
                      "environment": {{
                        "GREETING": "{greeting}",
                        "CITY": "{city}"
                      }},
                      "networks": {{
                        "default": null
                      }}
                    }}
                  }},
                  "networks": {{
                    "default": {{
                      "name": "command_config_default"
                    }}
                  }}
                }}
                """),
        )

    def test_config_format_json_matches_yaml(self) -> None:
        base_cmd = [podman_compose_path(), "-f", compose_yaml_path("_short_syntax"), "config"]
        json_out, _ = self.run_subprocess_assert_returncode(base_cmd + ["--format", "json"])
        yaml_out, _ = self.run_subprocess_assert_returncode(base_cmd + ["--format", "yaml"])
        self.assertEqual(json.loads(json_out), yaml.safe_load(yaml_out))

    def test_config_format_invalid(self) -> None:
        _, err = self.run_subprocess_assert_returncode(
            [
                podman_compose_path(),
                "-f",
                compose_yaml_path("_short_syntax"),
                "config",
                "--format",
                "xml",
            ],
            1,
        )
        self.assertEqual(err, b'Error: unsupported format "xml"\n')
