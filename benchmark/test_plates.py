"""Offline contact sheet tests. Run with python -m unittest discover -s benchmark."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "plates.py"


@unittest.skipUnless(Image, "Pillow is optional")
class Plates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.out = self.root / "sheets"

    def run_cli(self, rows, *args, expected=0):
        manifest = self.data / "review.json"
        manifest.write_text(json.dumps({"items": rows, "topic": "test"}), encoding="utf-8-sig")
        cmd = [sys.executable, "-B", str(SCRIPT), str(manifest), "--out", str(self.out), *args]
        proc = subprocess.run(cmd, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        if expected == 2:
            self.assertNotIn("Traceback", proc.stderr)
            return
        self.assertIn("plates.json", proc.stdout)
        report = json.loads((self.out / "plates.json").read_text(encoding="utf8"))
        self.assertEqual(report["topic"], "test")
        for name in report["sheets"]:
            self.assertIn(name, proc.stdout)
            with Image.open(self.out / name) as page:
                page.verify()
        return report

    def test_pixels_roles_provenance_and_anchor(self):
        im = Image.new("RGB", (96, 96), "white")
        im.paste("navy", (0, 0, 48, 96))
        im.save(self.data / "a.png", compress_level=0)
        im.save(self.data / "copy.png", compress_level=9)
        im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(self.data / "b.png")
        rows = [{"id": "A", "role": "layout", "path": "a.png", "doi": "fixture"},
                {"id": "A2", "role": "palette", "path": str(self.data / "copy.png")},
                {"id": "B", "role": "组织", "path": "b.png"}]
        report = self.run_cli(rows, "--anchor", "data/a.png")
        self.assertEqual(report["unique_images"], 2)
        a, copy, b = report["items"]
        self.assertEqual((a["doi"], copy["id"], copy["role"]), ("fixture", "A2", "palette"))
        self.assertEqual((a["code"], copy["code"], b["code"]), ("R001", "R001", "R002"))
        self.assertEqual(copy["plate_status"], "duplicate")
        self.assertTrue(b["role_label"].isascii())
        self.assertEqual(a["visual"]["similarity"]["heuristic"], 1)
        self.assertLess(b["visual"]["similarity"]["layout"], 1)
        self.assertEqual(b["visual"]["similarity"]["palette"], 1)

    def test_bad_inputs_survive_empty_report(self):
        (self.data / "bad.jpg").write_bytes(b"broken")
        rows = [{"id": i, "role": "flow", "path": path, "status": "upstream"}
                for i, path in enumerate([None, "absent.jpg", "bad.jpg",
                                          "https://example.invalid/a.jpg", "//example.invalid/a.jpg"])]
        report = self.run_cli(rows, expected=1)
        self.assertEqual(report["sheets"], [])
        self.assertEqual([r["plate_status"] for r in report["items"]],
                         ["missing", "missing", "failed", "failed", "failed"])
        self.assertTrue(all(r["status"] == "upstream" and not r["code"] for r in report["items"]))

    def test_pagination_and_no_anchor(self):
        rows = [{"id": "skipped", "role": "comparison", "reason": "403"}]
        for i in range(7):
            Image.new("RGBA", (30+i, 30), (0, 0, 0, 0)).save(self.data / f"{i}.png")
            rows.append({"id": str(i), "role": "layout", "path": f"{i}.png"})
        report = self.run_cli(rows)
        self.assertEqual(report["sheets"], ["plate-01.png", "plate-02.png"])
        last = report["items"][-1]
        self.assertEqual(last["sheet"], "plate-02.png")
        self.assertNotIn("similarity", last["visual"])
        self.assertEqual(sum(last["visual"]["ink_8x8"]), 0)

    def test_refuse_overwriting_input(self):
        self.out.mkdir()
        target = self.out / "plate-01.png"
        Image.new("RGB", (40, 40), "red").save(target)
        original = target.read_bytes()
        self.run_cli([{"id": "input", "role": "layout", "path": "../sheets/plate-01.png"}], expected=2)
        self.assertEqual(target.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
