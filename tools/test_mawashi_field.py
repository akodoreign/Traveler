"""Run python tools/test_mawashi_field.py with an idle game to exercise castle belt access."""
import json
import os
from pathlib import Path

import playbot
import mawashi_quest as mq


def check_fit():
    import human_fit as hf
    import numpy as np

    bank = "native_chara/sumai"
    joints = {part["name"] for part in hf.motion(bank)}
    assert len(joints) == 50
    for shape in ("plain", "cords", "cords_m", "grand"):
        model = hf.Mesh(hf.read(f"resource/native_tailoring/mawashi_{shape}.mdl"))
        weights = model.weights()
        assert np.all(model.stream[hf.WEIGHT].sum(axis=1) == 255)
        assert all(name in joints for i, name in enumerate(model.bones) if weights[:, i].any())
        # Frame 602 is flat on the clay. A hanging skirt joint would leave
        # the cords at standing height, above the wrestler's chest.
        pos = model.stream[hf.POSITION].astype(float)
        # The upper-right atlas tile was the old painted arm and cuff.
        uv = model.stream[hf.UV][np.unique(model.faces[0])]
        assert not np.any((uv[:, 0] > .5) & (uv[:, 1] < .25)), shape
        assert not any(name.startswith(("hand", "fore")) and weights[:, i].any()
                       for i, name in enumerate(model.bones)), shape
        if shape == "cords_m":
            assert pos[:, 1].max() < 68, "Duplicate torso on the men's kit"
        waist = (pos[:, 1] >= 39) & (pos[:, 1] < 64) & (np.abs(pos[:, 2]) < 13)
        for frame in (590, 602, 637):
            flat = hf.skin(pos[waist], weights[waist], model.bones, hf.frame(bank, frame))
            assert np.max(flat[:, 1]) < 26, (shape, frame, np.max(flat[:, 1]))
    from build_mawashi import ITEMS, shoulder_mask
    for name in ("shared_female", "side_grandmother_soft_body"):
        actor = hf.Mesh(hf.read(f"resource/native_human/{name}.mdl"))
        mask = hf.read(f"resource/native_human/under/sumai_shoulders~{name}.tri")
        assert mask == shoulder_mask(name)
        before = actor.faces[1]
        after = actor.under(mask).faces[1]
        assert np.array_equal(after[:len(before)], before)
        seam = actor.points[after[len(before):]]
        assert seam[..., 1].min() > 76
        assert all(np.any(side * seam[..., 2] > 6) for side in (-1, 1))
    for belt in ITEMS:
        parts = hf.game_person("trav_shizue", {"body": belt})
        assert parts[0]["under"].endswith("sumai_shoulders~shared_female.tri")
    print("Passed four fitted belts on the Sumai rig and both underarm joins.")


def main():
    check_fit()
    repo = Path(__file__).resolve().parents[1]
    os.chdir(repo)
    game = repo / "_tools/rpgcobo-tool"
    maps = json.loads((game / "project/data/map.json").read_bytes())
    for i, rival in enumerate(mq.RIVALS):
        event, = [e for e in maps[rival["map"]]["event"].values() if e.get("mawashi") == i]
        assert event["page"][0]["cmdblock"][0]["code"] == "W = ::Rokugan.mawashiReady();"
        assert event["page"][1]["cmdblock"][0]["code"] == f"::Rokugan.mawashiRival( this, {i}, true);"
    name = "mawashi_field"
    probe = repo / "tools/test_mawashi_field.sk"
    wear = game / "tmp/bot/mawashi_field_wear.sk"
    wear.parent.mkdir(parents=True, exist_ok=True)
    wear.write_text('local p = ::Rokugan.mawashiHer(); p.setEquip( 3, RPGObject.create( "A211"));\n'
                    'printf( "[BELTTEST] wearing %S\\n", ::Rokugan.mawashiWorn().id);\n')
    steps = ["wait 2000", "talkto 46 36", "wait 5900", "talkto 46 36", "wait 5400",
             "evalf " + str(probe), "vars G499", "warp M565 96 22", "wait 9700", "vars G2583 G1231",
             "shot bag", "evalf " + str(wear), "wait 800", "goto 96 22 2000", "until G1231 180000",
             "wait 5000", "vars G499 G1231 G2583", "shot after"]
    playbot.launch(name, "M511", 46, 33, steps, vars_="G491", lv="30", choice="2,2", lead="P103",
                   extra=["mini fin", "minishot " + name], secs=250, fast=True, hidden=True, quiet=True)
    log = (repo / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    before, after = log.split("[BELTTEST] wearing A211")
    assert "[BELTTEST] PASS" in before and "BOT var G2583 = 0" in before
    assert before.count("mawashi: got A211") == 1 and before.count("CHOICE 2: Not now.") == 2
    assert "sees her" not in before and "Ikoma Daigoro sees her" in after
    assert "BOT var G1231 = 1" in after and after.count("mawashi: got A212") == 1
    assert "BOT finished" in after and "Exception in thread" not in log
    print("Passed six prompt gates, steward gift, eight outfits, bag check and Kitchen Mawashi win.")


if __name__ == "__main__":
    main()
