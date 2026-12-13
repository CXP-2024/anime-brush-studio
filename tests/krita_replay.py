"""Additional integration checks in the Krita MCP virtual environment."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/anime-brush-studio/scripts"))
from finish import check_reopen, lineage


class ReplayTest(unittest.TestCase):
    def test_rounding(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.png"
            image = Image.new("RGBA", (8, 8), (120, 120, 120, 255))
            image.save(path)
            bundle = SimpleNamespace(initial={"rgba_sha256": "test"}, read_base=lambda _: image)
            image.putpixel((0, 0), (119, 121, 120, 255))
            with self.assertRaises(ValueError):
                check_reopen(path, bundle, 0)
            self.assertEqual(check_reopen(path, bundle, 1)["changed_pixels"], 1)
            for pixel in [(120, 120, 120, 254), (122, 120, 120, 255)]:
                image.putpixel((0, 0), pixel)
                with self.assertRaises(ValueError):
                    check_reopen(path, bundle, 1)

    def test_invalid_parent(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "plan.json").write_text('{"parent":"."}')
            for start in [".", ".."]:
                with self.assertRaises(ValueError):
                    lineage(start, root)


if __name__ == "__main__":
    unittest.main()
