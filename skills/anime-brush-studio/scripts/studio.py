"""Stage runner. Works only with a dedicated offscreen Krita session."""

import os
from pathlib import Path
from krita_agent import Config
from krita_agent.interface import AgentTools
from brushes import *
import brushes


def setup(scale):
    if scale <= 0:
        raise ValueError("positive scale required")
    brushes.Z = scale


def render(name, base=None, size=None, paper="#fffafa", above=None):
    sid = os.environ["ABS_INSTANCE"]
    api = AgentTools(Config.load(instance_id=sid, timeout=120), caller_cwd=Path.cwd())

    def call(key, **kw):
        return api.call("krita_" + key, dict(session_id="default", **kw))

    status = call("ping")
    if (
        status["instance_id"] != sid
        or status["qpa_platform"] != "offscreen"
        or status["document_name"]
        or status.get("preview_visible")
    ):
        raise RuntimeError("Require empty dedicated offscreen instance")
    if not ops:
        raise ValueError("empty plan")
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
        )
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
