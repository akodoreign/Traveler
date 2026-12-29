"""Photograph people up close in the game (for judging models, light and textures in the engine itself).
python -E tools/test_human_look.py [--map M101 --at 48,39] [--zoom 0.8] [--lead P107] [--name look]
-> _art/preview/bot/NAME/NAME_far.png, NAME_near.png, NAME_face.png"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import playbot  # noqa: E402

SCRIPT = """local st = ::rpgstage, vp = 12.0;
try{ vp = st.map.camwork["viewport"] || 12.0; }catch( ex){}
st.setCamerawork( { type = 1, target = %s, dzoom = vp * %s, fade = 200, easing = 2 });
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", default="M101")
    ap.add_argument("--at", default="48,39")
    ap.add_argument("--warp", default="", help="x,z on the finished map, instead of --at")
    ap.add_argument("--aim", default="0", help="the event the camera follows (default: the traveler)")
    ap.add_argument("--lead", default="P107")
    ap.add_argument("--party", default="")
    ap.add_argument("--name", default="look")
    ap.add_argument("--frames", action="store_true", help="count the frames drawn in four seconds (needs ::dbgframes++ in ShadowMap.performPass, SK3DRenderPass.sk)")
    ap.add_argument("--script", help="a script file to run before the pictures")
    a = ap.parse_args()
    out = os.path.join(HERE, "..", "_art", "preview", "bot", a.name)
    os.makedirs(out, exist_ok=True)
    steps = ["wait 2500"] + (["warp %s %s" % (a.map, a.warp.replace(",", " ")), "wait 2500"] if a.warp else []) + ["tap down", "wait 500", "shot %s_far" % a.name]
    for tag, frac in (("near", "0.72"), ("face", "0.88"), ("close", "0.93")):
        path = os.path.join(out, tag + ".sk")
        open(path, "w").write(SCRIPT % (a.aim, frac))
        steps += ["evalf " + os.path.abspath(path), "wait 700", "shot %s_%s" % (a.name, tag)]
    if a.frames:
        path = os.path.join(out, "frames.sk")
        open(path, "w").write("local t0 = skGetTime(), n = ::dbgframes;\nsleep( 4000);\n"
                              'printf( "[RT] BOT evalf frames a second: %d\\n", (::dbgframes - n) * 1000 / (skGetTime() - t0));\n')
        steps += ["evalf " + os.path.abspath(path)]
    if a.script:
        steps.insert(1, "evalf " + os.path.abspath(a.script))
    bx, bz = (int(v) for v in a.at.split(","))
    kept, timed = playbot.launch(a.name, a.map, *playbot.block(a.map, bx, bz), steps, lead=a.lead, party=a.party, secs=55.0,
                                 quiet=True)
    for ln in kept:
        if any(k in ln for k in ("evalf", "[RT] MIP", "rror", "xception")):
            print(ln[:200])
    print("--", "TIMED OUT" if timed else "finished")
    playbot.convert_shots(a.name, out)


if __name__ == "__main__":
    main()
