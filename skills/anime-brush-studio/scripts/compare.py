"""Build an offline, pixel-aligned proof from a user-selected set of same-aspect images."""

import base64
import json
import argparse
from pathlib import Path
from PIL import Image


def build(config, output):
    spec = json.loads(config.read_text(encoding="utf-8-sig"))
    data = []
    for label, path in spec["images"].items():
        source = config.parent / path
        with Image.open(source) as im:
            w, h = im.size
            if im.format not in ("PNG", "JPEG"):
                raise ValueError("Use a PNG or JPEG")
            if data and abs(w / h - ratio) > 0.001:
                raise ValueError("Align all images before comparing")
            ratio = w / h
            mime = Image.MIME[im.format]
        data.append(
            [label, "data:" + mime + ";base64," + base64.b64encode(source.read_bytes()).decode()]
        )
    if len(data) < 2:
        raise ValueError("Need at least two images")
    # All regions use the last image's pixel coordinates.
    regions = {"全图": [0, 0, w, h], **spec.get("regions", {})}
    for x, y, rw, rh in regions.values():
        if min(x, y) < 0 or min(rw, rh) <= 0 or x + rw > w or y + rh > h:
            raise ValueError("Region outside image")
    obj = dict(
        title=spec["title"], note=spec.get("note", ""), images=data, regions=regions, width=w
    )
    template = Path(__file__).with_name("compare.html").read_text(encoding="utf8")
    with output.open("x", encoding="utf8") as out:
        out.write(template.replace("/*DATA*/", json.dumps(obj).replace("<", r"\u003c")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    build(args.config, args.output)
