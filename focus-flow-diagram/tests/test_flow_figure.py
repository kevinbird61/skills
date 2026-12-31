import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from flow_figure import Figure


class FlowFigure(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def bad(self, change=lambda f: None):
        f = Figure(700, 200)
        f.node("a", 20, 50, 200, 90, "A", "說明")
        f.node("b", 450, 50, 200, 90, "B")
        f.arrow("M220 95 H444")
        change(f)
        return f.save(self.d / "x")["bad"]

    def test_example_builds_clean(self):
        r = subprocess.run([sys.executable, str(ROOT / "examples" / "two_layer.py"), str(self.d)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        xml.dom.minidom.parse(str(self.d / "two_layer.svg"))
        self.assertTrue((self.d / "two_layer.png").read_bytes().startswith(b"\x89PNG"))

    def test_clean_figure_passes(self):
        self.assertEqual(self.bad(), [])

    def test_layout_defects_are_reported(self):
        cases = {
            "canvas: ": lambda f: f.text(690, 180, "超出畫布"),
            "box: ": lambda f: f.text(120, 130, "很長的說明" * 5, box="a"),
            "overlap: ": lambda f: (f.text(330, 180, "標籤一"), f.text(340, 180, "標籤二")),
            "nodes: ": lambda f: f.node("c", 600, 100, 90, 80, "C"),
            "wire: ": lambda f: f.text(330, 101, "壓線"),
            "wire-node: ": lambda f: f.arrow("M10 60 H440"),
        }
        for kind, change in cases.items():
            with self.subTest(kind):
                self.assertTrue([b for b in self.bad(change) if b.startswith(kind)])

    def test_empty_figure_is_not_a_pass(self):
        self.assertTrue(Figure(100, 100).save(self.d / "e")["bad"])

    def test_text_is_escaped_and_ids_unique(self):
        f = Figure(300, 200)
        f.node("a", 10, 10, 200, 90, "<b>&")
        self.assertIn("&lt;b&gt;&amp;", f.svg())
        with self.assertRaises(ValueError):
            f.node("a", 10, 110, 200, 80, "x")


if __name__ == "__main__":
    unittest.main()
