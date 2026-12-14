"""Stage runner and live-canvas micro-pass engine. Works only with a dedicated offscreen Krita session."""

import json
import os
import shutil
import sys
from pathlib import Path
from krita_agent import Config
from krita_agent.interface import AgentTools
from brushes import *
import brushes


def setup(scale):
    if scale <= 0:
        raise ValueError("positive scale required")
    brushes.Z = scale


def _connect(timeout=180):
    sid = os.environ["ABS_INSTANCE"]
    api = AgentTools(Config.load(instance_id=sid, timeout=timeout), caller_cwd=Path.cwd())

    def call(key, **kw):
        return api.call("krita_" + key, dict(session_id="default", **kw))

    status = call("ping")
    if (
        status["instance_id"] != sid
        or status["qpa_platform"] != "offscreen"
        or status.get("preview_visible")
        or status.get("native_preview_visible")
    ):
        raise RuntimeError("Require dedicated offscreen Krita instance with preview disabled")
    return call, status


def _validate_ops(plan_ops):
    if not plan_ops:
        raise ValueError("empty plan")
    for _, cmd in plan_ops:
        if "update" in cmd:
            continue
        if (
            cmd.get("dispatch_mode") != "engine_stroke"
            or not (0 < cmd.get("opacity", 0) <= 1)
            or not (0 < cmd.get("size", 0) < 1000)
            or not (1 < len(cmd.get("points", ())) <= 10000)
        ):
            raise ValueError(f"Invalid stroke command: {cmd!r}")


