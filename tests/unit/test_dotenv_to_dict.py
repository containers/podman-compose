# SPDX-License-Identifier: GPL-2.0

import os
import tempfile
import threading
import unittest

from podman_compose import dotenv_to_dict


class TestDotenvToDict(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp_dir.cleanup)
        self.path = os.path.join(self.tmp_dir.name, ".env")

    def test_regular_file(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("FOO=bar\n")

        self.assertEqual(dotenv_to_dict(self.path), {"FOO": "bar"})

    @unittest.skipUnless(hasattr(os, "mkfifo"), "named pipes are not supported")
    def test_named_pipe(self) -> None:
        os.mkfifo(self.path)

        def write_to_pipe() -> None:
            # open() for writing waits until a reader opens the pipe.
            # Here, the reader is dotenv_to_dict() in the main thread.
            with open(self.path, "w", encoding="utf-8") as f:
                f.write("FOO=bar\n")

        writer = threading.Thread(target=write_to_pipe, daemon=True)
        writer.start()

        self.assertEqual(dotenv_to_dict(self.path), {"FOO": "bar"})
        writer.join(timeout=5)

    def test_directory(self) -> None:
        os.mkdir(self.path)

        self.assertEqual(dotenv_to_dict(self.path), {})

    def test_missing_path(self) -> None:
        self.assertEqual(dotenv_to_dict(self.path), {})
