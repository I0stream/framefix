"""Synthetic signalling tests only. No screens, Steam sessions or LAN listeners."""
import ipaddress
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from share import Pair, Endpoint, last_ipad, certificate


class Cast(unittest.TestCase):
    def setUp(self):
        self.pair = Pair()
        self.pair.peer = ipaddress.ip_address("192.168.42.11")
        self.pair.url = "test"

    def test_interlock(self):
        with TemporaryDirectory() as folder:
            log = Path(folder) / "test"
            start = b"Streaming started to iPad at 192.168.42.11:5555"
            for data in (b"", start, start + b"\nStopped VR stream\n" + start):
                log.write_bytes(data)
                with self.assertRaises(RuntimeError):
                    last_ipad(log)
            log.write_bytes(start + b"\nStopped VR stream")
            self.assertEqual(last_ipad(log), self.pair.peer)
            self.assertIsNotNone(certificate(folder, self.pair.peer))

    def test_only_confirmed_peer(self):
        class Server:
            local = False
            peer = self.pair.peer
        for address in ("127.0.0.1", "192.168.42.10", "192.168.42.11"):
            self.assertEqual(Endpoint.verify_request(Server(), None, (address, 0)),
                             address == str(self.pair.peer))

    def test_roles_and_single_use(self):
        p = self.pair
        self.assertIsNone(p.exchange(False, "/poll", p.host, ""))
        self.assertIsNone(p.exchange(True, "/offer", p.pin, "offer"))
        viewer = p.exchange(False, "/offer", p.pin, "offer")["token"]
        self.assertIsNone(p.exchange(False, "/offer", p.pin, "other"))
        self.assertEqual(p.exchange(True, "/poll", p.host, "")["offer"], "offer")
        self.assertIsNone(p.exchange(False, "/answer", viewer, "other"))
        p.exchange(True, "/answer", p.host, "reply")
        self.assertEqual(p.exchange(False, "/poll", viewer, ""), {"answer": "reply"})
        p.exchange(False, "/connected", viewer, "")
        self.assertTrue(p.connected.is_set())
        p.exchange(True, "/stop", p.host, "")
        self.assertTrue(p.done.is_set())
        self.assertIsNone(p.exchange(False, "/poll", viewer, ""))

    def test_five_digit_pairing(self):
        with patch("share.secrets.randbelow", return_value=42) as draw:
            pair = Pair()
        draw.assert_called_once_with(100000)
        self.assertEqual(pair.pin, "00042")
        self.assertIsNone(pair.exchange(False, "/offer", "42", "offer"))
        self.assertIsNone(pair.exchange(False, "/offer", "00000042", "offer"))
        self.assertIn("token", pair.exchange(False, "/offer", "00042", "offer"))

    def test_lockout(self):
        for _ in range(5):
            self.assertIsNone(self.pair.exchange(False, "/offer", "wrong", "sdp"))
        self.assertTrue(self.pair.done.is_set())


if __name__ == "__main__":
    unittest.main()
