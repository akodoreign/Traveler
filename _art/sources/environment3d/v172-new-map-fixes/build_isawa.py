"""Isolated rebuild of the installed M795/M796 rock finish (refine_isawa_ridges.py) against the v171 scenery index.
Mode 'repro' = original recipe unchanged (must reproduce the packed v171 models); mode 'edge' = edge-smoothing variant."""
import hashlib, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
WT = Path(r"C:\Users\akodo\.copilot\repos\copilot-worktrees\Traveler\akodoreign-laughing-chainsaw")
LIVE = Path(r"C:\Users\akodo\.copilot\session-state\b9a277d1-6c5f-4825-8df3-98228d9630e8\files\v171-install\_tools\rpgcobo-tool")
ENV = WT / "_art/sources/environment3d"
mode = sys.argv[1]
sys.argv = [sys.argv[0], str(WT), str(LIVE)]
for p in (ENV / "isawa-mountain/phoenix-overland", ENV / "isawa-mountain", ENV):
    sys.path.insert(0, str(p))
import stage
stage.LIVE = LIVE
import refine_isawa_ridges as refine
out = HERE / mode
if out.exists(): shutil.rmtree(out)
refine.ROOT = out
refine.OVERLAY = out / "overlay/resource/native_environment"
(refine.OVERLAY / "tex").mkdir(parents=True)
for png in (HERE / "active-ref/resource/native_environment/tex").glob("isawa_*.png"):
    shutil.copyfile(png, refine.OVERLAY / "tex" / png.name)
if mode == "edge":
    import edge_variant
    edge_variant.install(refine)
refine.stage_refinement()
ref = HERE / "active-ref/resource/native_environment"
rep = {}
for f in sorted(refine.OVERLAY.rglob("*")):
    if f.is_file() and not f.name.startswith("isawa_"):
        r = ref / f.relative_to(refine.OVERLAY)
        rep[f.relative_to(refine.OVERLAY).as_posix()] = {"sha": hashlib.sha256(f.read_bytes()).hexdigest()[:16], "size": f.stat().st_size,
            "same_as_v171": r.exists() and r.read_bytes() == f.read_bytes()}
print(json.dumps(rep, indent=1))
(out / "compare.json").write_text(json.dumps(rep, indent=1))
