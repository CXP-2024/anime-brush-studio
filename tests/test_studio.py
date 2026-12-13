import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

SKILL = Path(__file__).resolve().parents[1] / "skills" / "anime-brush-studio"
sys.path.insert(0, str(SKILL / "scripts"))
import brushes as brush
from compare import build


class StudioTest(unittest.TestCase):
    def setUp(self):
        brush.Z = 2
        brush.ops.clear()
        brush.layer("detail")

    def test_pressure_and_scale(self):
        brush.ink("111111", 1.5, "1 2 20 50|4 8 18 25")
        self.assertEqual(len(brush.ops), 2)
        name, stroke = brush.ops[0]
        self.assertEqual((name, stroke["size"]), ("detail", 3))
        pts = stroke["points"]
        self.assertEqual((pts[0]["x"], pts[-1]["y"]), (2, 100))
        self.assertGreater(pts[len(pts)//2]["pressure"], pts[-1]["pressure"])

    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            brush.ink("ffffff", 1, "1 2 3")

    def test_edge_tool_sync(self):
        for path in ("scripts/check_edge.py", "references/edge-review.md"):
            self.assertEqual((SKILL / path).read_text("utf8"),
                             (SKILL.parents[1] / path).read_text("utf8"))

    def test_proof(self):
        with TemporaryDirectory() as tmp:
            config = Path(tmp) / "spec.json"
            dest = Path(tmp) / "proof.html"
            Image.new("RGB", (20, 40)).save(config.parent / "a.png")
            config.write_text(json.dumps(dict(title="</script>", images=dict(A="a.png", B="b.png"))))
            Image.new("RGB", (40, 20)).save(config.parent / "b.png")
            with self.assertRaises(ValueError):
                build(config, dest)
            Image.new("RGB", (40, 80)).save(config.parent / "b.png")
            build(config, dest)
            html = dest.read_text("utf8")
            self.assertEqual(html.count("</script>"), 1)
            self.assertEqual(html.count("data:image/png;base64,"), 2)
            with self.assertRaises(FileExistsError):
                build(config, dest)
