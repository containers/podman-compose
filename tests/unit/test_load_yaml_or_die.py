# SPDX-License-Identifier: GPL-2.0

import io
import unittest

from podman_compose import load_yaml_or_die


class TestLoadYamlOrDie(unittest.TestCase):
    def test_parser_error_reports_clean_error(self) -> None:
        stream = io.StringIO("services:\n  web:\n    ports: [::]:8000:8000\n")

        with self.assertLogs("podman_compose", level="CRITICAL") as logs:
            with self.assertRaises(SystemExit) as ex:
                load_yaml_or_die("docker-compose.yml", stream)

        self.assertEqual(ex.exception.code, 1)
        self.assertEqual(
            logs.output[0],
            "CRITICAL:podman_compose:Compose file contains an error:\n"
            "while parsing a flow node\n"
            "expected the node content, but found ':'\n"
            '  in "<file>", line 3, column 13',
        )

    def test_empty_file_returns_empty_dict(self) -> None:
        self.assertEqual(load_yaml_or_die("docker-compose.yml", io.StringIO("")), {})

    def test_comments_only_file_returns_empty_dict(self) -> None:
        stream = io.StringIO("# SPDX-License-Identifier: Apache-2.0\n# nothing here\n")

        self.assertEqual(load_yaml_or_die("docker-compose.yml", stream), {})

    def test_non_mapping_content_is_returned_unchanged(self) -> None:
        self.assertEqual(
            load_yaml_or_die("docker-compose.yml", io.StringIO("- a\n- b\n")), ["a", "b"]
        )
