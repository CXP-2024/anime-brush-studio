"""Fast read-only local crop & zoom inspector for micro-pass visual review.

Examples:
  python inspect_crop.py passes/c05/art.png views --ref-width 1200 --crop eyes=440,350,320,145,4
  python inspect_crop.py passes/d12/art.png views --regions regions.json face eyes fringe
"""

import argparse
import json
from pathlib import Path
from PIL import Image


def parse_crop(spec):
    if "=" not in spec:
        raise ValueError(f"Expected name=x,y,w,h[,zoom], got {spec!r}")
    name, vals = spec.split("=", 1)
    parts = [float(v) for v in vals.split(",")]
    if len(parts) == 4:
        parts.append(1.0)
    if len(parts) != 5 or parts[2] <= 0 or parts[3] <= 0 or parts[4] <= 0:
        raise ValueError(f"Invalid crop geometry: {spec!r}")
    return name.strip(), tuple(parts)


def crop_views(image_path, out_dir, crops, *, ref_width=None, prefix=None):
    src = Path(image_path).resolve()
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    stem = prefix or src.parent.name or src.stem
    written = []
    with Image.open(src) as im:
        scale = (im.width / float(ref_width)) if ref_width else 1.0
        for name, (x, y, w, h, zoom) in crops.items():
            box = (
                max(0, round(x * scale)),
                max(0, round(y * scale)),
                min(im.width, round((x + w) * scale)),
                min(im.height, round((y + h) * scale)),
            )
            if box[2] <= box[0] or box[3] <= box[1]:
                raise ValueError(f"Empty crop box for {name!r}: {box}")
            view = im.crop(box)
            out_w, out_h = max(1, round(w * zoom)), max(1, round(h * zoom))
            if (out_w, out_h) != view.size:
                view = view.resize((out_w, out_h), Image.Resampling.LANCZOS)
            out_path = dest / f"{stem}-{name}.png"
            view.save(out_path)
            written.append(out_path)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Source PNG to crop")
    parser.add_argument("out_dir", type=Path, help="Output directory for zoomed views")
    parser.add_argument("--ref-width", type=float, default=None, help="Study coordinate width (auto-scales to image pixels)")
    parser.add_argument("--prefix", type=str, default=None, help="Filename prefix (defaults to parent dir name)")
    parser.add_argument("--regions", type=Path, default=None, help="JSON mapping region names to [x, y, w, h, zoom]")
    parser.add_argument("--crop", action="append", default=[], help="Inline region spec: name=x,y,w,h[,zoom]")
    parser.add_argument("select", nargs="*", help="Region names to export from --regions (defaults to all)")
    args = parser.parse_args()

    crops = {}
    if args.regions:
        data = json.loads(args.regions.read_text(encoding="utf-8"))
        names = args.select or list(data.keys())
        for name in names:
            vals = data[name]
            if len(vals) == 4:
                vals = [*vals, 1.0]
            crops[name] = tuple(float(v) for v in vals)
    for spec in args.crop:
        name, geom = parse_crop(spec)
        crops[name] = geom
    if not crops:
        parser.error("Provide --crop and/or --regions")
    for p in crop_views(args.image, args.out_dir, crops, ref_width=args.ref_width, prefix=args.prefix):
        print(p)


if __name__ == "__main__":
    main()
