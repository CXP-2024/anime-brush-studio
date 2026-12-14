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
        for path in ("scripts/check_edge.py", "references/review.md"):
            self.assertEqual((SKILL / path).read_bytes(),
                             (SKILL.parents[1] / path).read_bytes())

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

    def test_study_coordinates_and_scale(self):
        from atelier import Study
        page = Study(-10, 20)
        self.assertEqual(page.xy(4, 30), (14, 10))
        page.axis = 5
        self.assertEqual(page.xy(4, 30), (16, 10))
        page.shape('ffeeff', '4 30 7 32 9 29', '232123', curve=False)
        edge = brush.ops[-1][1]['points']
        self.assertEqual(edge[0], edge[-1])
        self.assertEqual((edge[0]['x'], edge[0]['y']), (32, 20))
        page.axis = None
        page.oval('ff88aa', 14, 33, 5, 3)
        self.assertGreater(len(brush.ops), 2)

    def test_study_bad_geometry(self):
        from atelier import Study
        page = Study()
        with self.assertRaises(ValueError):
            page.shape('aaddff','1 1 2 2')
        with self.assertRaises(ValueError):
            page.strand('3 7 4 8', '112233', '010204', 'aaaaff', '000000')
        with self.assertRaises(ValueError):
            page.oval('ffffff', 1, 1, 0, 2)

    def test_lock_cannot_silently_target_previous_fringe(self):
        with self.assertRaises(ValueError):
            brush.lock("detail")
        brush.dot("453251", 12, 13, 3)
        with self.assertRaises(ValueError):
            brush.lock("old detail")
        brush.lock("detail")
        brush.air("9185a1", 6, "3 4 7 8")
        brush.lock("detail", False)
        self.assertEqual(brush.ops[1][1], {"update": {"alpha_locked": True}})
        self.assertFalse(brush.ops[-1][1]["update"]["alpha_locked"])

    def test_curves_sharp_corner_and_variable_width_bands(self):
        pts = brush.curves("0 0 10 0 ! 10 10", step=5.0)
        self.assertEqual(pts[0], (0.0, 0.0))
        self.assertEqual(pts[-1], (10.0, 10.0))
        self.assertIn((10.0, 0.0), pts)
        brush.tip("442255", "10 10 1 20 20 6 ! 30 15 0.5", opacity=0.88)
        brush.veil("664477", "10 10 2 30 30 5")
        brush.bloom("ffccd5", "10 10 8 40 20 12")
        self.assertEqual(len(brush.ops), 3)
        self.assertEqual(brush.ops[0][1]["preset_name"], brush.pens[0])
        self.assertEqual(brush.ops[1][1]["preset_name"], brush.pens[3])
        self.assertEqual(brush.ops[2][1]["preset_name"], brush.pens[8])
        brush.ops.clear()
        brush.mass("ffeeee", "0 0 20 0 ! 20 20 0 20", gap=1.5)
        self.assertGreaterEqual(len(brush.ops), 2)

    def test_inspect_crop_helper(self):
        from inspect_crop import crop_views, parse_crop
        name, geom = parse_crop("eye=10,10,20,10,2")
        self.assertEqual((name, geom), ("eye", (10.0, 10.0, 20.0, 10.0, 2.0)))
        with TemporaryDirectory() as tmp:
            src = Path(tmp) / "p01" / "art.png"
            src.parent.mkdir()
            Image.new("RGB", (100, 100), (240, 230, 250)).save(src)
            out = crop_views(src, Path(tmp) / "views", {"eye": (10, 10, 20, 10, 2)}, ref_width=50)
            self.assertEqual(len(out), 1)
            with Image.open(out[0]) as zoomed:
                self.assertEqual(zoomed.size, (40, 20))

    def test_execute_dry_run_validation(self):
        import types
        # Stub krita_agent so studio.execute dry-run validation works without Krita MCP installed
        ka = types.ModuleType("krita_agent")
        ka.Config = object
        ki = types.ModuleType("krita_agent.interface")
        ki.AgentTools = object
        prev_ka, prev_ki = sys.modules.get("krita_agent"), sys.modules.get("krita_agent.interface")
        sys.modules["krita_agent"] = ka
        sys.modules["krita_agent.interface"] = ki
        try:
            sys.modules.pop("studio", None)
            import studio
            brush.tip("221133", "5 5 1 15 15 4")
            with TemporaryDirectory() as tmp:
                old_cwd = Path.cwd()
                try:
                    import os
                    os.chdir(tmp)
                    studio.execute("01-test", "t01", "G . Group", "G01 . Pass", clip=True, check_only=True)
                finally:
                    os.chdir(old_cwd)
            self.assertEqual(len(brush.ops), 0)
        finally:
            if prev_ka is None:
                sys.modules.pop("krita_agent", None)
            else:
                sys.modules["krita_agent"] = prev_ka
            if prev_ki is None:
                sys.modules.pop("krita_agent.interface", None)
            else:
                sys.modules["krita_agent.interface"] = prev_ki
