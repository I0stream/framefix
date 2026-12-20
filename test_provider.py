import os
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

from provider import provider_status


class ProviderTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "framefix-provider.sock"
        env = patch.dict(os.environ, XDG_RUNTIME_DIR=directory.name)
        env.start()
        self.addCleanup(env.stop)

    def test_fallback(self):
        self.assertEqual(provider_status(), "offline")
        self.path.touch(mode=0o600)
        self.assertEqual(provider_status(), "offline")
        del os.environ["XDG_RUNTIME_DIR"]
        self.assertEqual(provider_status(), "offline")

    def exchange(self, reply, mode=0o600):
        requests = []
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
            server.bind(str(self.path))
            self.path.chmod(mode)
            server.listen()
            server.settimeout(1)

            def serve():
                with server.accept()[0] as client:
                    requests.append(client.recv(128))
                    if reply is None:
                        client.recv(1)  # Wait for the probe to time out and close.
                    else:
                        client.sendall(reply)

            if mode != 0o600:
                return provider_status()
            thread = threading.Thread(target=serve)
            thread.start()
            result = provider_status()
            thread.join(2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(requests, [b"STATUS/1"])
            self.path.unlink()
            return result

    def test_protocol(self):
        self.assertEqual(self.exchange(b"IDLE/1"), "idle")
        self.assertEqual(self.exchange(b"READY/1"), "ready")
        for reply in (b"READY/2", b"READY/1-extra", None):
            self.assertEqual(self.exchange(reply), "offline")
        self.assertEqual(self.exchange(b"READY/1", 0o666), "offline")
