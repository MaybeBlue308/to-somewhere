"""Render diagram/<name>.dot|.puml to diagram/<name>.png with the techdocs engine (same DPI, font, style).

Run inside techdocs-env:local with the tool mounted at /workspace/tool and the workspace at
/workspace/project. Arguments are file names inside diagram/.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/tool/tech-docs/scripts")
from techdocs import config as C, diagrams as D  # noqa: E402

cfg = C.Config(Path("/workspace/project/input/docs.config.yaml"))
ddir = cfg.path_of("diagrams")
rc = 0
for name in sys.argv[1:]:
    src = ddir / name
    try:
        out = D.render(cfg, src)
    except D.DiagramError as exc:
        print(f"FAIL {name}: {exc}")
        rc = 1
        continue
    dst = ddir / (src.stem + ".png")
    shutil.copyfile(out, dst)
    print(f"OK   {name} -> {dst.name}")
sys.exit(rc)
