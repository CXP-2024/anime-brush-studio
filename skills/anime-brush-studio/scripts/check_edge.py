"""Read-only check for a narrow bright rim outside a dark outline."""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from PIL import Image


def dip(line, contrast, width):
    # A rising edge, a narrow dark trough, and a return to a light fill.
    for i in range(2, len(line) - 2):
        high = line[i]
        if high - min(line[max(0, i-width):i]) < contrast:
            continue
        for j in range(i+1, min(i+width+1, len(line)-1)):
            low = line[j]
            if high-low >= contrast and max(line[j+1:j+width+1])-low >= contrast:
                return i
    return None


def scan(image, box, side="left", contrast=32, width=6, run=8):
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h, contrast, width, run) < 1 or x+w > image.width or y+h > image.height:
        raise ValueError("Invalid limits or ROI outside the image")
    crop = image.crop((x,y,x+w,y+h)).convert("RGBA")
    if crop.getchannel("A").getextrema()[0] != 255:
        raise ValueError("Use an opaque export for this ROI")
    pix = crop.convert("L").load()
    vert = side in ("top", "bottom")
    length, count = (h,w) if vert else (w,h)
    if length < 5 or count < run:
        raise ValueError("Region too small for this direction or run")
    def xy(i, k):
        if side in ("right", "bottom"):
            i = length-1-i
        return (k,i) if vert else (i,k)
    hits, streak = [], []
    for k in range(count+1):
        i = None if k == count else dip([pix[xy(j,k)] for j in range(length)], contrast, width)
        if i is None or (streak and abs(streak[-1][0]-i)>2):
            if len(streak) >= run:
                xs, ys = zip(*(xy(*point) for point in streak))
                hits.append(dict(box=[x+min(xs),y+min(ys),x+max(xs)+1,y+max(ys)+1], lines=len(streak)))
            streak = []
        if i is not None:
            streak.append((i,k))
    return hits


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--roi",type=int,nargs=4,required=True,metavar=("X","Y","W","H"))
    p.add_argument("--side",choices=("left","right","top","bottom"),default="left")
    p.add_argument("--contrast",type=int,default=32)
    p.add_argument("--width",type=int,default=6)
    p.add_argument("--run",type=int,default=8)
    a = p.parse_args()
    def check(image):
        return scan(image, a.roi, a.side, a.contrast, a.width, a.run)
    try:
        if a.file.suffix.lower()==".kra":
            with ZipFile(a.file) as z, z.open("mergedimage.png") as f, Image.open(f) as image:
                hits = check(image)
        else:
            with Image.open(a.file) as image:
                hits = check(image)
    except (OSError, ValueError, KeyError, BadZipFile) as exc:
        p.error(str(exc))
    print(json.dumps(dict(file=a.file.name,roi=a.roi,side=a.side,status="review" if hits else "no_match",hits=hits)))
    return int(bool(hits))


if __name__ == "__main__":
    raise SystemExit(main())
