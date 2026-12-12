import argparse
import unittest
from typing import Any
from unittest import mock

from podman_compose import PodmanCompose
from podman_compose import compose_build


# Test the build-time resolution of dependencies created by the service:service in
# the `build.additional_contexts` section.
class TestResolveContextDependencies(unittest.TestCase):
    def setUp(self):
        self.compose = PodmanCompose()
        # project_name is used in format_name if image is not present
        self.compose.project_name = "test_project"

    def test_resolve_context_dependencies_simple(self):
        services = {
            "service_a": {"image": "image_a"},
            "service_b": {"build": {"additional_contexts": ["img=service:service_a"]}},
        }
        self.compose._resolve_context_dependencies(services)

        build_deps = services["service_b"]["build"].get("build_deps")
        self.assertEqual(build_deps, ["service_a"])

        contexts = services["service_b"]["build"]["additional_contexts"]
        # The dependency uses the specified image name from the service
        self.assertTrue(any("img=docker://image_a" in c for c in contexts))

    def test_resolve_context_dependencies_no_image_in_target(self):
        services = {
            "service_a": {},  # No image
            "service_b": {"build": {"additional_contexts": ["img=service:service_a"]}},
        }
        self.compose._resolve_context_dependencies(services)

        contexts = services["service_b"]["build"]["additional_contexts"]
        # Default name format: localhost/project_service
        expected_image = "docker://localhost/test_project_service_a"
        self.assertTrue(any(expected_image in c for c in contexts))

    def test_circular_dependencies(self):
        services = {"service_a": {"build": {"additional_contexts": ["ctx=service:service_a"]}}}
        with self.assertRaises(ValueError):
            self.compose._resolve_context_dependencies(services)

        services = {
            "service_a": {"build": {"additional_contexts": ["ctx=service:service_b"]}},
            "service_b": {"build": {"additional_contexts": ["ctx=service:service_c"]}},
            "service_c": {"build": {"additional_contexts": ["ctx=service:service_a"]}},
        }
        with self.assertRaises(ValueError):
            self.compose._resolve_context_dependencies(services)

    def test_diamond_dependency_valid(self):
        # A depends on B and C. B depends on D. C depends on D.
        # This is a perfectly cromulent arrangement
        services = {
            "service_a": {
                "build": {
                    "additional_contexts": ["ctx1=service:service_b", "ctx2=service:service_c"]
                }
            },
            "service_b": {"build": {"additional_contexts": ["ctx=service:service_d"]}},
            "service_c": {"build": {"additional_contexts": ["ctx=service:service_d"]}},
            "service_d": {"image": "image_d"},
        }
        self.compose._resolve_context_dependencies(services)

        self.assertEqual(["service_b", "service_c"], services["service_a"]["build"]["build_deps"])
        self.assertEqual(["service_d"], services["service_b"]["build"]["build_deps"])
        self.assertEqual(["service_d"], services["service_c"]["build"]["build_deps"])


def get_compose(services: dict[str, dict[str, Any]]) -> PodmanCompose:
    compose = PodmanCompose()
    compose.services = services
    compose.all_services = set(services)
    compose.containers = [
        {"name": f"{name}_1", "service_name": name, **service} for name, service in services.items()
    ]
    compose.container_names_by_service = {name: [f"{name}_1"] for name in services}
    compose.container_by_name = {c["name"]: c for c in compose.containers}
    return compose


class TestComposeBuildDedup(unittest.IsolatedAsyncioTestCase):
    async def run_build(self, compose: PodmanCompose, services: list[str]) -> list[str]:
        args = argparse.Namespace(services=services)
        with mock.patch("podman_compose.build_one", mock.AsyncMock(return_value=0)) as build_one:
            self.assertEqual(await compose_build(compose, args), 0)
        return [call.args[2]["service_name"] for call in build_one.call_args_list]

    async def test_same_build_is_built_once(self) -> None:
        common = {"image": "img", "build": {"context": ".", "dockerfile": "Dockerfile"}}
        compose = get_compose({"s1": dict(common), "s2": dict(common), "s3": dict(common)})

        self.assertEqual(await self.run_build(compose, []), ["s1"])
        self.assertEqual(await self.run_build(compose, ["s2", "s3"]), ["s2"])

    async def test_same_build_with_mixed_type_keys_is_built_once(self) -> None:
        common = {"image": "img", "build": {"context": ".", "labels": {"com.example": "a", 1: "b"}}}
        compose = get_compose({"s1": dict(common), "s2": dict(common)})

        self.assertEqual(await self.run_build(compose, []), ["s1"])

    async def test_same_build_with_different_key_order_is_built_once(self) -> None:
        compose = get_compose({
            "s1": {"image": "img", "build": {"context": ".", "dockerfile": "Dockerfile"}},
            "s2": {"image": "img", "build": {"dockerfile": "Dockerfile", "context": "."}},
        })

        self.assertEqual(await self.run_build(compose, []), ["s1"])

    async def test_different_builds_are_built_separately(self) -> None:
        compose = get_compose({
            "s1": {"image": "img", "build": {"context": ".", "args": ["A=1"]}},
            "s2": {"image": "img", "build": {"context": ".", "args": ["A=2"]}},
            "s3": {"image": "img2", "build": {"context": ".", "args": ["A=1"]}},
            "s4": {"image": "img", "platform": "linux/arm64", "build": {"context": "."}},
            "s5": {"image": "img", "build": {"context": "."}},
        })

        self.assertEqual(await self.run_build(compose, []), ["s1", "s2", "s3", "s4", "s5"])

    async def test_duplicate_build_after_build_dependency(self) -> None:
        common = {"image": "img", "build": {"context": ".", "build_deps": ["base"]}}
        compose = get_compose({
            "base": {"image": "base", "build": {"context": "base"}},
            "s1": dict(common),
            "s2": dict(common),
        })

        self.assertEqual(await self.run_build(compose, []), ["base", "s1"])
