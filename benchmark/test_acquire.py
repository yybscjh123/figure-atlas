"""Offline tests for the reference acquisition step. Run with unittest."""
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import acquire as mod

BASE = "https://ars.els-cdn.com/content/image/"
URL = BASE + "a.jpg"
HD = BASE + "b.jpg"
ROW = {"id": "paper1", "role": "overview", "doi": "10.123/demo", "img": URL, "hd": HD}


def png(size=(320, 240)):
    out = BytesIO()
    Image.new("RGB", size, "red").save(out, format="PNG")
    return out.getvalue()


class AcquireTest(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.out = Path(t.name)

    def run_case(self, rows, **kwargs):
        report = mod.acquire(rows, self.out, **kwargs)
        self.assertEqual(json.loads((self.out / "review.json").read_text(encoding="utf8")), report)
        return report["items"]

    def test_no_bypass(self):
        for code in [301, 403, 429]:
            with patch.object(mod, "download", side_effect=[
                    HTTPError(URL, code, "blocked", {}, None), png()]) as f:
                a, b, c = self.run_case([ROW, ROW, dict(ROW, img=HD, id="ok")])
                self.assertEqual(a["attempts"][0]["reason"], f"HTTP {code}")
                self.assertEqual(len(a["attempts"]), 1)
                self.assertTrue(b["attempts"][0]["cached"])
                self.assertEqual(c["resolved_url"], HD)
                self.assertEqual(f.call_count, 2)

    def test_retry_corrupt_or_small(self):
        for bad in (b"not pixels", png((120, 120)), png()[:-50]):
            with patch.object(mod, "download", side_effect=[bad, png()]):
                a, = self.run_case([ROW])
                self.assertEqual([x["status"] for x in a["attempts"]], ["failed", "downloaded"])
                self.assertEqual(a["doi"], ROW["doi"])
                self.assertEqual((self.out / a["path"]).read_bytes(), png())
                self.assertEqual(a["resolved_url"], HD)
                self.assertNotIn("inspected", a)

    @patch.object(mod, "download", return_value=png())
    def test_deduplicate_and_limit(self, f):
        a, b, c, d, e = self.run_case(
            [ROW, dict(ROW, img=HD), ROW, dict(ROW, role="detail"), dict(ROW, role="detail")],
            attempts=2, per_role=2)
        self.assertEqual(a["status"], "downloaded")
        self.assertEqual(b["duplicate_of"], a["id"])
        self.assertEqual(c["reason"], "budget")
        self.assertEqual(d["path"], a["path"])
        self.assertEqual(e["status"], "duplicate")
        self.assertEqual(f.call_count, 2)

    @patch.object(mod, "download")
    def test_offline_local(self, f):
        p = self.out / "fixture.png"
        p.write_bytes(png())
        a, b = self.run_case([dict(ROW, path="untrusted")], local=[("style", p)], offline=True)
        self.assertEqual(a["status"], "local")
        self.assertEqual(a["role"], "style")
        self.assertEqual(b["status"], "offline")
        self.assertNotIn("path", b)
        f.assert_not_called()

    @patch.object(mod, "build_opener")
    def test_host_check(self, opener):
        for url in ["file:///local.png", URL.replace("https", "http"), "https://localhost/x.jpg",
                    "https://ars.els-cdn.com.bad/content/image/x.png", BASE + "../foo.png",
                    URL + "?auth=foo", "https://user@ars.els-cdn.com/content/image/a.jpg"]:
            with self.assertRaises(ValueError):
                mod.download(url, 1)
        with patch.object(mod, "getproxies", return_value={}), patch.object(
                mod.socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("127.0.0.1", 443))]):
            with self.assertRaises(ValueError):
                mod.download(URL, 1)
        opener.assert_not_called()

    @patch.object(mod, "check_url")
    @patch.object(mod, "build_opener")
    def test_html_and_oversized(self, opener, check):
        response = MagicMock()
        opener.return_value.open.return_value.__enter__.return_value = response
        response.headers.get_content_type.return_value = "text/html"
        with self.assertRaisesRegex(ValueError, "text/html"):
            mod.download(URL, 1)
        response.headers.get_content_type.return_value = "image/png"
        response.headers.get.return_value = str(mod.MAX_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "too large"):
            mod.download(URL, 1)
        response.headers.get.return_value = "0"
        response.read1.return_value = b"12345"
        with patch.object(mod, "MAX_BYTES", 4), self.assertRaisesRegex(ValueError, "too large"):
            mod.download(URL, 1)


if __name__ == "__main__":
    unittest.main()
