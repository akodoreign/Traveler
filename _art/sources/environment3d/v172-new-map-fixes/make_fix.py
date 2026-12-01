"""Staged (unpublished) fix for the M653 legacy-save gate: saves that finished the Phoenix finale before v171 (G701 true)
never ran the trial lead-in that sets G1731/G1730, so M574 #85# -> M653 stays shut forever. Adds a catch-up page to
M297 #17# (same trigger, reqs G701 true and G1731 false) that replays only the trial lead-in of the v171 finale, and a
map marker beat for that state. Inputs are the exact v171 files; outputs go to staged-fix/out/ (never into the install)."""
import copy, hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = Path(r"C:\Users\akodo\.copilot\session-state\b9a277d1-6c5f-4825-8df3-98228d9630e8\files\v171-install\_tools\rpgcobo-tool\project")
SRC_MAP, SRC_MK = R / "data" / "map.json", R / "plugin" / "rokugan" / "RokuganMarkerData.sk"
REL = {"map.json": "data/map.json", "RokuganMarkerData.sk": "plugin/rokugan/RokuganMarkerData.sk"}
OUT = HERE / "out"
# loose files the v171 commit omitted (untracked in the release worktree) that RokuganTrial.sk loads: identical copies in
# the release worktree, the review profile and the Council staging; taken from the review profile that passed S-01
PROFILE = Path(r"C:\Users\akodo\.copilot\session-state\b9a277d1-6c5f-4825-8df3-98228d9630e8\files\approved-traveler-integration\profiles\traveler-review\project")
ADD = {"phoenix_trial.json": ("resource/trial/phoenix_trial.json", "6741eef337584aab455ee538141b64f2cc40589196d64bdb4af2b769e911dfe5"),
       "trial_lantern_off.png": ("resource/efx/battleui/trial_lantern_off.png", "a6f3c26c9abcdda4bcdaad6943ada248f55772bdcda6d37a4079606bed32bb7a"),
       "trial_lantern_on.png": ("resource/efx/battleui/trial_lantern_on.png", "84723913d25dee3ac053381e84cebaa37ae14e05f698a1e6167a4ac813432164")}
LEAD_IN_FIRST = "Later. The harbour wall of the coast town"
MK_ANCHOR = '::Rokugan.MK_BEATS.append(["M653",28.0,4.5,[["G1733","==",false],["G1730","==",true]]]);'
MK_ADD = '\n::Rokugan.MK_BEATS.append(["M297",40.0,8.5,[["G1731","==",false],["G701","==",true]]]);\t//\tpre-v171 saves: the trial lead-in'

def sha(b): return hashlib.sha256(b).hexdigest()

