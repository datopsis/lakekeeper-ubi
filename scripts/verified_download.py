"""HTTPS artifact acquisition: three transient attempts; never admit unchecked bytes."""

import hashlib
import http.client
from pathlib import Path
import ssl
import time
import urllib.error
import urllib.request


class HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise ValueError("Only HTTPS redirects are admitted")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verified_download(url, digest, destination, size=None):
    destination = Path(destination)
    destination.unlink(missing_ok=True)
    if not url.startswith("https://"):
        raise ValueError("Only HTTPS inputs are admitted")
    for attempt in range(3):
        try:
            with urllib.request.build_opener(HTTPSRedirect()).open(url, timeout=120) as response:
                data = response.read()
                expected_size = size if size is not None else response.headers.get("Content-Length")
                if expected_size is not None and len(data) != int(expected_size):
                    raise ValueError(f"Size mismatch: {url}")
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ValueError(f"Digest mismatch: {url}")
            destination.write_bytes(data)
            print(f"Verified download: {len(data)} bytes; SHA-256 {digest}")
            return
        except urllib.error.HTTPError as error:
            if error.code != 429 and not 500 <= error.code <= 599:
                raise
        except ssl.SSLCertVerificationError:
            raise
        except urllib.error.URLError as error:
            if isinstance(error.reason, ssl.SSLCertVerificationError):
                raise
        except (TimeoutError, ConnectionError, http.client.IncompleteRead):
            pass
        if attempt == 2:
            raise ValueError(f"Download failed after three transient attempts: {url}")
        time.sleep(2 ** attempt)


if __name__ == "__main__":
    import sys
    verified_download(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
