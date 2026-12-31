"""Run isolated battle pose checks through the game and capture proof frames."""
from pathlib import Path
import time
import subprocess


def probe(script, tag, gid, frames):
    marker = tag.upper()
    import engine_lock
    import playbot
    tool = Path(playbot.TOOL)
    out = Path(__file__).resolve().parents[1]/"_art"/"preview"/f"{tag}{gid}"
    out.mkdir(parents=True,exist_ok=True)
    for frame in frames:
        (tool/"tmp"/"rt_shot"/f"bot_{tag}_{frame}.raw").unlink(missing_ok=True)
    path = out/"engine.log"
    args = [str(tool/"rpgcobo.exe"), "-testplay", "-battle", "M001", str(gid), "-debuglv", "30",
            "-rtbot", f"evalf,../../tools/{script}.sk"]
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = subprocess.SW_HIDE
    with path.open("wb") as log:
        p = engine_lock.launch(args,cwd=tool,stdout=log,stderr=subprocess.STDOUT,startupinfo=info)
        try:
            end = time.monotonic()+90
            while p.poll() is None and time.monotonic()<end:
                text = path.read_text(errors="replace")
                if any(k in text for k in (f"[{marker}] COMPLETE",f"{marker} FAIL","AN ERROR"," threw","BOT finished","compile error","Exception in thread")):
                    time.sleep(.7)
                    break
                time.sleep(.25)
        finally:
            engine_lock.stop(p)
    text = path.read_text(errors="replace")
    for line in text.splitlines():
        if any(k in line for k in (marker,"CRIT PRESENT"," threw","ERROR","error:")):
            print(line[:200])
    assert all((tool/"tmp"/"rt_shot"/f"bot_{tag}_{k}.raw").is_file() for k in frames), path
    playbot.convert_shots(tag,str(out))
    assert f"[{marker}] COMPLETE" in text and "AN ERROR" not in text, path
    assert all((out/f"{tag}_{frame}.png").is_file() for frame in frames)