def build():
    raw = SRC_MAP.read_bytes(); m = json.loads(raw)
    if json.dumps(m, indent=2, ensure_ascii=False).encode("utf-8") != raw: raise SystemExit("map.json serializer mismatch")
    pages = m["M297"]["event"]["#17#"]["page"]
    if len(pages) != 2: raise SystemExit("M297 #17# already has %d pages" % len(pages))
    p1 = pages[1]; block = p1["cmdblock"][0]["cmdblocks"][0]
    start = next(i for i, c in enumerate(block) if (c.get("text") or "").startswith(LEAD_IN_FIRST))
    lead = copy.deepcopy(block[start:])
    if not (lead[-1].get("cmd") == "cmd_compute" and lead[-1].get("lvar") == "G1227"): raise SystemExit("unexpected objective layout")
    if not any(c.get("lvar") == "G1731" for c in lead): raise SystemExit("lead-in lacks G1731")
    # only move the objective on from the v170 finale value; a later objective stays where it is
    # a pre-v171 save still on Haruki's road (lead P104; pathBegin swaps the lead and zeroes G1227 on a new road) gets the
    # trial objective, whatever the v170 finale/#96# left (224 or 211); G1230 true keeps M297 #96# (G1230 false & G698
    # true, already true here) from replacing it with the road-marker objective before the trial, as it cannot in v171.
    # Another traveler's road keeps its own objective.
    lead[-1] = {"cmd": "cmd_script", "desc": "SCRIPT", "code": 'local m0 = ::rpgstat.members[0]; if( m0 && m0.dataid == "P104"){ ::rpgvar["G1227"] = 246; ::rpgvar["G1230"] = true; }'}
    p2 = {k: copy.deepcopy(v) for k, v in p1.items() if k not in ("cmdblock", "reqs")}
    p2["memo"] = "pre-v171 save catch-up: trial lead-in"
    p2["reqs"] = [{"lvar": "G701", "op": "==", "rvar": True}, {"lvar": "G1731", "op": "==", "rvar": False}]
    p2["cmdblock"] = lead
    pages.append(p2)
    # v171's own finale (page 1) leaves 246 with G1230 false and G698 true, so the next touch of M297 #96# (84,15) replaces
    # the trial objective with 211 (reproduced in m653-new); mark #96# done right after the 246 objective, as page 2 does
    if not (block[-1].get("lvar") == "G1227" and block[-1].get("rvar") == 246): raise SystemExit("page 1 objective layout changed")
    block.append({"cmd": "cmd_compute", "lvar": "G1230", "op": "=", "rvar": True})
    # the catch-up lets a pre-v171 save that already moved on (G1227 211 after the M297 road-marker beat, or 0+ on a
    # later traveler's road) reach the trial; its verdict must not overwrite that objective. 246 is the only value the
    # lead-in leaves (natural run, or a catch-up from 224), so the post-trial objective moves on only from there.
    def guard247(cs):
        for i, c in enumerate(cs):
            if c.get("cmd") == "cmd_compute" and c.get("lvar") == "G1227" and c.get("rvar") == 247:
                # a v171 save whose finale objective was already replaced by #96# (211, Haruki leading) also moves on
                fix211 = {"cmd": "cmd_if", "reqs": [{"lvar": "G1227", "op": "==", "rvar": 211}], "cmdblocks": [[{"cmd": "cmd_script", "desc": "SCRIPT",
                          "code": 'local m0 = ::rpgstat.members[0]; if( m0 && m0.dataid == "P104"){ ::rpgvar["G1227"] = 247; }'}]]}
                cs[i:i + 1] = [{"cmd": "cmd_if", "reqs": [{"lvar": "G1227", "op": "==", "rvar": 246}], "cmdblocks": [[c]]}, fix211]; return 1
            for b in c.get("cmdblocks") or []:
                if guard247(b): return 1
        return 0
    if not guard247(m["M653"]["event"]["#16#"]["page"][1]["cmdblock"]): raise SystemExit("M653 #16# G1227=247 not found")
    out_map = json.dumps(m, indent=2, ensure_ascii=False).encode("utf-8")
    mk = SRC_MK.read_bytes().decode("utf-8")
    if mk.count(MK_ANCHOR) != 1: raise SystemExit("marker anchor not unique")
    out_mk = mk.replace(MK_ANCHOR, MK_ANCHOR + MK_ADD).encode("utf-8")
    OUT.mkdir(exist_ok=True)
    (OUT / "map.json").write_bytes(out_map); (OUT / "RokuganMarkerData.sk").write_bytes(out_mk)
    for name, (rel, want) in ADD.items():
        b = (PROFILE / rel).read_bytes()
        if sha(b) != want: raise SystemExit(f"{rel}: unexpected source bytes")
        if (R / rel).exists(): raise SystemExit(f"{rel} already in v171")
        (OUT / name).write_bytes(b)
    rec = {"status": "staged only - not published", "install_relative": {**REL, **{n: r for n, (r, _) in ADD.items()}},
           "src_sha256": {"map.json": sha(raw), "RokuganMarkerData.sk": sha(SRC_MK.read_bytes())},
           "out_sha256": {"map.json": sha(out_map), "RokuganMarkerData.sk": sha(out_mk), **{n: w for n, (_, w) in ADD.items()}},
           "added_files_absent_in_v171": sorted(ADD),
           "change": {"M297 #17#": "page 2 added (trigger %s, reqs G701==true & G1731==false): %d commands copied from page 1's "
                                   "trial lead-in (index %d on); objective G1227=246 (+G1230 true) only while Haruki (P104) leads" % (p2.get("trigger"), len(lead), start),
                      "M297 #17# page 1": "G1230=true appended after the finale's 246 objective so M297 #96# cannot replace it with 211",
                      "M653 #16#": "post-trial objective G1227=247 only from 246, or from 211 while Haruki (P104) leads (v171 saves where #96# already replaced 246); no overwrite of another road's objective",
                      "RokuganMarkerData.sk": MK_ADD.strip(),
                      "added": "resource/trial/phoenix_trial.json + two trial lantern sprites: RokuganTrial.sk:23 throws on the missing JSON, so the M653 trial (G1733) cannot run in v171"}}
    (OUT / "fix-manifest.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec

if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
