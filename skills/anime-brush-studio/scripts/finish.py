"""Validate the chosen stage branch and export a time lapse without editing source stages."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile
from xml.etree import ElementTree
from PIL import Image, ImageChops
from krita_agent.recording import RecordingBundle, image_hash
from krita_agent.replay import _join


def lineage(last, root):
    """Base paths in the plan are relative to the drawing working directory."""
    parts = []
    stage = (root / last).resolve()
    while True:
        if not stage.is_relative_to(root) or stage in parts:
            raise ValueError(f"Cycle or out-of-workspace base: {stage}")
        if parts and not (stage / "plan.json").exists() and (stage / "art.kra").is_file():
            with ZipFile(stage / "art.kra") as kra, kra.open("mergedimage.png") as data, Image.open(
                data
            ) as im:
                if (
                    image_hash(im.convert("RGBA"))
                    != RecordingBundle(parts[-1] / "replay").initial["rgba_sha256"]
                ):
                    raise ValueError("External base differs from start of recording")
            return parts[::-1]
        parts.append(stage)
        plan = json.loads((stage / "plan.json").read_text(encoding="utf-8"))
        if not plan["parent"]:
            return parts[::-1]
        stage = (root / plan["parent"]).resolve()


def check_art(stage):
    with ZipFile(stage / "art.kra") as kra:
        bad = kra.testzip()
        if bad:
            raise ValueError(f"Corrupt KRA member: {bad}")
        xml = ElementTree.fromstring(kra.read("maindoc.xml"))
        layers = [node.get("name") for node in xml.iter() if node.get("nodetype") == "paintlayer"]
        with kra.open("mergedimage.png") as stream, Image.open(stream) as image:
            digest = image_hash(image.convert("RGBA"))
    with Image.open(stage / "art.png") as png:
        if image_hash(png.convert("RGBA")) != digest:
            raise ValueError(f"KRA and PNG differ in {stage}")
        size = png.size
    return digest, size, layers


def check_reopen(previous_png, bundle, budget):
    with Image.open(previous_png) as image:
        before = image.convert("RGBA")
    after = bundle.read_base(bundle.initial)
    if before.size != after.size:
        raise ValueError("Document size changed on reopen")
    channels = ImageChops.difference(before, after).split()
    maximum = [channel.getextrema()[1] for channel in channels]
    changed = ImageChops.lighter(channels[0], ImageChops.lighter(channels[1], channels[2]))
    count = sum(changed.histogram()[1:])
    if max(maximum) > 1 or maximum[3] or count > budget:
        raise ValueError(f"Discontinuous recording: {count} pixels, max RGBA delta {maximum}")
    return dict(
        changed_pixels=count,
        max_rgba_delta=maximum,
        budget=budget,
        base_hash=bundle.initial["rgba_sha256"],
    )


def verify(parts, budget=0):
    records = []
    previous = None
    for part in parts:
        digest, size, layers = check_art(part)
        bundle = RecordingBundle(part / "replay")
        reopen = None
        if previous and bundle.initial["rgba_sha256"] != previous:
            reopen = check_reopen(parts[len(records) - 1] / "art.png", bundle, budget)
        if bundle.manifest["final_rgba_sha256"] != digest:
            raise ValueError(f"Recording differs from image at {part.name}")
        previous = digest
        records.append(
            dict(
                stage=str(part.relative_to(Path.cwd())),
                size=size,
                rgba=digest,
                reopen=reopen,
                operations=bundle.manifest["recorded_operations"],
                layers=layers,
            )
        )
    return records


def encode(recording, file, seconds, fps, ffmpeg):
    cli = Path(sys.executable).with_name("krita-agent.exe" if os.name == "nt" else "krita-agent")
    env = dict(os.environ)
    env["PATH"] = str(ffmpeg.parent) + os.pathsep + env["PATH"]
    subprocess.run(
        [
            str(cli),
            "video-export",
            "--recording-dir",
            str(recording),
            "--output-path",
            str(file),
            "--framing",
            "tight",
            "--show-cursor",
            "--fps",
            str(fps),
            "--target-duration-s",
            str(seconds),
            "--no-verify",
        ],
        env=env,
        check=True,
    )
    result = subprocess.run(
        [
            str(ffmpeg),
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(file),
            "-progress",
            "pipe:1",
            "-map",
            "0:v:0",
            "-f",
            "null",
            "-",
        ],
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    info = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if info.get("progress") != "end" or int(info["frame"]) <= 0:
        raise ValueError("No complete video stream")
    return dict(frames=int(info["frame"]), duration_s=float(info["out_time_us"]) / 1e6)


def finish():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--ffmpeg", type=Path)
    parser.add_argument(
        "--reopen-budget",
        type=int,
        default=0,
        help="Max changed pixels per reopened stage (RGB delta <=1, alpha identical)",
    )
    args = parser.parse_args()
    ffmpeg = args.ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg or not Path(ffmpeg).is_file():
        parser.error("Supply --ffmpeg with a local FFmpeg executable")
    parts = lineage(args.stage, Path.cwd())
    dest = args.dest.resolve()
    records = verify(parts, args.reopen_budget)
    dest.mkdir(parents=True)
    recording = dest / "replay"
    if len(parts) == 1:
        # MCP 0.6.0 moves the input directory when joining a single segment.
        shutil.copytree(parts[0] / "replay", recording)
    else:
        _join([p / "replay" for p in parts], recording)
    last = None
    for _, _, projection, _ in RecordingBundle(recording).projections():
        last = projection
    if last is None or image_hash(last) != records[-1]["rgba"]:
        raise ValueError("Decoded final frame differs from final KRA")
    for ext in ("png", "kra"):
        shutil.copyfile(parts[-1] / ("art." + ext), dest / ("art." + ext))
    video = encode(
        recording, dest / "timelapse.mp4", args.seconds, args.fps, Path(ffmpeg).resolve()
    )
    (dest / "verification.json").write_text(
        json.dumps(dict(stages=records, video=video), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("Verified", len(parts), "stages", len(records[-1]["layers"]), "paint layers", video)


if __name__ == "__main__":
    finish()
