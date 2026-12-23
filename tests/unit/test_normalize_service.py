# SPDX-License-Identifier: GPL-2.0
import os
import tempfile
import unittest
from typing import Any
from typing import Union

from parameterized import parameterized

from podman_compose import OverrideTag
from podman_compose import PodmanComposeError
from podman_compose import ResetTag
from podman_compose import normalize
from podman_compose import normalize_service
from podman_compose import resolve_extends
from podman_compose import validate_service_definitions


class TestNormalizeService(unittest.TestCase):
    @parameterized.expand([
        ({"test": "test"}, {"test": "test"}),
        ({"build": "."}, {"build": {"context": "."}}),
        ({"build": "./dir-1"}, {"build": {"context": "./dir-1"}}),
        ({"build": {"context": "./dir-1"}}, {"build": {"context": "./dir-1"}}),
        (
            {"build": {"dockerfile": "dockerfile-1"}},
            {"build": {"dockerfile": "dockerfile-1"}},
        ),
        (
            {"build": {"context": "./dir-1", "dockerfile": "dockerfile-1"}},
            {"build": {"context": "./dir-1", "dockerfile": "dockerfile-1"}},
        ),
        (
            {"build": {"additional_contexts": ["ctx=../ctx", "ctx2=../ctx2"]}},
            {"build": {"additional_contexts": ["ctx=../ctx", "ctx2=../ctx2"]}},
        ),
        (
            {"build": {"additional_contexts": {"ctx": "../ctx", "ctx2": "../ctx2"}}},
            {"build": {"additional_contexts": ["ctx=../ctx", "ctx2=../ctx2"]}},
        ),
    ])
    def test_simple(self, input: dict[str, Any], expected: dict[str, Any]) -> None:
        self.assertEqual(normalize_service(input), expected)

    @parameterized.expand([
        ({"test": "test"}, {"test": "test"}),
        ({"build": "."}, {"build": {"context": "./sub_dir/."}}),
        ({"build": "./dir-1"}, {"build": {"context": "./sub_dir/dir-1"}}),
        ({"build": {"context": "./dir-1"}}, {"build": {"context": "./sub_dir/dir-1"}}),
        (
            {"build": {"dockerfile": "dockerfile-1"}},
            {"build": {"context": "./sub_dir", "dockerfile": "dockerfile-1"}},
        ),
        (
            {"build": {"context": "./dir-1", "dockerfile": "dockerfile-1"}},
            {"build": {"context": "./sub_dir/dir-1", "dockerfile": "dockerfile-1"}},
        ),
        (
            {"volumes": ["./nested/relative:/mnt", "../dir-in-parent:/mnt", "..:/mnt", ".:/mnt"]},
            {
                "volumes": [
                    "./sub_dir/./nested/relative:/mnt",
                    "./sub_dir/../dir-in-parent:/mnt",
                    "./sub_dir/..:/mnt",
                    "./sub_dir/.:/mnt",
                ]
            },
        ),
        (
            {
                "volumes": [
                    {
                        "type": "bind",
                        "source": "./nested/relative",
                        "target": "/mnt",
                    }
                ]
            },
            {
                "volumes": [
                    {
                        "type": "bind",
                        "source": "./sub_dir/./nested/relative",
                        "target": "/mnt",
                    }
                ]
            },
        ),
        (
            {"env_file": "./.env"},
            {"env_file": ["./sub_dir/./.env"]},
        ),
        (
            {"env_file": ["./.env", "../shared.env"]},
            {"env_file": ["./sub_dir/./.env", "./sub_dir/../shared.env"]},
        ),
        (
            {"env_file": [{"path": "./.env", "required": False}]},
            {"env_file": [{"path": "./sub_dir/./.env", "required": False}]},
        ),
        (
            {"env_file": {"path": "./.env", "required": False}},
            {"env_file": [{"path": "./sub_dir/./.env", "required": False}]},
        ),
    ])
    def test_normalize_service_with_sub_dir(
        self, input: dict[str, Any], expected: dict[str, Any]
    ) -> None:
        self.assertEqual(normalize_service(input, sub_dir="./sub_dir"), expected)

    @parameterized.expand([
        ([], []),
        (["sh"], ["sh"]),
        (["sh", "-c", "date"], ["sh", "-c", "date"]),
        ("sh", "sh"),
        ("sleep infinity", "sleep infinity"),
        (
            "bash -c 'sleep infinity'",
            "bash -c 'sleep infinity'",
        ),
    ])
    def test_command_like(
        self, input: Union[list[str], str], expected: Union[list[str], str]
    ) -> None:
        for key in ['command', 'entrypoint']:
            input_service = {}
            input_service[key] = input

            expected_service = {}
            expected_service[key] = expected
            self.assertEqual(normalize_service(input_service), expected_service)

    @parameterized.expand([
        ("secrets_string", {"secrets": "my_secret"}, {"secrets": ["my_secret"]}),
        ("secrets_list", {"secrets": ["my_secret"]}, {"secrets": ["my_secret"]}),
        (
            "secrets_list_of_dicts",
            {"secrets": [{"source": "my_secret", "target": "ENV_VAR"}]},
            {"secrets": [{"source": "my_secret", "target": "ENV_VAR"}]},
        ),
    ])
    def test_secrets_normalization(
        self, test_name: str, input_service: dict[str, Any], expected_service: dict[str, Any]
    ) -> None:
        self.assertEqual(normalize_service(input_service), expected_service)

    def test_secrets_dict_raises(self) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize_service({"secrets": {"my_secret": {"source": "my_secret"}}})
        self.assertEqual("ERROR: secrets must be a list, not a dict", str(context.exception))

    def test_build_secrets_dict_raises(self) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize_service({
                "build": {"context": ".", "secrets": {"my_secret": {"source": "my_secret"}}}
            })
        self.assertEqual("ERROR: build.secrets must be a list, not a dict", str(context.exception))

    @parameterized.expand([
        (
            "service_type_has_hint",
            {"secrets": [{"source": "s", "target": "VAR", "type": "env"}]},
            "secrets: unsupported key `type`, use `x-podman.type` instead",
        ),
        (
            "build_type_has_hint",
            {"build": {"context": ".", "secrets": [{"source": "s", "type": "env"}]}},
            "build.secrets: unsupported key `type`, use `x-podman.type` instead",
        ),
        (
            "service_unknown_key",
            {"secrets": ["ok", {"source": "s", "bogus": 1}]},
            "secrets: unsupported key `bogus`",
        ),
        (
            "service_non_string_key",
            {"secrets": [{"source": "s", 1: "x"}]},
            "secrets: unsupported key `1`",
        ),
        (
            "override_tag",
            {"secrets": OverrideTag([{"source": "s", "bogus": 1}])},
            "secrets: unsupported key `bogus`",
        ),
        (
            "not_hidden_by_depends_on_reset",
            {"depends_on": ResetTag(), "secrets": [{"source": "s", "bogus": 1}]},
            "secrets: unsupported key `bogus`",
        ),
    ])
    def test_secrets_unsupported_key_raises(
        self, test_name: str, input_service: dict[str, Any], expected_message: str
    ) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize_service(input_service)
        self.assertEqual(expected_message, str(context.exception))

    @parameterized.expand([
        ("extensions", [{"source": "s", "x-podman.type": "env", "x-other": 1}]),
        ("all_standard", [{"source": "s", "target": "t", "uid": "1", "gid": "1", "mode": 0o400}]),
        ("reset_tag", ResetTag()),
        ("none", None),
    ])
    def test_secrets_supported_forms(self, test_name: str, secrets: Any) -> None:
        self.assertEqual(normalize_service({"secrets": secrets}), {"secrets": secrets})

    def test_volumes_none_raises(self) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize_service({"volumes": None})
        self.assertEqual("ERROR: volumes must be a list", str(context.exception))

    @parameterized.expand([
        (
            "environment_dict_in_list",
            {"environment": ["FOO=bar", {"http.port": 9200}]},
            "unexpected type dict in list entry: {'http.port': 9200}; "
            'expected a "KEY=value" string',
        ),
        (
            "environment_int_in_list",
            {"environment": ["FOO=bar", 123]},
            'unexpected type int in list entry: 123; expected a "KEY=value" string',
        ),
        (
            "labels_dict_in_list",
            {"labels": [{"com.example.foo": "bar"}]},
            "unexpected type dict in list entry: {'com.example.foo': 'bar'}; "
            'expected a "KEY=value" string',
        ),
    ])
    def test_malformed_list_entry_raises(
        self, test_name: str, input_service: dict[str, Any], expected_message: str
    ) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize_service(input_service)
        self.assertEqual(expected_message, str(context.exception))

    @parameterized.expand([
        ("list_form", {"environment": ["FOO=bar", "BAZ"]}, {"FOO": "bar", "BAZ": None}),
        ("dict_form", {"environment": {"FOO": "bar", "BAZ": None}}, {"FOO": "bar", "BAZ": None}),
    ])
    def test_valid_environment_forms(
        self, test_name: str, input_service: dict[str, Any], expected_env: dict[str, Any]
    ) -> None:
        normalized = normalize_service(input_service)
        self.assertEqual(normalized["environment"], expected_env)


