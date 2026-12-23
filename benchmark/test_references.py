"""Offline regression tests for retrieval, visual decisions and multi-round coverage."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import acquire
import decide
import plates
import scout

ROLE = dict(role="merge", need="Show the two input branches joining before prediction",
            patterns=["pipeline"], topics=["spatial"], terms=["privateword"],
            concepts=[["spatial", "tissue"], ["multimodal", "multi-omics"]],
            cues=["fusion"], public_terms=["multimodal"], avoid=["excluded"])
SAMPLE = dict(id="a", doi="10/demo", title="Tissue multimodal fusion",
              sec="hero", pat="pipeline", status="approved", path="untrusted.jpg")


class ReferencesTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = scout.Shards(self.folder, offline=True)

    def cache(self, key, **values):
        p = self.folder / key
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(values), encoding="utf8")

    def test_validate_before_lookup(self):
        with patch.object(self.source, "load") as fetch:
            for r in [dict(ROLE, topics=["my-study"]), dict(ROLE, patterns=["../path"]),
                      dict(ROLE, public_terms=["secret-02"]), dict(ROLE, need=" ")]:
                with self.assertRaises(ValueError):
                    scout.retrieve({"roles": [r]}, self.source)
            with self.assertRaises(ValueError):
                scout.retrieve({"roles": [ROLE, ROLE]}, self.source)
            fetch.assert_not_called()

    def test_cache_miss_and_privacy(self):
        with patch.object(scout, "urlopen") as net:
            data = scout.retrieve({"roles": [ROLE]}, self.source, deep=True)
            net.assert_not_called()
        self.assertFalse(data["items"])
        self.assertEqual(set(data["requests"]), {"terms/mu.json", "topics/spatial.json",
                                                  "facets/hero-pat-pipeline.json"})
        for row in data["requests"].values():
            self.assertEqual(row["status"], "failed")
            self.assertTrue(row["url"].startswith(scout.ROOT))
            self.assertNotIn("privateword", row["url"])
            self.assertNotIn("multimodal", row["url"])

    def test_structure_distinct_concepts_and_doi(self):
        items = [dict(SAMPLE, id="b", doi="10/b", title="Spatial tissue"),
                 dict(SAMPLE, id="c", doi="10/c", pat="multipanel"),
                 dict(SAMPLE, id="d", doi="10/d", title="Tissue EXCLUDED"),
                 dict(SAMPLE, id="e", doi="10/e", sec="results"),
                 dict(SAMPLE, id="f", doi="10/DEMO", title="Tissue"), SAMPLE]
        self.cache("topics/spatial.json", topic="spatial", items=items)
        self.cache("facets/hero-pat-pipeline.json", items=[SAMPLE])
        rows = scout.retrieve({"roles": [ROLE]}, self.source)["items"]
        self.assertEqual([r["id"] for r in rows], ["a", "b", "c"])
        self.assertEqual([r["breakdown"]["concepts"] for r in rows], [30, 15, 30])
        self.assertEqual(rows[0]["status"], "candidate")
        self.assertNotIn("path", rows[0])
        self.assertEqual(len(rows[0]["shards"]), 2)

    def test_bounded_doc_search(self):
        self.cache("terms/mu.json", terms={"multimodal": [202, 211, 606, -1, 0.5, "no"]},
                   chunk_size=200)
        self.cache("docs/01.json", items=[dict(SAMPLE, doc=211), dict(SAMPLE, doc=223, id="else", doi="10/b")])
        result = scout.retrieve({"roles": [ROLE]}, self.source, deep=True, max_chunks=1)
        self.assertEqual([r["id"] for r in result["items"]], ["a"])
        self.assertNotIn("docs/03.json", result["requests"])

    def test_continue_past_previous_attempt_and_preserve_empty_roles(self):
        url = "https://ars.els-cdn.com/content/image/demo.jpg"
        sample = self.folder / "reference.png"
        Image.new("RGB", (460, 260), "navy").save(sample)
        previous = self.folder / "previous.json"
        previous.write_text(json.dumps({"items": [{"img": url, "attempts": [{"status": "failed"}]}]}))
        data = {"items": [dict(SAMPLE, role="merge", img=url)],
                "roles": [dict(role="merge"), dict(role="empty")]}
        src = self.folder / "candidates.json"
        src.write_text(json.dumps(data))
        out = self.folder / "batch"
        args = ["acquire", str(src), "--after", str(previous), "--out", str(out),
                "--local", "merge=" + str(sample)]
        with patch.object(sys, "argv", args), patch.object(acquire, "download") as network:
            acquire.main()
            network.assert_not_called()
        plates.build(out / "review.json", out / "board", anchor=sample)
        board = json.loads((out / "board" / "plates.json").read_text(encoding="utf8"))
        self.assertEqual(board["items"][1]["reason"], "previous round")
        choices = decide.template(board, "key")
        self.assertEqual(decide.ledger(board, "key", choices)["reported_originals"], 0)
        self.assertEqual(len(choices["decisions"]), 1)
        note = choices["decisions"][0]
        note.update(decision="use", observed="solid navy", avoid="full bleed", borrow="color")
        result = decide.ledger(board, "key", choices)
        self.assertEqual(result["unfilled_roles"], ["empty"])
        self.assertEqual(result["decisions"][0]["origin"]["filename"], sample.name)

    def test_reject_stale_missing_or_incomplete_notes(self):
        board = {"items": [dict(role="merge", code="R001", plate_status="ready"),
                           dict(role="merge", code="R002", plate_status="failed")]}
        choices = decide.template(board, "key")
        with self.assertRaises(ValueError):
            decide.ledger(board, "changed", choices)
        note = choices["decisions"][0]
        note.update(decision="use", observed="joined features", avoid="other panels")
        with self.assertRaises(ValueError):
            decide.ledger(board, "key", choices)
        note.update(code="R002", borrow="merge")
        with self.assertRaises(ValueError):
            decide.ledger(board, "key", choices)

    def test_mixed_batches_deduplicate_by_pixels_not_code(self):
        def report(key, pixels, target):
            board = {"roles": [{"role": "a"}, {"role": "b"}],
                     "items": [dict(role="a", code="R001", plate_status="ready", pixel_sha256=pixels)]}
            choices = decide.template(board, key)
            choices["decisions"][0].update(role=target, decision="use", observed="grid",
                                           borrow="alignment", avoid="fill")
            return decide.ledger(board, key, choices)
        a = report("first", "image1", "a")
        b = report("second", "image2", "b")
        result = decide.combine([a, b, report("third", "image1", "b")])
        self.assertEqual(result["distinct_used"], 2)
        self.assertEqual(result["reported_originals"], 2)
        self.assertEqual(result["unfilled_roles"], [])
        self.assertEqual([x["batch"] for x in result["decisions"]], [1, 2, 3])
        with self.assertRaises(ValueError):
            decide.combine([a, a])


if __name__ == "__main__":
    unittest.main()
