import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import handbook_report as hr


class HandbookReport(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def render(self, layout, change=lambda c: None):
        c = json.loads(hr.read(ROOT / "examples" / layout / "report.json"))
        change(c)
        hr.write(self.d / "p" / "report.json", json.dumps(c))
        return hr.build(self.d / "p")

    def test_layouts_round_trip(self):
        for layout in hr.LAYOUTS:
            with self.subTest(layout):
                hr.write(self.d / "o.html", self.render(layout))
                self.assertEqual(hr.verify(self.d / "o.html"), 0)

    def test_null_is_unverified(self):
        self.assertIn("<td>未驗證</td>", self.render("handbook"))

    def test_text_is_escaped(self):
        self.assertIn("&lt;script&gt;x", self.render("guide", lambda c: c.update(lead="<script>x")))

    def test_bad_input_rejected(self):
        bad = [("handbook", lambda c: c["sections"][2]["blocks"][1]["rows"].append(["x"])),
               ("handbook", lambda c: c["sections"][0]["blocks"].append({"type": "tabs"})),
               ("reference", lambda c: c["entries"][0].update(group="none"))]
        for layout, change in bad:
            with self.subTest(layout), self.assertRaises(SystemExit):
                self.render(layout, change)

    def test_extract_refuses_overwrite(self):
        hr.write(self.d / "x.html", self.render("guide"))
        with self.assertRaises(SystemExit):
            hr.extract(self.d / "x.html", self.d / "p")

    @unittest.skipUnless(os.environ.get("SAMPLE_HTML"), "SAMPLE_HTML not set")
    def test_samples(self):
        for f in os.environ["SAMPLE_HTML"].split(os.pathsep):
            with self.subTest(f):
                self.assertEqual(hr.verify(f), 0)


if __name__ == "__main__":
    unittest.main()
