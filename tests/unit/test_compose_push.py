from argparse import Namespace
from typing import Any
from typing import Optional
from unittest import IsolatedAsyncioTestCase
from unittest import mock

from podman_compose import compose_push


def make_compose(
    containers: list[dict[str, Any]], results: Optional[list[int]] = None
) -> mock.Mock:
    compose = mock.Mock()
    compose.containers = containers
    compose.podman.run = mock.AsyncMock(side_effect=results or [0] * 10)
    return compose


class TestComposePush(IsolatedAsyncioTestCase):
    async def test_pushes_image_and_build_tags(self) -> None:
        compose = make_compose([
            {
                "_service": "web",
                "image": "reg/web:v1",
                "build": {"tags": ["reg/web:latest", "reg/web:v1"]},
            }
        ])
        status = await compose_push(compose, Namespace(services=[]))
        assert status == 0
        assert [c.args[2] for c in compose.podman.run.call_args_list] == [
            ["reg/web:v1"],
            ["reg/web:latest"],
        ]

    async def test_skips_services_without_build_and_filters(self) -> None:
        compose = make_compose([
            {"_service": "db", "image": "reg/db:1"},
            {"_service": "a", "image": "reg/a:1", "build": {}},
            {"_service": "b", "image": "reg/b:1", "build": {"tags": ["reg/b:2"]}},
        ])
        await compose_push(compose, Namespace(services=["b"]))
        assert [c.args[2] for c in compose.podman.run.call_args_list] == [
            ["reg/b:1"],
            ["reg/b:2"],
        ]

    async def test_failure_status_kept_and_remaining_tags_pushed(self) -> None:
        compose = make_compose(
            [{"_service": "web", "image": "reg/web:v1", "build": {"tags": ["reg/web:latest"]}}],
            results=[1, 0],
        )
        status = await compose_push(compose, Namespace(services=[]))
        assert status == 1
        assert compose.podman.run.call_count == 2