class TestValidateServiceDefinitions(unittest.TestCase):
    @parameterized.expand([
        ("string", "just-a-string", "services must be a mapping"),
        ("list", ["web"], "services must be a mapping"),
        ("null", None, "services must be a mapping"),
    ])
    def test_services_not_a_mapping_raises(
        self, test_name: str, services: Any, expected_message: str
    ) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            validate_service_definitions(services)
        self.assertEqual(expected_message, str(context.exception))

    @parameterized.expand([
        ("string", "just-a-string"),
        ("list", ["a", "b"]),
        ("null", None),
        ("int", 123),
        ("bool", True),
    ])
    def test_service_not_a_mapping_raises(self, test_name: str, service: Any) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            validate_service_definitions({"web": {"image": "alpine"}, "bad": service})
        self.assertEqual("services.bad must be a mapping", str(context.exception))

    def test_valid_services_pass(self) -> None:
        validate_service_definitions({
            "web": {"image": "alpine"},
            "empty": {},
        })

    def test_override_and_reset_tags_are_allowed(self) -> None:
        validate_service_definitions({
            "web": {"image": "alpine"},
            "overridden": OverrideTag({"image": "busybox"}),
            "reset": ResetTag(),
        })

    def test_normalize_reports_clear_error_for_non_mapping_service(self) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize({"services": {"web": {"image": "alpine"}, "bad": "just-a-string"}})
        self.assertEqual("services.bad must be a mapping", str(context.exception))

    def test_normalize_reports_clear_error_when_services_not_a_mapping(self) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize({"services": "just-a-string"})
        self.assertEqual("services must be a mapping", str(context.exception))


