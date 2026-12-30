# SPDX-License-Identifier: GPL-2.0

from unittest import IsolatedAsyncioTestCase
from unittest import mock

from podman_compose import ExistingContainer
from podman_compose import print_container_status
from podman_compose import print_started_status


class TestPrintContainerStatus(IsolatedAsyncioTestCase):
    def test_line_goes_to_stderr(self) -> None:
        with mock.patch("sys.stderr") as stderr, mock.patch("sys.stdout") as stdout:
            print_container_status("proj_web_1", "Created")

        written = "".join(c.args[0] for c in stderr.write.call_args_list)
        assert written == " Container proj_web_1 Created\n"
        stdout.write.assert_not_called()

    async def test_started_status_per_container(self) -> None:
        def existing(name: str, state: str) -> ExistingContainer:
            return ExistingContainer(
                name=name,
                id="id",
                service_name="svc",
                config_hash="",
                image_id="",
                exited=state == "exited",
                state=state,
                status="",
            )

        compose = mock.Mock()
        compose.podman.existing_containers = mock.AsyncMock(
            return_value={
                "proj_running_1": existing("proj_running_1", "running"),
                "proj_exited_1": existing("proj_exited_1", "exited"),
                "proj_stuck_1": existing("proj_stuck_1", "created"),
                "proj_paused_1": existing("proj_paused_1", "paused"),
                "proj_stopped_1": existing("proj_stopped_1", "stopped"),
                "proj_init_1": existing("proj_init_1", "initialized"),
            }
        )

        with mock.patch("podman_compose.print_container_status") as printer:
            await print_started_status(
                compose,
                [
                    "proj_running_1",
                    "proj_exited_1",
                    "proj_stuck_1",
                    "proj_paused_1",
                    "proj_stopped_1",
                    "proj_init_1",
                    "proj_missing_1",
                    "proj_old_1",
                ],
                already_running={"proj_old_1"},
            )

        assert printer.call_args_list == [
            mock.call("proj_running_1", "Started"),
            mock.call("proj_exited_1", "Started"),
            mock.call("proj_stuck_1", "Error"),
            mock.call("proj_paused_1", "Error"),
            mock.call("proj_stopped_1", "Started"),
            mock.call("proj_init_1", "Started"),
            mock.call("proj_missing_1", "Error"),
            mock.call("proj_old_1", "Running"),
        ]
        compose.podman.existing_containers.assert_awaited_once()
