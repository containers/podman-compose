# SPDX-License-Identifier: GPL-2.0

import unittest
from unittest import mock

from podman_compose import PodmanCompose
from podman_compose import _run_pre_run_hooks


class TestRunPreRunHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.compose = PodmanCompose()
        self.compose.services = {}

    def _make_cnt(self, service_name: str = "test_service") -> dict:
        return {"_service": service_name, "name": "test_container"}

    def test_no_hooks(self) -> None:
        """Service without hooks section should do nothing."""
        self.compose.services = {"test_service": {}}
        cnt = self._make_cnt()

        with mock.patch("subprocess.run") as mock_run:
            _run_pre_run_hooks(self.compose, cnt)

        mock_run.assert_not_called()

    def test_no_pre_run_key(self) -> None:
        """Service with hooks but no pre_run should do nothing."""
        self.compose.services = {"test_service": {"hooks": {}}}
        cnt = self._make_cnt()

        with mock.patch("subprocess.run") as mock_run:
            _run_pre_run_hooks(self.compose, cnt)

        mock_run.assert_not_called()

    def test_empty_pre_run_list(self) -> None:
        """Service with empty pre_run list should do nothing."""
        self.compose.services = {"test_service": {"hooks": {"pre_run": []}}}
        cnt = self._make_cnt()

        with mock.patch("subprocess.run") as mock_run:
            _run_pre_run_hooks(self.compose, cnt)

        mock_run.assert_not_called()

    def test_single_pre_run_command(self) -> None:
        """A single pre_run command should be executed via subprocess."""
        self.compose.services = {"test_service": {"hooks": {"pre_run": ["echo hello"]}}}
        cnt = self._make_cnt()

        with mock.patch("subprocess.run") as mock_run:
            _run_pre_run_hooks(self.compose, cnt)

        mock_run.assert_called_once_with("echo hello", shell=True, check=False)

    def test_multiple_pre_run_commands(self) -> None:
        """Multiple pre_run commands should all be executed in order."""
        self.compose.services = {"test_service": {"hooks": {"pre_run": ["cmd1", "cmd2", "cmd3"]}}}
        cnt = self._make_cnt()

        with mock.patch("subprocess.run") as mock_run:
            _run_pre_run_hooks(self.compose, cnt)

        self.assertEqual(mock_run.call_count, 3)
        mock_run.assert_has_calls([
            mock.call("cmd1", shell=True, check=False),
            mock.call("cmd2", shell=True, check=False),
            mock.call("cmd3", shell=True, check=False),
        ])

    def test_pre_run_failure_is_not_fatal(self) -> None:
        """A failing pre_run command should not raise an exception."""
        self.compose.services = {"test_service": {"hooks": {"pre_run": ["false"]}}}
        cnt = self._make_cnt()

        # should not raise
        _run_pre_run_hooks(self.compose, cnt)
