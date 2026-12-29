# SPDX-License-Identifier: GPL-2.0

import unittest
from typing import Any

from parameterized import parameterized

from podman_compose import PodmanCompose

SERVICES: dict[str, Any] = {
    "default": {},
    "service_1": {"profiles": ["profile_1"]},
    "service_2": {"profiles": ["profile_2"]},
    "service_both": {"profiles": ["profile_1", "profile_2"]},
}


class TestResolveProfiles(unittest.TestCase):
    @parameterized.expand([
        (set(), [], ["default"]),
        ({"profile_1"}, [], ["default", "service_1", "service_both"]),
        ({"profile_2"}, [], ["default", "service_2", "service_both"]),
        ({"*"}, [], ["default", "service_1", "service_2", "service_both"]),
        ({"*", "profile_1"}, [], ["default", "service_1", "service_2", "service_both"]),
        ({"unknown"}, [], ["default"]),
        (set(), ["service_2"], ["default", "service_2", "service_both"]),
    ])
    def test_resolve_profiles(
        self, requested_profiles: set[str], target: list[str], expected: list[str]
    ) -> None:
        compose = PodmanCompose()
        result = compose._resolve_profiles(SERVICES, target, requested_profiles)
        self.assertEqual(list(result), expected)