def render(name, base=None, size=None, paper="#fffafa", above=None):
    call, status = _connect(timeout=120)
    if status.get("document_name"):
        raise RuntimeError("Require empty dedicated offscreen instance for render()")
    _validate_ops(ops)
    dest = Path(name).resolve()
    dest.mkdir()
    (dest / "plan.json").write_text(
        json.dumps(
            dict(
                parent=str(base) if base else None,
                paper=None if base else paper,
                size=size,
                scale=brushes.Z,
                ops=ops,
                above=above or {},
            ),
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    if base:
        call("doc_open", path=str(Path(base, "art.kra").resolve()), mode="paint")
    else:
        call(
            "doc_create",
            width=size[0],
            height=size[1],
            fill_color=paper,
            name="Studio",
            resolution_ppi=300,
        )
    try:
        call("record_start", output_dir=str(dest / "replay"), substrokes=True, max_substrokes=3)
        active = None
        for i, (label, cmd) in enumerate(ops):
            if "update" in cmd:
                call("layer_update", name=label, **cmd["update"])
                continue
            if label != active:
                print(i, label, flush=True)
                anchor = (above or {}).get(label)
                if anchor:
                    call("layer_create", name=label, placement="above", reference_layer=anchor)
                else:
                    call("layer_create", name=label, placement="top")
                active = label
            call("stroke", **cmd)
        call("record_stop")
        for ext in ("kra", "png"):
            call("doc_save", path=str(dest / ("art." + ext)), copy_only=ext == "png")
    finally:
        call("doc_close", force=True)
    print("saved", name, len(ops), flush=True)
    ops.clear()


def execute(
    stage,
    tag,
    group,
    label,
    *,
    clip=False,
    new=False,
    base=None,
    size=None,
    paper="#ffffff",
    seal=False,
    anchor=None,
    under=None,
    check_only=None,
):
    """Live-canvas micro-pass commit inside a dedicated offscreen Krita session.

    Keeps the active document open in RAM across incremental micro-passes within a stage,
    creates semantic layer groups with optional clipping-mask paint layers (inherit_alpha=clip),
    and exports an instant copy-only PNG snapshot per pass (`passes/<tag>/art.png`) so the artist
    agent can inspect 2x/4x crops after every few strokes before painting the next micro-layer.
    Pass `seal=True` (or `seal='close'`) on the final pass of a stage to stop recording and seal
    `<stage>/art.kra` + `<stage>/art.png`.
    """
    root = Path.cwd().resolve()
    step = (root / "passes" / tag).resolve()
    dest = (root / stage).resolve()
    if not step.is_relative_to(root) or not dest.is_relative_to(root):
        raise ValueError("Stage and pass paths must remain inside the current working directory")
    if step.exists():
        raise FileExistsError(f"Pass already exists: {step}")
    _validate_ops(ops)
    dry = ("--check" in sys.argv) if check_only is None else bool(check_only)
    print(stage, tag, group, label, len(ops), "ops", flush=True)
    if dry:
        ops.clear()
        return

    call, status = _connect(timeout=200)
    live_marker = root / "live-stage.txt"
    if base or (size and not dest.exists()):
        if dest.exists():
            raise FileExistsError(f"Stage already exists: {dest}")
        if base and not (root / base / "art.kra").is_file():
            raise FileNotFoundError(f"Base KRA not found: {root / base / 'art.kra'}")
        dest.mkdir(parents=True)
        if base:
            if status.get("document_name"):
                if not live_marker.is_file() or live_marker.read_text(encoding="utf-8").strip() != base:
                    raise RuntimeError(f"Open document does not match expected base stage {base!r}")
                if call("record_status").get("active"):
                    raise RuntimeError("Previous stage recording is still active")
            else:
                call("doc_open", path=str((root / base / "art.kra").resolve()), mode="paint")
            base_size = size
        else:
            if status.get("document_name"):
                raise RuntimeError("Cannot create a new blank document while another document is open")
            call(
                "doc_create",
                width=size[0],
                height=size[1],
                fill_color=paper,
                name="Studio",
                resolution_ppi=300,
            )
            base_size = list(size)
        call("record_start", output_dir=str(dest / "replay"), substrokes=True, max_substrokes=3)
        plan = dict(parent=base, scale=brushes.Z, size=base_size, passes=[], pid=status["pid"], phase=stage)
    else:
        plan = json.loads((dest / "plan.json").read_text(encoding="utf-8"))
        if not status.get("document_name") or status["pid"] != plan["pid"] or (dest / "art.kra").exists():
            raise RuntimeError(f"Live session mismatch or stage already sealed: {stage}")
        if not call("record_status").get("active"):
            raise RuntimeError(f"Recording is not active for open stage: {stage}")

    step.mkdir(parents=True)
    spec = dict(
        stage=stage,
        pass_id=tag,
        group=group,
        label=label,
        clip=clip,
        new=new,
        anchor=anchor,
        under=under,
        ops=ops,
    )
    (step / "plan.json").write_text(json.dumps(spec, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    for target, cmd in ops:
        if "update" in cmd:
            call("layer_update", name=target, **cmd["update"])
    if new:
        extra = dict(placement="top")
        if anchor:
            extra = dict(placement="above", reference_layer=anchor)
        elif under:
            extra = dict(placement="below", reference_layer=under)
        call("layer_create", name=group, layer_type="group", **extra)
    call(
        "layer_create",
        name=label,
        layer_type="paint",
        placement="inside",
        reference_layer=group,
        inherit_alpha=clip,
    )
    for i, (_, cmd) in enumerate(ops):
        if "update" not in cmd:
            call("stroke", **cmd)
        if i > 0 and not i % 80:
            print(i, flush=True)

    if seal:
        call("record_stop")
        call("doc_save", path=str(dest / "art.kra"), copy_only=False)
    call("doc_save", path=str(step / "art.png"), copy_only=True)
    plan["passes"].append(tag)
    (dest / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if seal:
        shutil.copyfile(step / "art.png", dest / "art.png")
        live_marker.write_text(stage, encoding="utf-8")
        if seal == "close":
            call("doc_close", force=True)
    print("saved", tag, "sealed" if seal else "open", flush=True)
    ops.clear()
