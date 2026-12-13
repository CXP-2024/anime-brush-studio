import unittest
from PIL import Image
from scripts.check_edge import scan


class EdgeTest(unittest.TestCase):
    def frame(self, row, repeats=12):
        im = Image.new("L", (len(row), repeats))
        im.putdata(row * repeats)
        return im

    def test_clean(self):
        self.assertEqual(scan(self.frame([50,50,65,135,212,217,218,220]), (0,0,8,12)), [])

    def test_four_directions(self):
        im = self.frame([50,50,50,190,207,206,206,150,174,221,222,223])
        for side, op in zip(("left","right","top","bottom"), (None,0,5,6)):
            with self.subTest(side=side):
                src = im if op is None else im.transpose(op)
                self.assertEqual(scan(src,(0,0,12,12),side)[0]["lines"],12)

    def test_short_rim(self):
        im = self.frame([50,50,50,190,207,206,206,150,174,221,222,223])
        im.paste(50,(0,6,12,12))
        self.assertFalse(scan(im,(0,0,12,12)))
        self.assertEqual(scan(im,(0,0,12,12),run=6)[0]["lines"],6)

    def test_invalid(self):
        for im in [Image.new("RGBA",(10,10)),Image.new("RGB",(9,9))]:
            with self.assertRaises(ValueError):
                scan(im,(0,0,10,10))
