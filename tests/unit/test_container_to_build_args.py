# SPDX-License-Identifier: GPL-2.0

import os
import unittest
from unittest import mock

from podman_compose import PodmanComposeError
from podman_compose import container_to_build_args


def create_compose_mock(project_name='test_project_name'):
    compose = mock.Mock()
    compose.project_name = project_name
    compose.dirname = 'test_dirname'
    compose.container_names_by_service.get = mock.Mock(return_value=None)
    compose.prefer_volume_over_mount = False
    compose.default_net = None
    compose.networks = {}
    compose.x_podman = {}
    return compose


def get_minimal_container():
    return {
        'name': 'project_name_service_name1',
        'service_name': 'service_name',
        'image': 'new-image',
        'build': {},
    }


def get_minimal_args():
    args = mock.Mock()
    args.build_arg = []
    args.pull = None
    return args


class TestContainerToBuildArgs(unittest.TestCase):
    def test_minimal(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                '.',
            ],
        )

    def test_platform(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['platform'] = 'linux/amd64'
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--platform',
                'linux/amd64',
                '--no-cache',
                '.',
            ],
        )

    def test_tags(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['tags'] = ['some-tag1', 'some-tag2:2']
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '-t',
                'some-tag1',
                '-t',
                'some-tag2:2',
                '--no-cache',
                '.',
            ],
        )

    def test_labels(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['labels'] = ['some-label1', 'some-label2.2']
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--label',
                'some-label1',
                '--label',
                'some-label2.2',
                '--no-cache',
                '.',
            ],
        )

    def test_caches(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['cache_from'] = ['registry/image1', 'registry/image2']
        cnt['build']['cache_to'] = ['registry/image3', 'registry/image4']
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                '--cache-from',
                'registry/image1',
                '--cache-from',
                'registry/image2',
                '--cache-to',
                'registry/image3',
                '--cache-to',
                'registry/image4',
                '.',
            ],
        )

    def test_cache_type_entries_are_skipped_with_warning(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['cache_from'] = ['type=gha', 'registry/image1', 'type=local,src=path']
        cnt['build']['cache_to'] = ['type=gha', 'registry/image2']
        args = get_minimal_args()

        with self.assertLogs("podman_compose", level="WARNING") as logs:
            args = container_to_build_args(c, cnt, args, lambda path: True)

        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                '--cache-from',
                'registry/image1',
                '--cache-to',
                'registry/image2',
                '.',
            ],
        )
        self.assertEqual(
            logs.output,
            [
                "WARNING:podman_compose:cache_from: ignoring cache entry 'type=gha': "
                "podman only accepts image repositories",
                "WARNING:podman_compose:cache_from: ignoring cache entry 'type=local,src=path': "
                "podman only accepts image repositories",
                "WARNING:podman_compose:cache_to: ignoring cache entry 'type=gha': "
                "podman only accepts image repositories",
            ],
        )

    def test_cache_non_string_entries_are_passed_through(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['cache_from'] = [123]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            ['-f', 'Containerfile', '-t', 'new-image', '--no-cache', '--cache-from', 123, '.'],
        )

    def test_dockerfile_inline(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['dockerfile_inline'] = "FROM busybox\nRUN echo 'hello world'"
        args = get_minimal_args()

        cleanup_callbacks = []
        args = container_to_build_args(
            c, cnt, args, lambda path: True, cleanup_callbacks=cleanup_callbacks
        )

        temp_dockerfile = args[args.index("-f") + 1]
        self.assertTrue(os.path.exists(temp_dockerfile))

        with open(temp_dockerfile) as file:
            contents = file.read()
            self.assertEqual(contents, "FROM busybox\n" + "RUN echo 'hello world'")

        for c in cleanup_callbacks:
            c()
        self.assertFalse(os.path.exists(temp_dockerfile))

    def test_context_git_url(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['context'] = "https://github.com/test_repo.git"
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: False)
        self.assertEqual(
            args,
            [
                '-t',
                'new-image',
                '--no-cache',
                'https://github.com/test_repo.git',
            ],
        )

    def test_context_git_url_with_dockerfile(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['context'] = "https://github.com/test_repo.git"
        cnt['build']['dockerfile'] = "Dockerfile.custom"
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: False)
        self.assertEqual(
            args,
            [
                '-f',
                'Dockerfile.custom',
                '-t',
                'new-image',
                '--no-cache',
                'https://github.com/test_repo.git',
            ],
        )

    def test_context_invalid_git_url_git_is_not_prefix(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['context'] = "not_prefix://github.com/test_repo"
        args = get_minimal_args()

        with self.assertRaises(PodmanComposeError):
            container_to_build_args(c, cnt, args, lambda path: False)

    def test_build_ssh_absolute_path(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = ["id1=/test1"]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=/test1',
                '--no-cache',
                '.',
            ],
        )

    def test_build_ssh_relative_path(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = ["id1=id1/test1"]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=test_dirname/id1/test1',
                '--no-cache',
                '.',
            ],
        )

    def test_build_ssh_working_dir(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = ["id1=./test1"]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=test_dirname/./test1',
                '--no-cache',
                '.',
            ],
        )

    @mock.patch.dict(os.environ, {"HOME": "/home/user"}, clear=True)
    def test_build_ssh_path_home_dir(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = ["id1=~/test1"]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=/home/user/test1',
                '--no-cache',
                '.',
            ],
        )

    def test_build_ssh_map(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = {"id1": "test1", "id2": "test2"}
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=test_dirname/test1',
                '--ssh',
                'id2=test_dirname/test2',
                '--no-cache',
                '.',
            ],
        )

    def test_build_ssh_array(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['ssh'] = ['id1=test1', 'id2=test2']
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--ssh',
                'id1=test_dirname/test1',
                '--ssh',
                'id2=test_dirname/test2',
                '--no-cache',
                '.',
            ],
        )

    def test_pull_always(self):
        c = create_compose_mock()
        cnt = get_minimal_container()
        args = get_minimal_args()
        args.pull = 'always'

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                '--pull=always',
                '.',
            ],
        )

    def test_containerfile_in_context(self):
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt['build']['context'] = "./subdir"
        args = get_minimal_args()
        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'subdir/Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                './subdir',
            ],
        )

    def test_build_environment_secret_no_target(self):
        c = create_compose_mock()
        c.declared_secrets = {'my_secret': {'environment': 'MY_VAR'}}
        cnt = get_minimal_container()
        cnt['build']['secrets'] = ['my_secret']
        args = get_minimal_args()
        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--secret',
                'id=my_secret,env=MY_VAR',
                '--no-cache',
                '.',
            ],
        )

    def test_build_environment_secret_with_target(self):
        c = create_compose_mock()
        c.declared_secrets = {'my_secret': {'environment': 'MY_VAR'}}
        cnt = get_minimal_container()
        cnt['build']['secrets'] = [{'source': 'my_secret', 'target': 'custom_id'}]
        args = get_minimal_args()
        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--secret',
                'id=custom_id,env=MY_VAR',
                '--no-cache',
                '.',
            ],
        )

    def test_pass_no_ipc_to_build(self) -> None:
        """Do not pass --ipc to podman build"""
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["ipc"] = "host"
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                '-f',
                'Containerfile',
                '-t',
                'new-image',
                '--no-cache',
                '.',
            ],
        )

    def test_dockerfile_inline_and_dockerfile_conflict(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["dockerfile"] = "Containerfile.custom"
        cnt["build"]["dockerfile_inline"] = "FROM busybox"
        args = get_minimal_args()

        with self.assertRaises(PodmanComposeError) as cm:
            container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            str(cm.exception), "dockerfile_inline and dockerfile can't be used simultaneously"
        )

    def test_custom_dockerfile_in_context(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["context"] = "./subdir"
        cnt["build"]["dockerfile"] = "Containerfile.custom"
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            ["-f", "subdir/Containerfile.custom", "-t", "new-image", "--no-cache", "./subdir"],
        )

    def test_custom_dockerfile_not_found(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["context"] = "./subdir"
        cnt["build"]["dockerfile"] = "Containerfile.custom"
        args = get_minimal_args()

        with self.assertRaises(PodmanComposeError) as cm:
            container_to_build_args(c, cnt, args, lambda path: False)
        self.assertEqual(str(cm.exception), "Dockerfile not found in ./subdir/Containerfile.custom")

    def test_default_dockerfile_not_found(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["context"] = "./subdir"
        args = get_minimal_args()

        with self.assertRaises(PodmanComposeError) as cm:
            container_to_build_args(c, cnt, args, lambda path: False)
        self.assertEqual(str(cm.exception), "Dockerfile not found in ./subdir")

    def test_additional_contexts(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["additional_contexts"] = ["ctx_a=../a", "ctx_b=docker://image"]
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                "-f",
                "Containerfile",
                "-t",
                "new-image",
                "--build-context=ctx_a=../a",
                "--build-context=ctx_b=docker://image",
                "--no-cache",
                ".",
            ],
        )

    def test_build_args_from_compose_and_cli(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["args"] = ["FOO=1", "BAR=2"]
        args = get_minimal_args()
        args.build_arg = ["BAZ=3"]

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                "-f",
                "Containerfile",
                "-t",
                "new-image",
                "--no-cache",
                "--build-arg",
                "FOO=1",
                "--build-arg",
                "BAR=2",
                "--build-arg",
                "BAZ=3",
                ".",
            ],
        )

    def test_build_ulimits(self) -> None:
        c = create_compose_mock()

        cnt = get_minimal_container()
        cnt["build"]["ulimits"] = {"nofile": {"soft": 1024, "hard": 2048}, "nproc": 65535}
        args = get_minimal_args()

        args = container_to_build_args(c, cnt, args, lambda path: True)
        self.assertEqual(
            args,
            [
                "-f",
                "Containerfile",
                "-t",
                "new-image",
                "--ulimit",
                "nofile=1024:2048",
                "--ulimit",
                "nproc=65535",
                "--no-cache",
                ".",
            ],
        )
