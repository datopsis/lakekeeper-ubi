"""Transient retries, integrity and cleanup without network access."""

import hashlib
import http.client
import io
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verified_download import verified_download


class DownloadTests(unittest.TestCase):
    def test_retry_only_transient_errors_and_verify_every_result(self):
        payload = b"verified bytes"
        digest = hashlib.sha256(payload).hexdigest()
        for error in [TimeoutError(), ConnectionResetError(), urllib.error.URLError("connection"),
                      http.client.IncompleteRead(b"part"),
                      *[urllib.error.HTTPError("https://test", c, "error", {}, None)
                        for c in (429, 500, 502, 503, 599)]]:
            with self.subTest(error=error), tempfile.TemporaryDirectory() as work:
                response = Mock()
                response.__enter__ = Mock(return_value=response)
                response.__exit__ = Mock(return_value=False)
                response.read.return_value = payload
                response.headers = {"Content-Length": str(len(payload))}
                opener = Mock()
                opener.open.side_effect = [error, error, response]
                with patch("verified_download.urllib.request.build_opener", return_value=opener), \
                        patch("verified_download.time.sleep") as sleep:
                    path = Path(work) / "artifact"
                    verified_download("https://test", digest, path, len(payload))
                    self.assertEqual(path.read_bytes(), payload)
                    self.assertEqual(opener.open.call_count, 3)
                    self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])

    def test_other_http_errors_never_retry_and_stale_output_is_removed(self):
        for code in (400, 401, 403, 404, 408, 410, 422):
            with self.subTest(code=code), tempfile.TemporaryDirectory() as work:
                path = Path(work) / "artifact"
                path.write_bytes(b"old")
                opener = Mock()
                opener.open.side_effect = urllib.error.HTTPError("https://test", code, "error", {}, None)
                with patch("verified_download.urllib.request.build_opener", return_value=opener), \
                        patch("verified_download.time.sleep") as sleep:
                    with self.assertRaises(urllib.error.HTTPError):
                        verified_download("https://test", "0" * 64, path, 3)
                    self.assertFalse(path.exists())
                    sleep.assert_not_called()
                    self.assertEqual(opener.open.call_count, 1)

    def test_integrity_failure_after_retry_never_admits_or_retries(self):
        for size, digest in ((2, hashlib.sha256(b"bad").hexdigest()), (3, "0" * 64)):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as work:
                response = Mock()
                response.__enter__ = Mock(return_value=response)
                response.__exit__ = Mock(return_value=False)
                response.read.return_value = b"bad"
                opener = Mock()
                opener.open.side_effect = [TimeoutError(), response]
                path = Path(work) / "artifact"
                with patch("verified_download.urllib.request.build_opener", return_value=opener), \
                        patch("verified_download.time.sleep"):
                    with self.assertRaises(ValueError):
                        verified_download("https://test", digest, path, size)
                    self.assertFalse(path.exists())
                    self.assertEqual(opener.open.call_count, 2)

    def test_attempt_limit(self):
        with tempfile.TemporaryDirectory() as work:
            opener = Mock()
            opener.open.side_effect = TimeoutError()
            with patch("verified_download.urllib.request.build_opener", return_value=opener), \
                    patch("verified_download.time.sleep"):
                with self.assertRaisesRegex(ValueError, "three transient"):
                    verified_download("https://test", "0" * 64, Path(work) / "artifact", 3)
                self.assertEqual(opener.open.call_count, 3)