class TestNormalizeDeclaredSecrets(unittest.TestCase):
    @parameterized.expand([
        ("plain", {"my_secret": {"file": "./f", "bogus": 1}}, "bogus"),
        ("override_section", OverrideTag({"my_secret": {"file": "./f", "bogus": 1}}), "bogus"),
        ("override_secret", {"my_secret": OverrideTag({"file": "./f", "bogus": 1})}, "bogus"),
        ("type_has_no_hint", {"my_secret": {"external": True, "type": "env"}}, "type"),
    ])
    def test_unsupported_key_raises(self, test_name: str, secrets: Any, key: str) -> None:
        with self.assertRaises(PodmanComposeError) as context:
            normalize({"services": {}, "secrets": secrets})
        self.assertEqual(f"secrets.my_secret: unsupported key `{key}`", str(context.exception))

    def test_checked_when_services_are_tagged(self) -> None:
        with self.assertRaises(PodmanComposeError):
            normalize({"services": ResetTag(), "secrets": {"my_secret": {"bogus": 1}}})

    @parameterized.expand([
        ("none_section", None),
        ("reset_section", ResetTag()),
        ("none_secret", {"my_secret": None}),
        ("reset_secret", {"my_secret": ResetTag()}),
        ("extension", {"my_secret": {"file": "./f", "x-podman.relabel": "Z"}}),
        ("external", {"my_secret": {"external": True, "name": "my_secret"}}),
    ])
    def test_supported_forms(self, test_name: str, secrets: Any) -> None:
        compose = {"services": {}, "secrets": secrets}
        self.assertEqual(normalize(compose), {"services": {}, "secrets": secrets})


class TestExtendsSecrets(unittest.TestCase):
    def test_unsupported_key_in_extended_file_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = os.path.join(tmp_dir, "common.yaml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("services: {base: {secrets: [{source: s, type: env}]}}")
            services = {"web": {"extends": {"service": "base", "file": path}}}
            with self.assertRaises(PodmanComposeError) as context:
                resolve_extends(services, ["web"], {})
        self.assertEqual(
            "secrets: unsupported key `type`, use `x-podman.type` instead",
            str(context.exception),
        )
