"""Checks for Traveler music and ambience. Run python tools/test_world_audio.py."""
import json
from pathlib import Path
import re
import struct
import unittest
import wave

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
PLUGIN = PROJECT / "plugin/rokugan"


def vorbis_info(path):
    """Read actual Vorbis header and final PCM position, without external tools."""
    data = path.read_bytes()
    at = 0
    while at < len(data):
        assert data[at:at + 4] == b"OggS", path
        segments = data[at + 26]
        body = at + 27 + segments
        if not at:
            assert data[body:body + 7] == b"\x01vorbis", path
            channels, rate = struct.unpack_from("<BI", data, body + 11)
        end = bool(data[at + 5] & 4)
        frames = struct.unpack_from("<Q", data, at + 6)[0]
        at = body + sum(data[at + 27:body])
    assert end and at == len(data), path
    return channels, rate, frames


class WorldAudioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.music = json.loads((PROJECT / "resource/bgm.json").read_bytes())
        cls.sounds = json.loads((PROJECT / "resource/snd.json").read_bytes())
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())

    def test_runtime_files(self):
        # Only check the Traveler cues. Template resource packs can be absent in a source checkout.
        for code, entry in {**self.music, **self.sounds}.items():
            if not entry.get("wav", "").startswith(("/resource/bgm/rt_", "/resource/snd/rt_")):
                continue
            with self.subTest(code=code):
                path = PROJECT / entry["wav"].lstrip("/")
                info = entry["info"]
                if path.suffix == ".wav":
                    with wave.open(str(path)) as pcm:
                        self.assertEqual(info["format"], f"{8 * pcm.getsampwidth()}bit")
                        actual = pcm.getnchannels(), pcm.getframerate(), pcm.getnframes()
                        self.assertEqual(len(pcm.readframes(actual[2])), actual[0] * pcm.getsampwidth() * actual[2])
                else:
                    self.assertEqual(path.suffix, ".ogg")
                    actual = vorbis_info(path)
                self.assertEqual(actual, (info["ch"], info["freq"], info["length"]))
                if code.startswith("MU"):
                    self.assertLessEqual(entry["startpoint"], entry["looppoint"])
                    self.assertLess(entry["looppoint"], info["length"])

    def test_race_hoofbeats(self):
        base = (PLUGIN / "RokuganMini.sk").read_text(encoding="utf-8")
        footfalls = base.split("class RTRaceHooves", 1)[1].split("::RTRaceHooves <-", 1)[0]
        for sid, key in (("SE338", "tread"), ("SE339", "stride"), ("SE341", "sprint")):
            sound = self.sounds[sid]
            self.assertIn(f'"{sid}"', footfalls)
            self.assertEqual(sound["wav"], f"/resource/snd/rt_hoof_{key}.wav")
            self.assertEqual((sound["info"]["ch"], sound["src3d"], sound["muteg"]), (1, "3D_OFF", 0))
            self.assertLess(sound["info"]["length"], 44100 * .2)
        self.assertIn("::soundmanager.sevol <= 0.0", footfalls)
        self.assertIn("::soundmanager.pause", footfalls)
        self.assertNotIn("::rnd", footfalls)
        flat = base.split("class RTRace extends RTMini", 1)[1].split("::RTRace <-", 1)[0]
        self.assertNotIn('"SE000"', flat)
        self.assertIn("hooves.step( dt, mv, me, stumble > 0.0)", flat)
        self.assertIn("rivalHooves.step( dt, rv, rd, false, fabs( rd - me))", flat)
        script = (PLUGIN / "RokuganMini3D.sk").read_text(encoding="utf-8")
        race = script.split("class RTRace3D", 1)[1].split("::RTRace3D <-", 1)[0]
        self.assertNotIn('"SE000"', race)
        self.assertIn("hooves.step( dt, mv, me, air > 0.0 || stumble > 0.0)", race)
        self.assertIn("rivalHooves.step( dt, rv, rd, rair > 0.0, fabs( rd - me))", race)
        self.assertLess(race.index('if( state != "run")'), race.index("hooves.step("))
        self.assertLess(race.index("hooves.step("), race.index("function finish()"))
        for sid in ("SE001", "SE003", "SE002", "SE332", "SE018", "SE012"):
            self.assertIn(f'"{sid}"', race)

    def test_field_hazard_sounds(self):
        field = (PLUGIN / "RokuganField.sk").read_text(encoding="utf-8")
        for handler, sound in (("taintStep", "SE413"), ("heatStep", "SE414"), ("galeStep", "SE415")):
            block = field.split(f"::Rokugan.{handler} <- function( st){{", 1)[1].split("\n};", 1)[0]
            shot = f'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "{sound}");'
            self.assertEqual(block.count("::playSound("), 1)
            self.assertLess(block.index("popupDamage("), block.index(shot))

    def test_field_hazard_samples(self):
        for sid, stem, length, gain in (("SE413", "taint", 24034, .84),
                                        ("SE414", "heat", 18522, .76),
                                        ("SE415", "gale", 26680, .85)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}_step.wav")
            self.assertEqual(cue["info"], dict(ch=1, format="16bit", freq=44100, length=length))
            self.assertEqual((cue["gain"], cue["tags"], cue["muteg"], cue["memcache"]), (gain, 8, 0, 2))
        self.assertEqual(self.sounds["SE224"]["wav"], "/resource/snd/rt_purify.wav")

    def test_muted_race_stumble(self):
        base = (PLUGIN / "RokuganMini.sk").read_text(encoding="utf-8")
        stumble = base.split("function stumbleSound( bale = false)", 1)[1].split("}", 1)[0]
        self.assertIn('if( !::isNoSound() && ::soundmanager.sevol > 0.0) sfx( bale ? "SE343" : "SE342");', stumble)
        flat = base.split("class RTRace extends RTMini", 1)[1].split("::RTRace <-", 1)[0]
        script = (PLUGIN / "RokuganMini3D.sk").read_text(encoding="utf-8")
        race = script.split("class RTRace3D", 1)[1].split("::RTRace3D <-", 1)[0]
        self.assertEqual(flat.count("hooves.stumbleSound()"), 1)
        self.assertEqual(race.count("hooves.stumbleSound()"), 1)
        self.assertEqual(race.count("hooves.stumbleSound( true)"), 1)
        self.assertIn("hooves.stumbleSound( true); cam.shake = 320.0; knock( nextH, 0)", race)
        self.assertNotIn('"SE210"', flat + race)

    def test_race_reactions(self):
        for key, name, penalty in (("SE342", "skid", .35), ("SE343", "straw", .32)):
            cue = self.sounds[key]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_race_{name}.wav")
            self.assertEqual((cue["src3d"], cue["info"]["ch"], cue["muteg"]), ("3D_OFF", 1, 0))
            self.assertLess(cue["info"]["length"] / cue["info"]["freq"], penalty)
        self.assertEqual(self.sounds["SE210"]["wav"], "/resource/snd/rt_dodge.wav")

    def test_yotomo_hill(self):
        for sid, stem, length, gain in (("SE411", "lofts", 1675800, .405),
                                        ("SE412", "ridge", 1631700, .385)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_yotomo_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=length))
            self.assertEqual((cue["tags"], cue["memcache"], cue["muteg"]), (2, 0, 0))
            self.assertEqual((cue["src3d"], cue["gain"]), ("3D_OFF", gain))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        rule = 'if( mid == "M374") return night ? "SE412" : "SE411";'
        self.assertEqual(env.count(rule), 1)
        self.assertLess(env.index('if( kind != "live")'), env.index(rule))
        self.assertLess(env.index(rule), env.index("if( mid in streets"))
        for mid in ("M369", "M374", "M375", "M396"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU101")
        for src, dest, gate in (("M369", "M374", "G926"), ("M374", "M375", "G927")):
            doors = [e for e in self.maps[src]["event"].values() if (e.get("dest") or {}).get("mapid") == dest]
            self.assertTrue(any(dict(lvar=gate, op="==", rvar=True) in (e.get("reqs0") or []) for e in doors))

    def test_guard_yards(self):
        for sid, key, frames, gain in (("SE344", "guard_yard", 2160900, .40),
                                       ("SE345", "late_watch", 2072700, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local guardYards = {", 1)[1].split("};", 1)[0]
        yards = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(yards, {"M535", "M546", "M557", "M568", "M579", "M590", "M601", "M612"})
        self.assertIn('if( mid in guardYards) return night ? "SE345" : "SE344";', env)
        self.assertLess(env.index('if( mini &&'), env.index('if( mid in guardYards)'))
        for mid in yards:
            self.assertTrue(self.maps[mid]["name"].endswith(" - Guard barracks"))
            self.assertEqual(self.maps[mid]["bgmid"], "MU101")
            self.assertFalse(any(cmd in str(self.maps[mid]["event"]) for cmd in ("SE344", "SE345")))

    def test_kitchen_gardens(self):
        for sid, key, frames, gain in (("SE346", "green_rows", 2160900, .40),
                                       ("SE347", "dewfall", 2116800, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local kitchenGardens = {", 1)[1].split("};", 1)[0]
        gardens = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(gardens, {"M543", "M554", "M565", "M576", "M587", "M620"})
        self.assertIn('if( mid in kitchenGardens) return night ? "SE347" : "SE346";', env)
        self.assertLess(env.index('if( mini &&'), env.index('if( mid in kitchenGardens)'))
        for mid in ("M598", "M609"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU102")
            self.assertNotIn(mid, gardens)
        for mid in gardens:
            self.assertTrue(self.maps[mid]["name"].endswith(" - Kitchen garden"))
            self.assertEqual(self.maps[mid]["bgmid"], "MU106")
            self.assertFalse(any(cmd in str(self.maps[mid]["event"]) for cmd in ("SE346", "SE347")))

    def test_archive_courts(self):
        for sid, key, frames, gain in (("SE355", "open_folio", 2072700, .40),
                                       ("SE356", "last_folio", 2028600, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local archiveCourts = {", 1)[1].split("};", 1)[0]
        courts = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(courts, {"M540", "M551", "M562", "M573", "M584", "M595", "M606", "M617"})
        self.assertIn('if( mid in archiveCourts) return night ? "SE356" : "SE355";', env)
        self.assertLess(env.index('if( mini &&'), env.index('if( mid in archiveCourts)'))
        self.assertLess(env.index('if( kind != "live")'), env.index('if( mid in archiveCourts)'))
        for mid in courts:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith(" - Archive court"))
            self.assertEqual(scene["bgmid"], "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE355", "SE356")))
        self.assertEqual(self.maps["M296"]["bgmid"], "MU107")
        for mid in ("M503", "M508", "M513", "M518", "M523", "M528", "M533", "M626"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU143")

    def test_training_yards(self):
        for sid, key, frames, gain in (("SE357", "drill", 2205000, .40),
                                       ("SE358", "tethers", 2116800, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local trainingYards = {", 1)[1].split("};", 1)[0]
        yards = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(yards, {"M537", "M559", "M581", "M592", "M603", "M614"})
        self.assertIn('if( mid in trainingYards) return night ? "SE358" : "SE357";', env)
        self.assertLess(env.index('if( mini &&'), env.index('if( mid in trainingYards)'))
        self.assertLess(env.index('if( kind != "live")'), env.index('if( mid in trainingYards)'))
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        self.assertTrue({"M548", "M570"} <= set(re.findall(r"M[0-9]{3}", ponds)))
        self.assertTrue(yards.isdisjoint(re.findall(r"M[0-9]{3}", ponds)))
        for mid in yards:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith(" - Training court"))
            self.assertEqual(scene["bgmid"], "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE357", "SE358")))

    def test_frost_lantern_sleeve(self):
        code = (PLUGIN / "RokuganFrostLantern.sk").read_text(encoding="utf-8")
        for sid, stem, ms, gain in (("SE423", "open", 640, .72), ("SE424", "shut", 620, .71)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_frost_{stem}.wav")
            self.assertEqual(cue["info"], dict(ch=1, format="16bit", freq=44100, length=ms*441//10))
            self.assertEqual((cue["gain"], cue["src3d"], cue["muteg"]), (gain, "NORMAL", 0))
            self.assertEqual(code.count(f'"{sid}"'), 1)
        self.assertIn('q.sleeveCue=k=="open" ? "SE423" : k=="shut" ? "SE424" : null;', code)
        self.assertIn('q.sleeveCue && (k=="shut" || t>=776.)', code)
        self.assertIn('t<(k=="open" ? 1445. : 565.)', code)
        self.assertIn('!::isNoSound() && !::soundmanager.pause && ::soundmanager.sevol>0.', code)
        self.assertEqual(code.count("q.paper.playSound(cue)"), 1)
        self.assertIn("if(q.sleeveSound) q.sleeveSound.stop();", code)
        self.assertIn('rtFrost.runner!=mainevent', code)
        self.assertIn('stopSleeve(q);', code.split('"rt_frost_return"', 1)[1].split("hinge(", 1)[0])
        self.assertIn('k=="open" ? ease((t-776.)/669.)', code)
        self.assertIn('k=="shut" ? 1.-ease(t/565.)', code)
        self.assertLess(code.index("hinge(q,open*2.92)"), code.index("q.paper.playSound(cue)"))
        fire = code.split("local cue=q.sleeveCue;", 1)[1]
        self.assertLess(fire.index("q.sleeveCue=null;"), fire.index("!::isNoSound()"))

    def test_kaiu_garden_foley(self):
        code = (PLUGIN / "RokuganKaiuGarden.sk").read_text(encoding="utf-8")
        for sid, stem, prop, at, gain in (("SE379", "unroll", "scroll", -378, .78),
                                          ("SE380", "cranes", "blue", -323, .75),
                                          ("SE381", "bamboo", "hilt", 6240, .73),
                                          ("SE382", "spark", "rival", 6360, .74)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_kaiu_{stem}.wav")
            self.assertEqual((cue["info"]["ch"], cue["src3d"], cue["gain"], cue["muteg"]),
                             (1, "NORMAL", gain, 0))
            call = f'paperSound(q,q.{prop},"{sid}")'
            self.assertEqual(code.count(call), 1)
            line = next(line for line in code.splitlines() if call in line).replace(" ", "")
            self.assertIn(f"before<{at}.&&t>={at}.", line)
        self.assertIn("::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.", code)
        self.assertIn("foreach(shot in q.sounds) shot.stop();", code)
        self.assertIn("q.ms=Math.max(q.ms,5720.);", code)
        self.assertIn("sleep(int(7080.-q.ms));", code)
        self.assertIn("u=t-6360.-i*66.", code)
        fire = self.sounds["SE382"]["info"]
        self.assertLess(6360 + fire["length"] * 1000 / fire["freq"], 7080)

    def test_winter_case_sounds(self):
        code = (PLUGIN / "RokuganWinterSeal.sk").read_text(encoding="utf-8")
        study = code.split("local study=function(st,q){", 1)[1].split("::RPGStage.rtBeforeSeal", 1)[0]
        self.assertIn('if(mapid=="M512") study(this,q);', code)
        self.assertIn('caseSets=["SE384","SE385","SE386"]', code)
        self.assertIn('if(k=="open" && t>=380. && t<500.) caseSound(q,"SE383",-1.54);', study)
        self.assertIn('if(k=="close" && t>=1. && t<121.) caseSound(q,"SE387",0.);', study)
        self.assertIn("if(setting && t>=728. && t<848.) caseSound(q,caseSets[i],(i-1)*.46);", study)
        self.assertIn("if(!q.caseReady) return;", code)
        self.assertLess(code.index("q.caseReady=false;"), code.index("::isNoSound()"))
        self.assertIn("::soundmanager.pause || ::soundmanager.sevol<=0.", code)
        self.assertIn("foreach(shot in q.caseShots) shot.stop();", code)
        for sid, name, start, landing in (("SE383", "lift", 380, 860), ("SE384", "gifts", 728, 993),
                                           ("SE385", "duty", 728, 993), ("SE386", "thefts", 728, 993),
                                           ("SE387", "shut", 1, 410)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_winter_{name}.wav")
            self.assertEqual((cue["info"]["ch"], cue["src3d"], cue["muteg"]), (1, "NORMAL", 0))
            with wave.open(str(PROJECT / cue["wav"][1:])) as f:
                pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
                peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
                self.assertAlmostEqual(start + peak * 1000 / f.getframerate(), landing, delta=7)
                if start == 728:
                    self.assertLess(start + len(pcm) * 1000 / f.getframerate(), 1180)
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))

    def test_magonojo_sounds(self):
        code = (PLUGIN / "RokuganMagonojo.sk").read_text(encoding="utf-8")
        self.assertIn('landingSounds=["SE388","SE389","SE392"]', code)
        self.assertIn("if(u>=1. && u<1.14) riverSound(s,landingSounds[n],Vector3D(dx,.946,dz));", code)
        self.assertIn('if(k=="lift" && t>=940. && t<1060.) riverSound(s,"SE390",q.lid.pos);', code)
        self.assertIn('if(keep && t>=460. && t<580.) riverSound(s,"SE391",q.lid.pos);', code)
        self.assertIn('if(t>=942. && t<1062.) riverSound(s,"SE393",q.lock.pos);', code)
        self.assertIn('if(k=="bow" && elder && !v["G1899"] && t>=829. && t<949.) riverSound(s,"SE394",q.ring.pos);', code)
        self.assertEqual(code.count("riverSound(s,"), 5)
        self.assertIn("if(!f || sid in f.hits) return;", code)
        self.assertLess(code.index("f.hits[sid] <- null;"), code.index("::isNoSound()"))
        self.assertIn("::soundmanager.pause || ::soundmanager.sevol<=0.", code)
        self.assertIn("if(s.foley==f) clearRiverSounds(s);", code)
        self.assertIn("rtRiver.foley.owner!=mainevent || battle", code)
        self.assertIn("foreach(id,shot in f.hits) if(shot) shot.stop();", code)
        self.assertIn("if(st.rtRiverPending==key) st.rtRiverPending=null;", code)
        samples = {}
        for sid, name, start, peak_ms, wait in (("SE388", "crate_left", 2103, 2135, 3380),
                                               ("SE389", "crate_right", 2544, 2575, 3380),
                                               ("SE390", "raise", 940, 992, 1530),
                                               ("SE391", "wrap", 460, 721, 1180),
                                               ("SE392", "skip", 1169, 1204, 1720),
                                               ("SE393", "chain", 942, 1072, 2420),
                                               ("SE394", "bow", 829, 1101, 1660 + 580)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_river_{name}.wav")
            self.assertEqual((cue["info"]["ch"], cue["src3d"], cue["muteg"]), (1, "NORMAL", 0))
            with wave.open(str(PROJECT / cue["wav"][1:])) as f:
                pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
                peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
                self.assertAlmostEqual(start + peak * 1000 / f.getframerate(), peak_ms, delta=6)
                self.assertLess(start + 120 + len(pcm) * 1000 / f.getframerate(), wait)
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                samples[sid] = pcm[:8192]
        self.assertNotEqual(samples["SE388"], samples["SE389"])

    def test_satomi_tea_house(self):
        code = (PLUGIN / "RokuganEggAltar.sk").read_text(encoding="utf-8")
        tea = code.split("local outsideTick=", 1)[1].split('if(mid=="M103")', 1)[0]
        self.assertIn('if(!f || !f.cue || !prop.visible) return;', code)
        self.assertIn("if(t<0. || t>=120.) return;", code)
        self.assertLess(code.index("f.cue=null;"), code.index("::isNoSound()"))
        self.assertIn("::soundmanager.pause || ::soundmanager.sevol<=0.", code)
        self.assertIn('if(s.tea==f) stopTeaSound(s);', code)
        self.assertIn("if(f.shot) f.shot.stop();", code)
        self.assertIn("rtEgg.tea.owner!=mainevent || battle", code)
        self.assertIn('if(st.rtPendingEgg==key) st.rtPendingEgg=null;', code)
        self.assertEqual(code.count("teaSound(st,s,"), 2)
        self.assertLess(tea.index('s.blade.setVisible(false);'), tea.index('teaSound(st,s,s.blade);'))
        self.assertLess(tea.index('else stand(s.bundle,10.5,1.,8.57);'), tea.index('teaSound(st,s,s.bundle);'))
        for sid, name, beat, start, peak_ms, wait in (
            ("SE395", "offer", "offer", 54, 552, 760),
            ("SE396", "accept", "take", 354, 773, 1010),
            ("SE397", "decline", "return", 462, 716, 990),
            ("SE398", "pack", "pack", 594, 985, 1290),
            ("SE399", "fold", "fold", 398, 686, 940),
            ("SE400", "leave", "door", 27, 150, 1880),
        ):
            key = 'teaCues["return"] <- ' if beat == "return" else f"{beat}="
            self.assertIn(key + f'["{sid}",{start}.]', code)
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_tea_{name}.wav")
            self.assertEqual((cue["info"]["ch"], cue["src3d"], cue["muteg"]), (1, "NORMAL", 0))
            with wave.open(str(PROJECT / cue["wav"][1:])) as f:
                pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
                peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
                self.assertAlmostEqual(start + peak * 1000 / f.getframerate(), peak_ms, delta=6)
                self.assertLess(start + 120 + len(pcm) * 1000 / f.getframerate(), wait)
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))

    def test_torii_call(self):
        cue = self.sounds["SE401"]
        self.assertEqual(cue["wav"], "/resource/snd/rt_torii_wolves.wav")
        self.assertEqual((cue["src3d"], cue["muteg"], cue["detune"]), ("NORMAL", 0, 0))
        self.assertEqual(cue["info"], {"ch": 1, "format": "16bit", "freq": 44100, "length": 147735})
        with wave.open(str(PROJECT / cue["wav"][1:])) as f:
            pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
            # Start with the two raised heads, allow one late frame, and clear the merge at 4.4 s.
            self.assertLess(1.020 + len(pcm) / f.getframerate(), 4.4)
            self.assertEqual((pcm[0], pcm[-1]), (0, 0))
            self.assertGreater(max(map(abs, pcm[:3528])), 130)
            self.assertLess(max(map(abs, pcm[-4410:])), 16)
            self.assertLess(max(abs(a - b) for a, b in zip(pcm, pcm[1:])), 1500)
            self.assertLess(max(map(abs, pcm)), 11500)

    def test_squeak_charm(self):
        code = (PLUGIN / "RokuganEggAltar.sk").read_text(encoding="utf-8")
        gift = code.split("local catchCharm=", 1)[1].split("local outsideBeat=", 1)[0]
        road = code.split("local outsideTick=", 1)[1].split('if(mid=="M123")', 1)[0]
        self.assertIn('if(key=="give" && ::rpgvar["G049"] && ::rpgvar["G1846"] && !::rpgvar["G051"])', code)
        self.assertIn("!f || f.fired || s.ms<896.", gift)
        self.assertLess(gift.index("f.fired=true;"), gift.index("s.ms>=969."))
        self.assertIn("!s.charm.visible || ::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.", gift)
        self.assertIn('play3DSound("SE402",Matrix().identity().translate(s.charm.pos))', gift)
        self.assertEqual(code.count("catchCharm(st,s);"), 1)
        self.assertLess(road.index("stand(s.charm,"), road.index("catchCharm(st,s);"))
        self.assertIn('if(s.charmSound==f) stopCharmSound(s);', code)
        self.assertIn("rtEgg.charmSound.owner!=mainevent || battle", code)
        self.assertIn('if(st.mapid=="M102" && key=="give") st.mainevent._setstopfunc', code)
        cue = self.sounds["SE402"]
        self.assertEqual(cue["wav"], "/resource/snd/rt_squeak_charm.wav")
        self.assertEqual((cue["gain"], cue["src3d"], cue["muteg"]), (.793, "NORMAL", 0))
        self.assertEqual(cue["info"], {"ch": 1, "format": "16bit", "freq": 44100, "length": 10804})
        with wave.open(str(PROJECT / cue["wav"][1:])) as f:
            self.assertEqual((f.getnframes(), f.getframerate(), f.getnchannels()), (10804, 44100, 1))
            pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
            peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
            self.assertAlmostEqual(896 + peak * 1000 / f.getframerate(), 261 + 752, delta=3)
            self.assertLess(969 + len(pcm) * 1000 / f.getframerate(), 1220)
            self.assertEqual((pcm[0], pcm[-1]), (0, 0))
            self.assertLess(max(map(abs, pcm[-264:])), 3)

    def test_egg_cave_foley(self):
        code = (PLUGIN / "RokuganEggAltar.sk").read_text(encoding="utf-8")
        fx = code.split("local altarCues=", 1)[1].split("::Rokugan.eggBeat", 1)[0]
        self.assertIn('if(st.mapid=="M133") armAltarSound(st,s,key);', code)
        self.assertIn('if(mapid=="M133") playAltarSound(this,rtEgg);', code)
        self.assertIn('if(key=="gutter" && (!v["G1840"] || v["G1841"])) return;', fx)
        self.assertIn('if(key=="scatter" && !v["G1845"]) return;', fx)
        self.assertIn('if(key=="drip" && (v["G048"] || !v["G1842"] || v["G1843"])) return;', fx)
        self.assertIn('if(key=="fall" && !v["G1843"]) return;', fx)
        self.assertLess(fx.index("f.cue=null;"), fx.index("s.ms-c[1]>=90."))
        self.assertIn("::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.", fx)
        self.assertIn("if(s.altarSound==f) stopAltarSound(s);", fx)
        self.assertIn("rtEgg.altarSound.owner!=mainevent || battle", code)
        for sid, name, beat, start, until, peak_ms in (
            ("SE403", "wicks", "gutter", 0, 1050, 95),
            ("SE404", "grit", "scatter", 182, 1160, 480),
            ("SE405", "cleft", "drip", 32, 1550, 130),
            ("SE406", "shale", "fall", 0, 1460, 634 + 147 * 3),
        ):
            self.assertIn(f'{beat}=["{sid}",{start}.,', fx)
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_altar_{name}.wav")
            self.assertEqual((cue["src3d"], cue["muteg"], cue["detune"]), ("NORMAL", 0, 0))
            with wave.open(str(PROJECT / cue["wav"][1:])) as f:
                self.assertEqual((f.getnframes(), f.getframerate(), f.getnchannels(), f.getsampwidth()),
                                 (cue["info"]["length"], 44100, 1, 2))
                pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
                peak = max(range(len(pcm)), key=lambda i: abs(pcm[i]))
                self.assertAlmostEqual(start + peak * 1000 / f.getframerate(), peak_ms, delta=6)
                self.assertLess(start + 90 + len(pcm) * 1000 / f.getframerate(), until)
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                if beat == "fall":
                    for i in range(5):
                        t = round((634 + 147 * i) * 44.1)
                        self.assertGreater(max(map(abs, pcm[t - 441:t + 441])), 6500)

    def test_rumble_rockfall(self):
        code = (PLUGIN / "RokuganRumble.sk").read_text(encoding="utf-8")
        self.assertIn("local RUMBLE_MAPS = { M813 = true };", code)
        self.assertNotIn("SE201", code)
        warning = code.split("if( r.val >= 75 && !r.warned){", 1)[1].split("//", 1)[0]
        collapse = code.split("::Rokugan.onPostCommand <-", 1)[1]
        self.assertIn("if( !r.on || r.val < 100) return;", collapse)
        self.assertLess(warning.index("r.warned = true;"), warning.index("SE407"))
        self.assertLess(collapse.index("r.warned = false;"), collapse.index("SE408"))
        self.assertLess(collapse.index("SE408"), collapse.index("this.breakEnemy"))
        for sid, block, stem, peak_ms in (
            ("SE407", warning, "crack", 26), ("SE408", collapse, "slip", 208)
        ):
            self.assertEqual(code.count(sid), 1)
            self.assertIn(f'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "{sid}");', block)
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_rumble_{stem}.wav")
            self.assertEqual((cue["muteg"], cue["detune"], cue["tags"]), (0, 0, 8))
            with wave.open(str(PROJECT / cue["wav"][1:])) as f:
                self.assertEqual((f.getframerate(), f.getnchannels(), f.getsampwidth()), (44100, 1, 2))
                pcm = struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                self.assertAlmostEqual(max(range(len(pcm)), key=lambda i: abs(pcm[i])) / 44.1, peak_ms, delta=3)
                if sid == "SE407":
                    # The second crack answers the first after about 90 ms.
                    self.assertGreater(max(map(abs, pcm[4550:5550])), 6500)
                else:
                    # Leave space for the shaman's existing break at 89 ms.
                    self.assertLess(max(map(abs, pcm[3308:5513])), 1350)

    def test_pine_gardens(self):
        for sid, key, frames, gain in (("SE359", "pines", 2513700, .40),
                                       ("SE360", "stone_lanterns", 2160900, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local pineGardens = {", 1)[1].split("};", 1)[0]
        gardens = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(gardens, {"M560", "M566", "M582", "M593", "M604", "M615", "M621"})
        self.assertIn('if( mid in pineGardens) return night ? "SE360" : "SE359";', env)
        self.assertLess(env.index('if( mini &&'), env.index('if( mid in pineGardens)'))
        self.assertLess(env.index('if( kind != "live")'), env.index('if( mid in pineGardens)'))
        hida = env.split('if( mid == "M538" || mid == "M544"){', 1)[1].split('}', 1)[0]
        self.assertIn('if( ::rpgvar && ::rpgvar["G1644"]) return null;', hida)
        self.assertIn('return night ? "SE317" : "SE359";', hida)
        self.assertEqual(self.sounds["SE317"]["wav"], "/resource/snd/rt_snowwind.ogg")
        gardens.update({"M538", "M544"})
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        self.assertTrue(gardens.isdisjoint(re.findall(r"M[0-9]{3}", ponds)))
        self.assertTrue(gardens.isdisjoint({"M555", "M588", "M599", "M610"}))
        for mid in gardens:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith((" - Courtyard garden", " - North garden")))
            self.assertEqual(scene["bgmid"], "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE359", "SE360")))

    def test_guest_pavilions(self):
        for sid, key, frames, gain in (("SE361", "tea_tray", 2249100, .40),
                                       ("SE362", "lattice", 2160900, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local guestPavilions = {", 1)[1].split("};", 1)[0]
        rooms = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(rooms, {"M539", "M561", "M583", "M594", "M605", "M616"})
        start = env.index('if( mid in guestPavilions)')
        self.assertLess(env.index('if( mini &&'), start)
        self.assertLess(env.index('if( kind != "live")'), start)
        rule = env[start:].split('}', 1)[0]
        self.assertIn('if( mid == "M539" && ::rpgvar && ::rpgvar["G1644"]) return null;', rule)
        self.assertIn('return night ? "SE362" : "SE361";', rule)
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        pond_maps = set(re.findall(r"M[0-9]{3}", ponds))
        self.assertTrue({"M550", "M572"} <= pond_maps)
        self.assertTrue(rooms.isdisjoint(pond_maps))
        for mid in rooms:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith(" - Guest pavilion"))
            self.assertEqual(scene["bgmid"], "MU101" if mid in ("M594", "M605") else "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE361", "SE362")))

    def test_entrance_receptions(self):
        for sid, key, frames, gain in (("SE363", "gate_stone", 2425500, .40),
                                       ("SE364", "gate_lamps", 2293200, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local entranceReceptions = {", 1)[1].split("};", 1)[0]
        entrances = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(entrances, {"M500", "M505", "M510", "M515", "M520", "M525", "M530", "M623"})
        start = env.index('if( mid in entranceReceptions)')
        self.assertLess(env.index('if( mini &&'), start)
        self.assertLess(env.index('if( kind != "live")'), start)
        rule = env[start:].split('}', 1)[0]
        self.assertIn('if( mid == "M500" && ::rpgvar && ::rpgvar["G1644"]) return null;', rule)
        self.assertIn('return night ? "SE364" : "SE363";', rule)
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        pond_maps = set(re.findall(r"M[0-9]{3}", ponds))
        self.assertTrue({"M549", "M550", "M571", "M572"} <= pond_maps)
        self.assertTrue(entrances.isdisjoint(pond_maps))
        for mid in entrances:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith(" - Entrance reception"))
            self.assertEqual(scene["bgmid"], "MU101" if mid in ("M525", "M530") else "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE363", "SE364")))

    def test_keep_approaches(self):
        for sid, key, frames, gain in (("SE365", "keep_doves", 2381400, .40),
                                       ("SE366", "keep_beams", 2205000, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual(sound["src3d"], "3D_OFF")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local keepApproaches = {", 1)[1].split("};", 1)[0]
        approaches = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(approaches, {"M541", "M552", "M563", "M574", "M585", "M596", "M607", "M618"})
        start = env.index('if( mid in keepApproaches)')
        self.assertLess(env.index('if( mini &&'), start)
        self.assertLess(env.index('if( kind != "live")'), start)
        rule = env[start:].split('}', 1)[0]
        self.assertIn('if( mid == "M541" && ::rpgvar && ::rpgvar["G1644"]) return null;', rule)
        self.assertIn('return night ? "SE366" : "SE365";', rule)
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        pond_maps = set(re.findall(r"M[0-9]{3}", ponds))
        self.assertTrue({"M549", "M555", "M571", "M577", "M588"} <= pond_maps)
        self.assertTrue(approaches.isdisjoint(pond_maps))
        floors = {f"M{n}" for n in (501, 506, 511, 516, 521, 526, 531, 624)}
        self.assertTrue(approaches.isdisjoint(floors | {"M148", "M153", "M653"}))
        for mid in approaches:
            scene = self.maps[mid]
            self.assertTrue(scene["name"].endswith(" - Keep approach"))
            self.assertEqual(scene["bgmid"], "MU101" if mid in ("M596", "M607") else "MU106")
            self.assertFalse(any(sid in str(scene["event"]) for sid in ("SE365", "SE366")))

    def test_kakita_academy_ambience(self):
        for sid, stem, frames, gain in (("SE417", "white_sand", 1940400, .395),
                                        ("SE418", "empty_veranda", 2028600, .414)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        academy = env.split('if( mid == "M200"){', 1)[1].split("\n\t}", 1)[0]
        self.assertLess(env.index('if( kind != "live")'), env.index('if( mid == "M200"){'))
        gate = 'if( !::rpgvar || !::rpgvar["G301"]) return null;'
        dawn = 'if( st["mainevent"] && (st.mainevent instanceof ::RPGStageEventRunner) && st.mainevent.evid == 6) return null;'
        coda = 'if( ::rpgvar["G1197"] && ::rpgvar["G1198"] && !::rpgvar["G1200"]) return null;'
        rule = 'return night ? "SE418" : "SE417";'
        for guard in (gate, dawn, coda):
            self.assertLess(academy.index(guard), academy.index(rule))
        self.assertEqual(self.maps["M200"]["bgmid"], "MU106")
        self.assertEqual(env.count('"SE417"'), 1)
        self.assertEqual(env.count('"SE418"'), 1)

    def test_kyuden_doji_waterfront(self):
        for sid, stem, frames, gain in (("SE419", "doji_silk", 2072700, .389),
                                        ("SE420", "doji_mooring", 2160900, .408)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M228") return night ? "SE420" : "SE419";'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertEqual(self.maps["M228"]["bgmid"], "MU106")
        self.assertEqual(self.maps["M474"]["bgmid"], "MU108")
        self.assertEqual(self.maps["M494"]["bgmid"], "MU108")
        self.assertEqual(env.count('"SE419"'), 1)
        self.assertEqual(env.count('"SE420"'), 1)

    def test_shiro_akodo_workshops(self):
        for sid, stem, frames, gain in (("SE421", "akodo_forge", 2249100, .39),
                                        ("SE422", "akodo_snow", 2337300, .415)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M255") return night ? "SE422" : "SE421";'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertEqual(self.maps["M255"]["bgmid"], "MU106")
        self.assertEqual(self.maps["M254"]["bgmid"], "MU141")
        self.assertEqual(self.maps["M510"]["bgmid"], "MU106")
        self.assertEqual(env.count('"SE421"'), 1)
        self.assertEqual(env.count('"SE422"'), 1)

    def test_yasuki_market(self):
        for sid, stem, frames, gain in (("SE425", "yasuki_beads", 2381400, .35),
                                        ("SE426", "yasuki_eaves", 2469600, .369)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M213") return night ? "SE426" : "SE425";'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertEqual(self.maps["M213"]["bgmid"], "MU106")
        self.assertEqual(self.maps["M236"]["bgmid"], "MU108")
        self.assertEqual(self.maps["M219"]["bgmid"], "MU106")
        self.assertEqual(env.count('"SE425"'), 1)
        self.assertEqual(env.count('"SE426"'), 1)

    def test_isawa_observatory(self):
        for sid, stem, frames, gain in (("SE427", "isawa_air", 2293200, .353),
                                        ("SE428", "isawa_tower", 2557800, .368)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M288") return night ? "SE428" : "SE427";'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertEqual(self.maps["M288"]["bgmid"], "MU106")
        self.assertEqual(self.maps["M285"]["bgmid"], "MU101")
        self.assertEqual(self.maps["M515"]["bgmid"], "MU106")
        self.assertEqual(env.count('"SE427"'), 1)
        self.assertEqual(env.count('"SE428"'), 1)

    def test_kamatori_shrine_and_lanes(self):
        for sid, stem, frames, gain in (("SE429", "kamatori_tea", 2116800, .346),
                                        ("SE430", "kamatori_lamps", 2205000, .357)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M252"){'
        block = env.split(route, 1)[1].split('}', 1)[0]
        guard = 'if( v && v["G585"] && !v["G484"] && (v["G1888"] || v["G590"])) return null;'
        self.assertLess(block.index(guard), block.index('return night ? "SE430" : "SE429";'))
        shrine = self.maps["M252"]["event"]["#23#"]
        self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in shrine["reqs0"]],
                         [("G585", "==", True), ("G484", "==", False)])
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertEqual(self.maps["M252"]["bgmid"], "MU106")
        self.assertEqual(self.maps["M282"]["bgmid"], "MU101")
        self.assertEqual(self.maps["M253"]["bgmid"], "MU106")
        self.assertEqual(env.count('"SE429"'), 1)
        self.assertEqual(env.count('"SE430"'), 1)

    def test_iuchi_camp_and_covered_ears(self):
        for sid, stem, frames, gain in (("SE431", "iuchi_pigeons", 2249100, .393),
                                        ("SE432", "iuchi_hearth", 2337300, .401)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M408"){'
        block = env.split(route, 1)[1].split('}', 1)[0]
        sounds = block.index('return night ? "SE432" : "SE431";')
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertLess(block.index('if( v && v["G999"]) return null;'), sounds)
        self.assertLess(block.index('scene.evid == 9 && v && !v["G1673"]) return null;'), sounds)
        gates = self.maps["M408"]["event"]
        wax = gates["#2#"]["page"][1]["cmdblock"][1]["cmdblocks"][0]
        self.assertEqual((wax[0]["lvar"], wax[0]["rvar"], wax[-1]["dest"]["mapid"]), ("G999", True, "M409"))
        back = gates["#19#"]["page"][0]["cmdblock"][0]
        self.assertEqual((back["lvar"], back["rvar"]), ("G999", False))
        end = gates["#9#"]["page"][1]["cmdblock"][-1]
        self.assertEqual((end["lvar"], end["rvar"]), ("G1673", True))
        self.assertEqual(self.maps["M408"]["bgmid"], "MU101")
        self.assertEqual(self.maps["M409"]["bgmid"], "MU111")
        self.assertEqual(env.count('"SE431"'), 1)
        self.assertEqual(env.count('"SE432"'), 1)

    def test_goroso_yard_entrances(self):
        page = self.maps["M209"]["event"]["#15#"]["page"][1]
        self.assertEqual(page["trigger"], 6)
        import morishu_dawn as dawn
        self.assertEqual(page["reqs"], [dawn.flag("G345", False), dawn.DEPART[1],
                                        dawn.flag("G1321"), *dawn.BEFORE])
        script = page["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(script[2]["reqs"], [{"lvar": "G319", "op": "==", "rvar": 4}])
        self.assertEqual((script[-2]["cmd"], script[-2]["gid"]), ("cmd_battle1", 31))
        self.assertEqual(script[-1]["reqs"], [dawn.flag("RESULT", 1)])
        self.assertIn(dawn.setv("G345"), script[-1]["cmdblocks"][0])
        fallback, = script[-1]["cmdblocks"][1]
        self.assertEqual(fallback["dest"], {"mapid": "M207", "evid": 2})
        cues = {k for k, v in self.sounds.items() if isinstance(v, dict) and v.get("muteg") == 6}
        self.assertEqual(cues, {"SE435", "SE436"})
        for index, sid, stem, frames, gain, opening in (
                (0, "SE436", "rope", 37926, .5092593, "The castle yard. A crowd."),
                (1, "SE435", "sleeves", 34398, .5277778, "The castle yard at dawn.")):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_goroso_{stem}.wav")
            self.assertEqual(cue["info"], dict(ch=2, format="16bit", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"], cue["src3d"]), (gain, 6, 2, "3D_OFF"))
            leg = script[2]["cmdblocks"][index]
            self.assertEqual([c["cmd"] for c in leg[:3]], ["cmd_script", "cmd_showmsg", "cmd_script"])
            self.assertTrue(leg[1]["text"].startswith(opening))
            for guard in ("!::isNoSound()", "!::Rokugan.rtfast", "::soundmanager.sevol > 0.", "!::rpgvar.G320"):
                self.assertIn(guard, leg[0]["code"])
            self.assertIn(f'::playSound("{sid}", {{muteg=6.}})', leg[0]["code"])
            self.assertIn(f's.id == "{sid}"', leg[2]["code"])
            self.assertIn("::stopSound(6)", leg[2]["code"])
            self.assertEqual(str(self.maps["M209"]).count(sid), 2)
            self.assertNotIn(sid, str(self.maps["M208"]))

    def test_crater_ambience_and_story_pauses(self):
        for sid, stem, frames, gain in (("SE463", "vent", 2469600, .383),
                                        ("SE464", "ash", 2249100, .358)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_crater_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        lip, temple = self.maps["M386"], self.maps["M393"]
        self.assertEqual([lip["bgmid"], temple["bgmid"]], ["MU111", "MU111"])
        self.assertEqual(lip["rt_heat"], dict(blocks=[2], dmg=4, pct=50))
        self.assertEqual(lip["event"]["#3#"]["page"][0]["trigger"], 5)
        end = lip["event"]["#4#"]["page"][1]
        self.assertEqual(end["trigger"], 6)
        self.assertEqual({r["lvar"]: r["rvar"] for r in end["reqs"]}, {"G953": False, "G952": True})
        self.assertEqual(temple["event"]["#2#"]["page"][1]["reqs"][0]["lvar"], "G987")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        self.assertIn('return mid == "M386" ? "SE463" : "SE464";', env)
        self.assertIn('if( mid == "M393") return id == 2;', env)
        self.assertIn('id == 3 || id == 4 || (v && v["G952"] && !v["G953"])', env)
        self.assertIn('(bed.id == "SE463" || bed.id == "SE464") && craterScene( st)) attack = 90.0;', env)

    def test_miyahana_cottage(self):
        for sid, stem, frames, gain in (("SE466", "maples", 2337300, .394),
                                        ("SE467", "lanterns", 2160900, .374),
                                        ("SE468", "cup", 1631700, .453)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_miyahana_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        house = self.maps["M395"]
        self.assertEqual(house["bgmid"], "MU101")
        entrance = house["event"]["#3#"]["page"][0]
        self.assertEqual(entrance["trigger"], 5)
        self.assertEqual(entrance["cmdblock"][0]["cmdblocks"][0][0]["lvar"], "G977")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        self.assertIn('if( cottageVisit( st)) return null;', env)
        self.assertIn('return night ? "SE467" : "SE466";', env)
        self.assertIn('wanted == "SE466" && st["player3d"]', env)
        self.assertIn('dx = p.x - 31.25, dz = p.z - 8.25', env)
        self.assertIn('current && !paused && beds.len() == 1) startBed( "SE468")', env)
        self.assertIn('if( bed.id == "SE468") target *= tea;', env)
        self.assertIn('&& cottageVisit( st)) attack = 90.0;', env)

    def test_year400_palace_garden(self):
        for sid, stem, frames, gain in (("SE460", "walk", 2513700, .368),
                                        ("SE461", "cherry", 2601900, .354),
                                        ("SE462", "edge", 1808100, .352)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_kusada_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        palace = self.maps["M326"]
        self.assertEqual(palace["bgmid"], "MU106")
        introduction = palace["event"]["#3#"]["page"][1]
        self.assertEqual(introduction["trigger"], 6)
        self.assertEqual({r["lvar"]: r["rvar"] for r in introduction["reqs"]}, {"G769": False, "G752": True})
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        block = env.split('if( mid == "M326"){', 1)[1].split('return night ? "SE461" : "SE460";', 1)[0]
        self.assertIn('v["G752"] && !v["G769"]', block)
        self.assertIn("id == 3 || id == 5 || id == 9", block)
        self.assertIn('wanted == "SE461" && st["player3d"]', env)
        self.assertIn('current && !paused && beds.len() == 1) startBed( "SE462")', env)
        self.assertIn('if( bed.id == "SE462") target *= ice;', env)

    def test_otosan_ink_door_market(self):
        for sid, stem, frames, gain in (("SE440", "glass", 2425500, .376),
                                        ("SE441", "shutter", 2734200, .357)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_otosan_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        for mid in ("M323", "M325"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU110")
        gate = self.maps["M323"]["event"]
        for n, before, after in ((8, "G751", "G765"), (9, "G765", "G752")):
            page = gate[f"#{n}#"]["page"][1]
            self.assertEqual(page["trigger"], 6)
            self.assertEqual({r["lvar"]: r["rvar"] for r in page["reqs"]}, {before: True, after: False})
        self.assertEqual(gate["#129#"]["dest"]["mapid"], "M325")
        self.assertEqual(self.maps["M325"]["event"]["#84#"]["dest"]["mapid"], "M323")
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M323" || mid == "M325"){'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        block = env.split(route, 1)[1].split('return night ? "SE441" : "SE440";', 1)[0]
        self.assertIn('(v["G751"] && !v["G765"]) || (v["G765"] && !v["G752"])', block)
        self.assertIn("id == 8 || id == 9 || id == 10", block)
        self.assertIn("id == 3 || id == 4 || id == 5 || id == 7", block)

    def test_thatch_and_shrine_fire(self):
        for sid, stem, frames, gain in (("SE437", "path", 2072700, .381),
                                        ("SE438", "lintel", 2337300, .367),
                                        ("SE439", "bark", 2690100, .372)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_thatch_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        village = self.maps["M418"]
        self.assertEqual(village["bgmid"], "MU111")
        fire = village["event"]["#4#"]
        self.assertEqual(fire["pos"][:3], [74, 4, 22])
        self.assertEqual(fire["msg"], "A thin fire. Bark smoke.")
        self.assertEqual(village["event"]["#5#"]["lr"], 5)
        arrival = village["event"]["#3#"]["page"][1]
        self.assertEqual(arrival["trigger"], 6)
        self.assertEqual({r["lvar"]: r["rvar"] for r in arrival["reqs"]}, {"G1045": False, "G1043": True})
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M418"){'
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        block = env.split(route, 1)[1].split('return night ? "SE438" : "SE437";', 1)[0]
        self.assertIn('v["G1043"] && !v["G1045"]', block)
        self.assertIn("id == 3 || id == 8 || id == 500", block)
        self.assertIn('wanted == "SE437" || wanted == "SE438"', env)
        self.assertIn("dx = p.x - 37.0, dz = p.z - 11.0", env)
        self.assertIn("25.0 - dx*dx - dz*dz", env)
        self.assertIn('current && !paused && beds.len() == 1) startBed( "SE439")', env)
        self.assertIn('if( bed.id == "SE439") target *= fire;', env)

    def test_hiruto_courtyard(self):
        for sid, stem, frames, gain in (("SE433", "hiruto_steps", 2116800, .37),
                                        ("SE434", "hiruto_drops", 2293200, .35)):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{stem}.ogg")
            self.assertEqual(cue["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["memcache"]), (gain, 2, 0))
            self.assertEqual((cue["src3d"], cue["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = 'if( mid == "M242"){'
        block = env.split(route, 1)[1].split('return night ? "SE434" : "SE433";', 1)[0]
        self.assertLess(env.index('if( kind != "live")'), env.index(route))
        self.assertIn('v["G458"] && !v["G448"]', block)
        self.assertIn('v["G1197"] && v["G1200"] && !v["G1201"]', block)
        self.assertIn('scene instanceof ::RPGStageEventRunner', block)
        self.assertIn('id == 13 || id == 14 || id == 16 || id == 18 || id == 25', block)
        self.assertEqual(env.count('"SE433"'), 1)
        self.assertEqual(env.count('"SE434"'), 1)
        yard = self.maps["M242"]
        self.assertEqual(yard["bgmid"], "MU106")
        self.assertEqual(yard["event"]["#22#"]["dest"]["mapid"], "M278")
        for num, page in ((16, {"G458": True, "G448": False}), (25, {"G1201": False, "G1197": True, "G1200": True})):
            reqs = yard["event"][f"#{num}#"]["page"][1]["reqs"]
            self.assertEqual({c["lvar"]: c["rvar"] for c in reqs if c["op"] == "=="}, page)

    def test_cakon_river_wharf(self):
        for sid, key, frames, gain in (("SE409", "cakon_barge", 1719900, .40),
                                       ("SE410", "cakon_pilings", 1675800, .415)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
            self.assertEqual((sound["src3d"], sound["muteg"]), ("3D_OFF", 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        rule = 'if( mid == "M415") return night ? "SE410" : "SE409";'
        self.assertEqual(env.count(rule), 1)
        self.assertLess(env.index('if( mini &&'), env.index(rule))
        self.assertLess(env.index('if( kind != "live")'), env.index(rule))
        for mid in ("M415", "M416", "M417"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU101")
        for origin, neighbor in (("M415", "M416"), ("M416", "M415")):
            events = self.maps[origin]["event"].values()
            self.assertIn(neighbor, [(event.get("dest") or {}).get("mapid") for event in events])

    def test_timber_and_paper(self):
        journal = (PLUGIN / "RokuganJournal.sk").read_text(encoding="utf-8")
        for key, name in zip(("SE100", "SE101", "SE102", "SE103", "SE318", "SE319"),
                             ("door_open", "door_close", "chest_open", "door_locked", "turn_page", "quest_seal")):
            entry = self.sounds[key]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual(entry["info"]["ch"], 1)
            if key in ("SE318", "SE319"):
                self.assertIn(f'playSound( "{key}")', journal)
                self.assertEqual(entry["src3d"], "3D_OFF")
            else:
                self.assertEqual(entry["src3d"], "NORMAL")

    def test_home_door_pairs(self):
        script = (PLUGIN / "RokuganTownHouses.sk").read_text(encoding="utf-8")
        pairs = re.findall(r'\["(M\d+)", "(M\d+)",', script)
        self.assertTrue(pairs)
        for home, town in pairs:
            back = self.maps[home]["event"]["#1#"]
            door = self.maps[town]["event"][f"#{back['dest']['evid']}#"]
            self.assertEqual((door["role"], back["role"]), ("portal", "portal"))
            self.assertEqual(door["dest"], {"mapid": home, "evid": 1})
            self.assertEqual(back["dest"]["mapid"], town)

    def test_archery(self):
        for i, name in enumerate(("bowstring", "arrow_hit", "arrow_pass", "bullseye", "arrow_glance"), 321):
            entry = self.sounds[f"SE{i}"]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual(entry["src3d"], "3D_OFF")
            self.assertEqual(entry["muteg"], 0)  # a close hit can overlap the bowstring
        for file in ("RokuganMini.sk", "RokuganMini3D.sk", "RokuganCastleGames.sk"):
            script = (PLUGIN / file).read_text(encoding="utf-8")
            for i in range(321, 325):
                self.assertIn(f'"SE{i}"', script, file)
            if file != "RokuganCastleGames.sk":
                self.assertIn('"SE325"', script, file)

    def test_battle_intro_and_void_menu_sound(self):
        source = (PLUGIN / "RokuganBattle.sk").read_text(encoding="utf-8")
        menu = source.split('key = "boost"', 1)[1].split("\n};", 1)[0]
        click = '::playSound( b ? "SE013" : "SE004");'
        self.assertLess(menu.index("::Rokugan.cycleBoost("), menu.index(click))
        self.assertLess(menu.index(click), menu.index("battleui.bindValue("))
        intro = source.split("::TurnBattleRunner.battleStart <-", 1)[1].split("\n};", 1)[0]
        shot = 'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "SE111");'
        self.assertEqual(intro.count("::playSound("), 1)
        order = ['sfxid = "flash0"', 'sfxid = "quake0"', shot, "::Rokugan.showBossTitle(",
                 "this._rt_bstart();", "sleep( 700);", "intro();"]
        positions = [intro.index(item) for item in order]
        self.assertEqual(positions, sorted(positions))

    def test_muted_resolve_break(self):
        battle = (PLUGIN / "RokuganBattle.sk").read_text(encoding="utf-8")
        broken = battle.split("function breakEnemy( e){", 1)[1].split("function onSkillChange", 1)[0]
        shot = 'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "SE209");'
        self.assertEqual(broken.count("::playSound("), 1)
        self.assertLess(broken.index("e.putCondition( SUKI_COND);"), broken.index(shot))
        self.assertLess(broken.index(shot), broken.index('pop( e, "SUKI!"'))
        self.assertLess(broken.index(shot), broken.index("::Rokugan.onBroken( e);"))
        self.assertNotIn("return", broken)

    def test_sparring(self):
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        for code, name, gain in (("SE201", "staff_hit", 0.9), ("SE204", "blade", 1.1),
                                ("SE205", "pierce", 1.0), ("SE209", "guard", 1.1), ("SE210", "dodge", 1.1)):
            entry = self.sounds[code]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual((entry["src3d"], entry["muteg"], entry["tags"]), ("NORMAL", 0, 8))
            self.assertEqual((entry["gain"], entry["detune"]), (gain, 0.1 if code == "SE201" else 0.0))
        for skill, code in (("S105", "SE201"), ("S100", "SE204"), ("S101", "SE205")):
            self.assertEqual(skills[skill]["hitact"]["hitsnd"], code)

    def test_ring_and_battle(self):
        for i, name, gain in ((111, "fall", 0.8), (200, "mat", 1.2), (202, "palm", 1.0),
                              (203, "kick", 1.0), (215, "crack", 1.0), (228, "throw", 1.0)):
            entry = self.sounds[f"SE{i}"]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual((entry["src3d"], entry["gain"], entry["muteg"]), ("NORMAL", gain, 0))
            self.assertEqual(entry["detune"], 0.1 if i == 202 else 0.0)

    def test_muted_regret_wail(self):
        source = (PLUGIN / "RokuganHazard.sk").read_text(encoding="utf-8")
        turn = source.split("::Rokugan._rt_preturn_regret <-", 1)[1].split("::Rokugan._rt_attack_regret <-", 1)[0]
        shot = 'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "SE416");'
        self.assertEqual(turn.count("::playSound("), 1)
        order = ["r.round == b.turn", "if( phase != 2) return;", 'this.bark( "stop", doji',
                 'this.bark( "wail" + b.turn', shot, "foreach( p in b.members)", 'p.putCondition( "K004")']
        positions = [turn.index(token) for token in order]
        self.assertEqual(positions, sorted(positions))

    def test_regret_wail_sound(self):
        cue = self.sounds["SE416"]
        self.assertEqual(cue["wav"], "/resource/snd/rt_regret_wail.wav")
        self.assertEqual(cue["info"], dict(ch=1, format="16bit", freq=44100, length=56889))
        self.assertEqual((cue["gain"], cue["tags"], cue["muteg"], cue["memcache"]), (.82, 8, 0, 2))
        self.assertEqual(self.sounds["SE224"]["wav"], "/resource/snd/rt_purify.wav")
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        self.assertEqual(skills["S040"]["hitact"]["hitsnd"], "SE224")

    def test_muted_void_cut_in(self):
        source = (PLUGIN / "RokuganVoidCrit.sk").read_text(encoding="utf-8")
        banner = source.split("::Rokugan.cutIn <-", 1)[1].split("::Rokugan.voidShout <-", 1)[0]
        shot = 'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "SE209");'
        self.assertEqual(banner.count("::playSound("), 1)
        self.assertLess(banner.index("band.addChild( n);"), banner.index(shot))
        self.assertLess(banner.index(shot), banner.index("return band;"))
        self.assertNotIn("sevol", banner.split(shot, 1)[0])

    def test_muted_mawashi_slam(self):
        source = (PLUGIN / "RokuganMawashi.sk").read_text(encoding="utf-8")
        slam = source.split("local slam = function(", 1)[1].split("local BIG =", 1)[0]
        gate = "if( !::isNoSound() && ::soundmanager.sevol > 0.0){"
        sounds, after = slam.split(gate, 1)[1].split("}", 1)
        self.assertEqual(slam.count("::playSound("), 3)
        self.assertEqual(" ".join(sounds.split()), '::playSound( "SE200"); ::playSound( "SE111"); if( void_) ::playSound( "SE300");')
        self.assertIn("::Rokugan.heroMark(", after)
        self.assertNotIn("return", slam)
        self.assertIn("slam( stage, dst, isVoid); cmd.hitAction( dmg);", source)

    def test_magic(self):
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        items = json.loads((PROJECT / "data/item.json").read_bytes())
        for i, name, gain in ((220, "healing", 1.0), (222, "revive", 1.1), (224, "purify", 0.9),
                              (225, "bell", 1.1), (229, "cast", 1.0), (232, "war_drum", 1.0), (234, "ward", 1.1)):
            entry = self.sounds[f"SE{i}"]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual((entry["src3d"], entry["gain"], entry["muteg"]), ("NORMAL", gain, 0))
        for skill, code in (("S035", "SE220"), ("S038", "SE220"), ("S040", "SE224"), ("S043", "SE222"),
                            ("S045", "SE234"), ("S046", "SE234"), ("S047", "SE232")):
            self.assertEqual(skills[skill]["useact"]["usesnd"], "SE229")
            self.assertEqual(skills[skill]["hitact"]["hitsnd"], code)
        self.assertEqual(items["I020"]["hitact"]["hitsnd"], "SE225")

    def test_combat_intros(self):
        for key, name, first_repeat, frames in (("MU104", "battle", 240545, 2886545),
                                                 ("MU105", "boss", 278526, 3342316),
                                                 ("MU115", "boss_oni", 306783, 3374609),
                                                 ("MU116", "duel", 252000, 2772000),
                                                 ("MU117", "intrigue", 230087, 3681391),
                                                 ("MU118", "miniboss", 115043, 1955739),
                                                 ("MU119", "final1", 588000, 4116000),
                                                 ("MU120", "final2", 246960, 3704400),
                                                 ("MU121", "final3", 529200, 6350400),
                                                 ("MU122", "orochi", 336000, 3696000),
                                                 ("MU123", "okura", 407077, 4884923)):
            data = self.music[key]
            self.assertEqual(data["wav"], f"/resource/bgm/rt_{name}.ogg")
            self.assertEqual((data["startpoint"], data["looppoint"], data["endpoint"]), (0, first_repeat, -1))
            self.assertEqual(data["info"]["length"], frames)

    def test_elemental_hits(self):
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        src = (PROJECT / "src/rpg/setting/SkillTypes.sk").read_text(encoding="utf-8")
        block = src.split("local impacts = #{")[1].split("};")[0]
        mapped = dict(re.findall(r'(S[0-9]+)="(SE[0-9]+)"', block))
        for n, name in ((240, "ember"), (241, "icicle"), (242, "frost"), (243, "inferno")):
            self.assertEqual(self.sounds[f"SE{n}"]["wav"], f"/resource/snd/rt_{name}.wav")
        for key, cue in (("S138", "SE243"), ("S326", "SE240"), ("S458", "SE240"), ("S677", "SE242")):
            self.assertEqual(mapped[key], cue)
        for key in mapped:
            self.assertIn(skills[key]["hitact"]["hitsnd"], ("SE201", "SE204"))
        for key in ("S003", "S100", "S111", "S321", "S523", "S596", "S606", "S764", "S789"):
            self.assertNotIn(key, mapped)

    def test_watchtower_horn(self):
        horn = self.sounds["SE340"]
        self.assertEqual(horn["wav"], "/resource/snd/rt_watch_horn.wav")
        self.assertEqual((horn["src3d"], horn["muteg"], horn["detune"]), ("WIDE", 0, 0))
        self.assertEqual(horn["info"], dict(ch=1, format="16bit", freq=44100, length=60858))
        # The wall sheds debris 1450 ms after the alarm begins at the stair.
        self.assertLess(horn["info"]["length"] * 1000, horn["info"]["freq"] * 1450)

    def test_cavern_water(self):
        script = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        chambers = script.split("local caverns = {")[1].split("};")[0]
        rooms = set(re.findall(r"M[0-9]+", chambers))
        expected = {130, 131, 132, 133, 181, 183, 397, 398, 405, 406, 407, *range(480, 490)}
        self.assertEqual(rooms, {f"M{i}" for i in expected})
        self.assertEqual(self.sounds["SE326"]["wav"], "/resource/snd/rt_rill.ogg")
        for m in rooms:
            music = {"M482": "MU102", "M407": "MU111"}.get(m, "MU103")
            self.assertEqual(self.maps[m]["bgmid"], music, m)
        for m in ("M148", "M153", "M335", "M384", "M385"):
            self.assertEqual(self.maps[m]["bgmid"], "MU103")
            self.assertNotIn(m, rooms)
        for key, frames in (("MU103", 4233600), ("MU109", 2919724)):
            item = self.music[key]
            self.assertEqual((item["looppoint"], item["info"]["length"]), (0, frames))

    def test_menu_one_shots(self):
        expected = (
            ("click", 2803, 0.35, 0), ("select", 5620, 0.7, 2), ("noeffect", 3387, 0.5, 0),
            ("apply", 29065, 0.95, 2), ("back", 14384, 0.4, 2), ("open", 22982, 0.5, 0),
        )
        for i, (name, frames, gain, group) in enumerate(expected):
            key = f"SE{i:03d}"
            cue = self.sounds[key]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_ui_{name}.wav")
            self.assertEqual(cue["info"], dict(ch=2, format="16bit", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["muteg"], cue["tags"]), (gain, group, 1))
            self.assertEqual((cue["memcache"], cue["src3d"]), (2 if i == 5 else 4, "3D_OFF"))
            with wave.open(str(PROJECT / cue["wav"].lstrip("/"))) as pcm:
                self.assertEqual(pcm.readframes(1), bytes(4))
                pcm.setpos(frames - 1)
                self.assertEqual(pcm.readframes(1), bytes(4))

    def test_muted_powder_keg(self):
        source = (PLUGIN / "RokuganHazard.sk").read_text(encoding="utf-8")
        blast = source.split("::Rokugan.blowKeg <-", 1)[1].split("::Rokugan._rt_attack_keg <-", 1)[0]
        shot = 'if( !::isNoSound() && ::soundmanager.sevol > 0.0) ::playSound( "SE111");'
        self.assertEqual(blast.count("::playSound("), 1)
        order = ["k.escaped) return;", "this.fade( k);", 'this.pop( k, "BOOM"', shot, "screenEffectOn(",
                 "c.HP = Math.max( 1, c.HP - n);", 'this.bark( "wet" + b.turn']
        positions = [blast.index(token) for token in order]
        self.assertEqual(positions, sorted(positions))

    def test_effects_cache_survives_muted_launch(self):
        engine = (PROJECT / "system/sound/SoundManager.sk").read_text(encoding="utf-8")
        factory = engine.split("function createSoundPlayable(", 1)[1].split("return sp;", 1)[0]
        self.assertNotIn("sevol", factory)
        self.assertIn('sp.gain = (v["gain"] || 1.0)*referenceGain;', factory)
        defaults = (PROJECT / "ClientConfig.sk").read_text(encoding="utf-8")
        menu = (PROJECT / "src/rpg/ui/SystemMenuUI.sk").read_text(encoding="utf-8")
        level = int(re.search(r"\bsevol\s*=\s*(\d+),", defaults)[1])
        step = float(re.search(r"setSEVolume\(\s*val\s*\*\s*([\d.]+)\)", menu)[1])
        initial, scale = re.search(r"referenceGain\s*=\s*(\d+)\s*\*\s*([\d.]+);", factory).groups()
        self.assertAlmostEqual(int(initial) * float(scale), level * step)

    def test_muted_menu_scope(self):
        script = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        shots = script.split("local menuShots = {")[1].split("};")[0]
        one_shots = {"ui_move", *(f"SE{i:03d}" for i in (*range(6), 9, 11, 12, 13, 14, 17, 18, 20, 332))}
        self.assertEqual(set(re.findall(r"(\w+)\s*=", shots)), one_shots)
        for key in one_shots - {"ui_move"}:
            self.assertEqual(self.sounds[key]["tags"], 1)
            self.assertEqual(self.sounds[key]["src3d"], "3D_OFF")
        aliases = (PROJECT / "src/rpg/RPGConstants.sk").read_text(encoding="utf-8")
        self.assertRegex(aliases, r'"ui_move"\s*=\s*"SE000"')

    def test_shadowlands_wind(self):
        script = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        ids = set(re.findall(r"M[0-9]+", script.split("local wastes = {")[1].split("};")[0]))
        expected = [*range(171, 178), *range(458, 461), *range(465, 470)]
        self.assertEqual(ids, {f"M{i}" for i in expected})
        for mid in ids:
            self.assertEqual(self.maps[mid]["bgmid"], "MU111")
        self.assertTrue(ids.isdisjoint({"M154", "M354", "M407", "M461", "M462", "M463", "M497"}))
        self.assertEqual(self.sounds["SE327"]["wav"], "/resource/snd/rt_ash_wind.ogg")
        for song, frames in (("MU110", 2565818), ("MU111", 3969000)):
            entry = self.music[song]
            self.assertEqual((entry["startpoint"], entry["looppoint"], entry["info"]["length"]), (0, 0, frames))

    def test_battle_speech_mix(self):
        source = (PROJECT / "src/rpg/action/ManualMoveAction.sk").read_text(encoding="utf-8")
        sounds = source.split("function snd( x){")[1].split("function phase(")[0]
        spells = sounds.split("local spells = #{")[1].split("}")[0]
        ids = set(re.findall(r"SE[0-9]+", spells))
        self.assertEqual(ids, {"SE229", "SE220", "SE234", "SE240", "SE242", "SE243"})
        self.assertIn("voice.isPlaying()", sounds)
        self.assertIn('::rpgstage["battle"]', sounds)
        for key in ids:
            self.assertEqual(self.sounds[key]["src3d"], "NORMAL")

    def test_result_cue_repeat_points(self):
        # A one-time fanfare or short piece leads into a repeating section.
        for song, alias, name, intro, frames in (
            ("MU112", "MU021", "victory", 328745, 1142899),
            ("MU113", "MU022", "inn", 604800, 957600),
            ("MU114", "MU017", "fall", 784000, 1136800),
        ):
            for code in (song, alias):
                entry = self.music[code]
                self.assertEqual(entry["wav"], f"/resource/bgm/rt_{name}.ogg")
                self.assertEqual((entry["startpoint"], entry["looppoint"], entry["endpoint"]), (0, intro, -1))
                self.assertEqual(entry["info"]["length"], frames)
        self.assertEqual(self.sounds["SE111"]["wav"], "/resource/snd/rt_fall.wav")

    def test_finale_and_postgame_music(self):
        groups = self.maps["M001"]["encount"]
        for group, song in ((167, "MU119"), (168, "MU120"), (169, "MU121"), (175, "MU119"),
                            (172, "MU123"), (173, "MU122")):
            self.assertEqual(groups[group]["bgmid"], song)

    def test_title_and_ending_music(self):
        for song, name, intro, frames, scenes in (
            ("MU124", "travelers", 378000, 3780000, ("M000", "M444", "M455")),
            ("MU125", "ending", 0, 5880000, ("M456",)),
        ):
            entry = self.music[song]
            self.assertEqual(entry["wav"], f"/resource/bgm/rt_{name}.ogg")
            self.assertEqual((entry["startpoint"], entry["looppoint"], entry["endpoint"]), (0, intro, -1))
            self.assertEqual(entry["info"]["length"], frames)
            for scene in scenes:
                self.assertEqual(self.maps[scene]["bgmid"], song)

    def test_west_marsh(self):
        script = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        self.assertIn('if( mid == "M356" || mid == "M357") return night ? "SE329" : "SE328"', script)
        for code, name, frames in (("SE328", "reeds", 2249100), ("SE329", "frogs", 1962450)):
            entry = self.sounds[code]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{name}.ogg")
            self.assertEqual((entry["info"]["ch"], entry["info"]["length"]), (2, frames))
        for mid in ("M356", "M357", "M358"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU111")
        self.assertEqual(self.maps["M355"]["bgmid"], "MU109")

    def test_game_feedback_sounds(self):
        for i, name, frames, gain, group in (
            (11, "file", 35377, 1.0, 4),
            (12, "problem", 23099, 0.8, 4),
            (13, "command", 18740, 0.5, 0),
            (18, "complete", 38571, 0.8, 0),
        ):
            cue = self.sounds[f"SE{i:03d}"]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_ui_{name}.wav")
            self.assertEqual(cue["info"], dict(ch=2, format="16bit", freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["muteg"], cue["tags"]), (gain, group, 1))
            self.assertEqual((cue["memcache"], cue["src3d"]), (2, "3D_OFF"))
            with wave.open(str(PROJECT / cue["wav"].lstrip("/"))) as pcm:
                self.assertEqual(pcm.readframes(1), bytes(4))
                pcm.setpos(frames - 1)
                self.assertEqual(pcm.readframes(1), bytes(4))

    def test_parapet(self):
        for code, key, frames, tag in (("SE263", "parapet_rush", 16610, 4),
                                       ("SE127", "broken_steel", 131726, 2)):
            entry = self.sounds[code]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_{key}.wav")
            self.assertEqual(entry["info"], {"ch": 1, "format": "16bit", "freq": 44100, "length": frames})
            self.assertEqual((entry["gain"], entry["src3d"], entry["muteg"], entry["tags"]),
                             (1.0, "NORMAL", 0, tag))
            if code == "SE127":
                with wave.open(str(PROJECT / entry["wav"].lstrip("/"))) as pcm:
                    # The visible blade tip reaches the parapet 710 ms after impact.
                    def peak(a, b):
                        pcm.setpos(round(a * 44100))
                        data = pcm.readframes(round((b - a) * 44100))
                        return max(abs(v) for v, in struct.iter_unpack("<h", data))

                    impact = peak(0, .35)
                    shard = peak(.69, .76)
                    self.assertGreater(shard, peak(.46, .65))
                    self.assertGreater(impact, 2 * shard)
                    self.assertLess(peak(1.45, 2.98), 128)

    def test_garden_ponds(self):
        theme = self.music["MU135"]
        self.assertEqual(theme["wav"], "/resource/bgm/rt_garden.ogg")
        self.assertEqual((theme["info"]["length"], theme["startpoint"], theme["looppoint"]), (2646000, 0, 0))
        for key, name, frames in (("SE330", "iris_pond", 2403450), ("SE331", "willow_pond", 1852200)):
            cue = self.sounds[key]
            self.assertEqual(cue["wav"], f"/resource/snd/rt_{name}.ogg")
            self.assertEqual(cue["info"], {"ch": 2, "format": "ogg", "freq": 44100, "length": frames})

        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        ponds = env.split("local gardenPonds = {", 1)[1].split("};", 1)[0]
        places = set(re.findall(r"M[0-9]{3}", ponds))
        self.assertEqual(places, {"M211", "M281", "M548", "M549", "M550", "M555",
                                  "M570", "M571", "M572", "M577", "M588"})
        self.assertIn('if( mid in gardenPonds) return night ? "SE331" : "SE330";', env)
        clock = (PLUGIN / "RokuganDayNightData.sk").read_text(encoding="utf-8")
        water = clock.split("::Rokugan.DN_WATER <- {", 1)[1].split("};", 1)[0]
        self.assertLessEqual(places, set(re.findall(r"M[0-9]{3}", water)))
        for mid in places:
            self.assertEqual(self.maps[mid]["bgmid"], "MU135" if mid in {"M211", "M281"} else "MU106")

    def test_wrestling_and_reward_cues(self):
        for i, name, frames, gain, group in (
            (9, "alert", 33792, 0.6, 4),
            (14, "lvup", 87111, 0.4, 5),
            (17, "item", 43072, 0.6, 4),
            (20, "turn", 50156, 0.55, 0),
        ):
            cue = self.sounds[f"SE{i:03d}"]
            ext = "ogg" if i == 14 else "wav"
            fmt = "ogg" if i == 14 else "16bit"
            self.assertEqual(cue["wav"], f"/resource/snd/rt_ui_{name}.{ext}")
            self.assertEqual(cue["info"], dict(ch=2, format=fmt, freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["muteg"], cue["tags"]), (gain, group, 1))
            self.assertEqual((cue["memcache"], cue["src3d"]), (2, "3D_OFF"))
        event = (PROJECT / "src/rpg/RPGEvent.sk").read_text(encoding="utf-8")
        award = event.split("function expOp(", 1)[1].split("function itemOp(", 1)[0]
        self.assertLess(award.index('"SE017"'), award.index("sleep( 500)"))
        self.assertLess(award.index("sleep( 500)"), award.index('"SE014"'))

    def test_bonus_sound(self):
        self.assertEqual(self.sounds["SE332"]["wav"], "/resource/snd/rt_bonus.wav")
        for name, condition in (("RokuganCooking.sk", "combo % 10 == 0"), ("RokuganMini3D.sk", "perfectAt")):
            script = (PLUGIN / name).read_text(encoding="utf-8")
            self.assertNotIn('"SE207"', script)
            uses = [line for line in script.splitlines() if '"SE332"' in line]
            self.assertEqual(len(uses), 1)
            self.assertIn(condition, uses[0])
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        for key in ("S012", "S014"):
            hit = skills[key]["hitact"]
            self.assertEqual((hit["hitsnd"], hit["hitdelay"]), ("SE207", 100))

    def test_thrust_sound(self):
        cue = self.sounds["SE207"]
        self.assertEqual(cue["wav"], "/resource/snd/rt_thrust.wav")
        self.assertEqual((cue["src3d"], cue["tags"], cue["gain"]), ("NORMAL", 8, 1.3))
        self.assertEqual((cue["info"]["ch"], cue["info"]["length"]), (1, 21008))

    def test_muted_skill_one_shots(self):
        source = (PROJECT / "src/rpg/action/ManualMoveAction.sk").read_text(encoding="utf-8")
        sounds = source.split("function snd( x){")[1].split("function phase(")[0]
        shots = sounds.split("local shots = #{")[1].split("}")[0]
        ids = set(re.findall(r"SE[0-9]+", shots))
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        wanted = {"SE209", "SE210", "SE215"}  # shield, miss and critical
        for skill in skills.values():
            for phase in ("use", "atk", "hit"):
                key = (skill.get(phase + "act") or {}).get(phase + "snd")
                if key:
                    wanted.add(key)
        self.assertEqual(ids, wanted)
        self.assertIn("::soundmanager.sevol <= 0.0", sounds)
        self.assertIn('!x["loop"]', sounds)
        for key in ids:
            entry = self.sounds[key]
            self.assertEqual((entry["muteg"], entry["src3d"]), (0, "NORMAL"))

    def test_encounter_and_retreat(self):
        for sid, name, fmt, frames, gain, tags, position in (
            ("SE015", "ui_encounter.ogg", "ogg", 76023, 1.1, 16, "3D_OFF"),
            ("SE110", "act_runaway.wav", "16bit", 57454, 0.9, 4, "NORMAL"),
        ):
            cue = self.sounds[sid]
            self.assertEqual(cue["wav"], "/resource/snd/rt_" + name)
            self.assertEqual(cue["info"], dict(ch=2, format=fmt, freq=44100, length=frames))
            self.assertEqual((cue["gain"], cue["tags"], cue["src3d"]), (gain, tags, position))
            self.assertEqual((cue["memcache"], cue["muteg"]), (0, 0))
        macros = json.loads((PROJECT / "data/macro.json").read_bytes())
        start = macros["X003"]["cmdblock"]
        self.assertEqual((start[0]["cmd"], start[0]["sndid"], start[0]["who"]), ("cmd_snd", "SE015", 0))
        self.assertEqual((start[2]["time"], start[3]["cmd"]), (100, "cmd_battle1"))
        leave = macros["X004"]["cmdblock"]
        self.assertEqual((leave[-2]["cmd"], leave[-2]["sndid"], leave[-2]["_var"]["who"]),
                         ("cmd_snd", "SE110", "ATKCHR"))
        self.assertEqual((leave[-1]["cmd"], leave[-1]["result"]), ("cmd_battleend", 0))

    def test_sumai_muted_crowd(self):
        ring = (PLUGIN / "RokuganSumai.sk").read_text(encoding="utf-8")
        shout = ring.split("function shout(", 1)[1].split("function soundStep(", 1)[0]
        step = ring.split("function soundStep(", 1)[1].split("function quiet(", 1)[0]
        for block, timer in ((shout, "shoutT = 1500.0"), (step, "bedT -= dt")):
            self.assertLess(block.index(timer), block.index("::soundmanager.sevol <= 0.0"))
            self.assertLess(block.index("::soundmanager.sevol <= 0.0"), block.index("playCrowd("))
        self.assertLess(step.index("::soundmanager.sevol <= 0.0"), step.index("bedT = 15500.0"))
        self.assertNotIn("gain *= 0.6", shout)

    def test_sumai_commentary_mix(self):
        ring = (PLUGIN / "RokuganSumai.sk").read_text(encoding="utf-8")
        audio = ring.split("function playCrowd(", 1)[1].split("function quiet(", 1)[0]
        self.assertIn("talkSp && talkSp.isPlaying()", audio)
        self.assertIn("base = gain", audio)
        self.assertIn("sp.setVolume(", audio)
        self.assertIn("stopCrowd()", audio)
        self.assertNotIn("voiceSay", audio)
        self.assertNotIn("setBGMVolume", audio)
        close = ring.split("function close(){", 1)[1].split("super.close()", 1)[0]
        self.assertIn("stopCrowd()", close)

    def test_sumai_crowd_recordings(self):
        names = ("murmur", "busy", "cheer1", "cheer2", "roar", "ooh", "laugh", "name")
        frames = (793800, 793800, 141120, 149940, 286650, 123479, 141120, 246959)
        for i, (name, count) in enumerate(zip(names, frames), 302):
            entry = self.sounds[f"SE{i}"]
            self.assertEqual(entry["wav"], f"/resource/snd/rt_crowd_{name}.ogg")
            self.assertEqual(entry["info"], dict(ch=2, format="ogg", freq=44100, length=count))
            self.assertEqual((entry["src3d"], entry["muteg"], entry["tags"]), ("3D_OFF", 0, 1))
        ring = (PLUGIN / "RokuganSumai.sk").read_text(encoding="utf-8")
        self.assertIn("bedT = 15500.0", ring)
        self.assertIn('hot ? "SE303" : "SE302"', ring)

    def test_watch_terraces(self):
        for sid, name, frames, gain in (("SE333", "banner", 2072700, .41),
                                        ("SE334", "eaves", 1940400, .43)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{name}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local watchTerraces = {", 1)[1].split("};", 1)[0]
        sites = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(sites, {"M545", "M556", "M567", "M578", "M589", "M600", "M611", "M622"})
        self.assertIn('if( mid in watchTerraces) return night ? "SE334" : "SE333";', env)
        for mid in sites:
            self.assertTrue(self.maps[mid]["name"].endswith(" - Watch terrace"))
            self.assertEqual(self.maps[mid]["bgmid"], "MU101" if mid in {"M600", "M611"} else "MU106")

    def test_hiruma_castle_score(self):
        rooms = ("M461", "M462", "M184", "M185", "M186")
        assigned = {mid for mid, m in self.maps.items() if m.get("bgmid") == "MU145"}
        self.assertEqual(assigned, set(rooms))
        score = self.music["MU145"]
        self.assertEqual(score["wav"], "/resource/bgm/rt_fathers_map.ogg")
        self.assertEqual((score["startpoint"], score["looppoint"], score["endpoint"]), (0, 0, -1))
        self.assertEqual(score["info"], {"ch": 2, "format": "ogg", "freq": 44100, "length": 4630500})
        self.assertEqual(self.maps["M460"]["bgmid"], "MU111")
        self.assertEqual(self.maps["M463"]["bgmid"], "MU106")
        for mid, arena, count in (("M461", "M803", 5), ("M462", "M808", 4),
                                  ("M184", "M803", 3), ("M186", "M847", 4)):
            groups = self.maps[mid]["encount"]
            self.assertEqual([(g["mapid"], g["bgmid"]) for g in groups], [(arena, "MU104")] * count)
        okura, = [g for g in self.maps["M001"]["encount"] if g["gid"] == 172]
        self.assertEqual((okura["bgmid"], okura["mapid"]), ("MU123", "M808"))

    def test_west_tower_score(self):
        rooms = ("M278", "M279", "M280")
        assigned = {mid for mid, m in self.maps.items() if m.get("bgmid") == "MU144"}
        self.assertEqual(assigned, set(rooms))
        score = self.music["MU144"]
        self.assertEqual(score["wav"], "/resource/bgm/rt_silent_stair.ogg")
        self.assertEqual((score["startpoint"], score["looppoint"], score["endpoint"]), (0, 0, -1))
        self.assertEqual(score["info"], {"ch": 2, "format": "ogg", "freq": 44100, "length": 4515840})
        self.assertEqual(self.maps["M242"]["bgmid"], "MU106")
        for low, step, high in (("M242", "#22#", "M278"), ("M278", "#2#", "M279"), ("M279", "#2#", "M280")):
            self.assertEqual(self.maps[low]["event"][step]["dest"]["mapid"], high)
            self.assertEqual(self.maps[high]["event"]["#1#"]["dest"]["mapid"], low)
        fights = [row for mid in rooms for row in self.maps[mid]["encount"]]
        self.assertEqual([(r["bgmid"], r["mapid"]) for r in fights], [("MU104", "M843")] * 6)
        ghost, = [row for row in self.maps["M001"]["encount"] if row["gid"] == 78]
        self.assertEqual((ghost["bgmid"], ghost["mapid"]), ("MU118", "M843"))

    def test_archive_halls(self):
        halls = {m for m, data in self.maps.items() if data.get("bgmid") == "MU143"}
        self.assertEqual(halls, {"M503", "M508", "M513", "M518", "M523", "M528", "M533", "M626"})
        song = self.music["MU143"]
        self.assertEqual(song["wav"], "/resource/bgm/rt_archive.ogg")
        self.assertEqual((song["startpoint"], song["looppoint"], song["endpoint"]), (0, 0, -1))
        self.assertEqual(song["info"]["length"], 96 * 44100)
        for mid in halls:
            self.assertTrue(self.maps[mid]["name"].endswith("3F - archives and strategy halls"))
            for stair, back in (("#1#", "#2#"), ("#2#", "#1#")):
                other = self.maps[self.maps[mid]["event"][stair]["dest"]["mapid"]]
                self.assertEqual(other["bgmid"], "MU106")
                self.assertEqual(other["event"][back]["dest"]["mapid"], mid)
        for mid in ("M231", "M232", "M233", "M263", "M296"):
            self.assertEqual(self.maps[mid]["bgmid"], "MU107")
        self.assertEqual(self.maps["M261"]["bgmid"], "MU103")

    def test_stable_yards(self):
        for sid, key, frames, gain in (("SE335", "hayloft", 2116800, .40),
                                       ("SE336", "nighthay", 2028600, .42)):
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{key}.ogg")
            self.assertEqual(sound["info"], dict(ch=2, format="ogg", freq=44100, length=frames))
            self.assertEqual((sound["tags"], sound["gain"], sound["memcache"]), (2, gain, 0))
        env = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        route = env.split("local stableYards = {", 1)[1].split("};", 1)[0]
        yards = set(re.findall(r"M[0-9]{3}", route))
        self.assertEqual(yards, {"M536", "M547", "M558", "M569", "M580", "M591", "M602", "M613"})
        self.assertIn('if( mid in stableYards) return night ? "SE336" : "SE335";', env)
        for mid in yards:
            self.assertTrue(self.maps[mid]["name"].endswith(" - Stables and stores"))
            self.assertEqual(self.maps[mid]["bgmid"], "MU101" if mid in {"M591", "M602"} else "MU106")

    def test_trial_stamps(self):
        case = json.loads((PROJECT / "resource/trial/phoenix_trial.json").read_bytes())
        props = (PLUGIN / "RokuganTrial.sk").read_text(encoding="utf-8")
        for role, sid, name in (("objection", "SE370", "objection"), ("overruled", "SE371", "overruled"),
                                ("gavel", "SE372", "gavel"), ("flash", "SE373", "sleeve"),
                                ("present", "SE374", "exhibit"), ("murmur", "SE375", "gallery")):
            self.assertEqual(case["sfx"][role], sid)
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_trial_{name}.wav")
            self.assertEqual((sound["src3d"], sound["tags"], sound["muteg"]), ("3D_OFF", 1, 0))
            self.assertEqual((sound["info"]["ch"], sound["info"]["freq"]), (2, 44100))
            if role not in ("objection", "overruled"):
                self.assertIn(f"courtSound( trD.sfx.{role});", props)
        self.assertIn("!::isNoSound() && ::soundmanager.sevol > 0.0", props)
        stamp = props.split("function stampLands( red){", 1)[1].split("function showBig", 1)[0]
        self.assertIn("courtSound( red ? trD.sfx.overruled : trD.sfx.objection);", stamp)
        self.assertNotIn("sfxPlay", stamp)
        self.assertIn("if( !gStampDown){ gStampDown = true; stampLands( red); }", props)
        slam = float(re.search(r"SLAM = ([0-9.]+)", props).group(1))
        paper = self.sounds["SE374"]["info"]
        self.assertLess(1000 * paper["length"] / paper["freq"], slam)
        for role, sid in (("cursor", "SE001"), ("press", "SE000"), ("wrong", "SE004"),
                          ("win", "SE018"), ("lose", "SE012")):
            self.assertEqual(case["sfx"][role], sid)
            self.assertIn(f"sfxPlay( trD.sfx.{role});", props)

    def test_cellar_cask(self):
        props = (PLUGIN / "RokuganSceneProps.sk").read_text(encoding="utf-8")
        self.assertIn('if(mapid=="M153") cellarLid(this,dt);', props)
        cask = props.split("local caskSound=", 1)[1].split("::RPGStage.updateStageBody", 1)[0]
        self.assertIn("::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.", cask)
        self.assertIn("a.lid.playSound(sid)", cask)
        self.assertLess(cask.index("if(!st.mainevent)"), cask.index("local before=s.age;"))
        self.assertIn('if(before<532.) caskSound(a,"SE367");', cask)
        self.assertIn('if(k=="lift" && before<52. && s.age>=52.) caskSound(a,"SE368");', cask)
        self.assertIn('if(k=="lower" && before<1430. && s.age>=1430.) caskSound(a,"SE369");', cask)
        for sid, name, frames, gain in (("SE367", "wax", 5821, .68),
                                       ("SE368", "lift", 30870, .78),
                                       ("SE369", "settle", 10849, .69)):
            self.assertEqual(props.count(sid), 1)
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_cask_{name}.wav")
            self.assertEqual(sound["info"], dict(ch=1, format="16bit", freq=44100, length=frames))
            self.assertEqual((sound["src3d"], sound["tags"], sound["gain"]), ("NORMAL", 6, gain))
            self.assertEqual((sound["memcache"], sound["muteg"]), (2, 0))
        self.assertNotIn("SE353", cask)  # Separate barrel search sound.

    def test_hidden_find_sounds(self):
        objects = {
            "behind a crate": ("SE349", "crate"),
            "under a loose stone": ("SE350", "stone"),
            "on the back of a shelf": ("SE351", "shelf"),
            "between the sacks": ("SE352", "sacks"),
            "inside a barrel": ("SE353", "barrel"),
            "in an old jar": ("SE354", "jar"),
        }
        for sid, name in objects.values():
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_find_{name}.wav")
            self.assertEqual((sound["src3d"], sound["info"]["ch"], sound["muteg"]), ("NORMAL", 1, 0))
        finds = json.loads(Path(__file__).with_name("hidden_finds.json").read_bytes())
        self.assertEqual({f["where"] for group in finds.values() for f in group}, set(objects))
        for mid, group in finds.items():
            for find in group:
                flag = find["flag"]
                events = self.maps[mid]["event"].values()
                hits = [ev for ev in events if any(c.get("lvar") == flag for page in ev.get("page", [])
                                                    for c in page["cmdblock"])]
                self.assertEqual(len(hits), 1, mid)
                event = hits[0]
                self.assertEqual(event["pos"][0:3:2], [find["x"], find["z"]])
                first, again = event["page"]
                self.assertEqual((first["trigger"], first["reqs"], again["trigger"]), (1, None, 1))
                sound, reveal, reward, result, done = first["cmdblock"]
                where = find["where"]
                self.assertEqual(sound, {"cmd": "cmd_snd", "sndid": objects[where][0], "who": 2, "ch": 0, "vol": 100})
                self.assertEqual(reveal["text"], f"Something is tucked {where}.")
                self.assertEqual(reward, {"cmd": "cmd_itemop", "itemid": find["item"], "op": 0, "num": find["num"], "LV": 1})
                amount = "" if find["num"] == 1 else f" x{find['num']}"
                self.assertEqual(result["text"], f"Got {find['label']}{amount}.")
                self.assertEqual(done, {"cmd": "cmd_compute", "lvar": flag, "op": "=", "rvar": True})
                self.assertEqual(again["reqs"], [{"lvar": flag, "op": "==", "rvar": True}])
                self.assertEqual(len(again["cmdblock"]), 1)
                self.assertEqual(again["cmdblock"][0]["text"], "Nothing else " + where.replace("a ", "the ", 1) + ".")

    def test_castle_search_sounds(self):
        cases = {
            "SE376": ("seal_case", 505, 1400, [540, 551, 562, 573, 584, 595, 606, 617]),
            "SE377": ("incense_packet", 506, 1403, [542, 553, 564, 575, 586, 597, 608, 619]),
            "SE378": ("bound_records", 508, 1463, [504, 509, 514, 519, 524, 529, 534, 627]),
        }
        for sid, (name, item, base, sites) in cases.items():
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_{name}.wav")
            self.assertEqual((sound["src3d"], sound["info"]["ch"], sound["muteg"]), ("NORMAL", 1, 0))
            cue = {"cmd": "cmd_snd", "sndid": sid, "who": 2, "ch": 0, "vol": 100}
            for i, site in enumerate(sites):
                mid = f"M{site}"
                events = self.maps[mid]["event"].values()
                taken, found = f"G{base + 6*i}", f"G{base + 6*i + 1}"
                expected = [{"lvar": taken, "op": "==", "rvar": True},
                            {"lvar": found, "op": "==", "rvar": False}]
                blocks = [page["cmdblock"] for event in events if event.get("reqs0") == expected
                          for page in event.get("page", []) if page["trigger"] == 1]
                self.assertEqual(len(blocks), 1, mid)
                cmds = blocks[0]
                self.assertEqual(cmds[0], cue, mid)
                self.assertEqual(cmds[1]["cmd"], "cmd_showmsg")
                self.assertEqual(cmds[2], {"cmd": "cmd_itemop", "itemid": f"I{item + 4*i}",
                                           "op": 0, "num": 1, "LV": 1})
                self.assertEqual(cmds[4], {"cmd": "cmd_compute", "lvar": found, "op": "=", "rvar": True})
        raw = (PROJECT / "data/map.json").read_bytes()
        for sid in cases:
            self.assertEqual(raw.count(f'"{sid}"'.encode()), 8)

    def test_muika_discoveries(self):
        code = (PLUGIN / "RokuganSceneProps.sk").read_text(encoding="utf-8")
        section = code[code.index("local dumpFoley="):code.index("::RPGStage.rtKumpei")]
        self.assertIn('lift ? "SE457" : key=="earth" ? "SE458" : "SE459"', section)
        self.assertIn('key!="earth" && key!="cry"', section)
        self.assertIn('::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.', section)
        self.assertIn('who._setstopfunc("rt_dump_foley",close)', section)
        self.assertEqual(section.count('dumpFoley(::rpgstage,s,key);'), 1)
        for n, (stem, wait) in enumerate([("tarp", 940), ("stir", 720), ("surge", 570)]):
            sound = self.sounds[f"SE{457 + n}"]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_silk_earth_{stem}.wav")
            self.assertEqual((sound["src3d"], sound["info"]["ch"]), ("NORMAL", 1))
            self.assertLess(1000 * sound["info"]["length"] / sound["info"]["freq"], wait - 150)

    def test_gallery_brush_contact(self):
        code = (PLUGIN / "RokuganGallery.sk").read_text(encoding="utf-8")
        section = code[code.index("local endInk="):]
        self.assertEqual(section.count('playSound("SE465")'), 1)
        self.assertIn('st.mapid=="M499" && st.mainevent.evid==13', section)
        self.assertIn('s.next==10 && s["ink"] && t<14.', section)
        self.assertIn('!::isNoSound() && !::soundmanager.pause && ::soundmanager.sevol>0.', section)
        self.assertIn('_setstopfunc("rt_brush_sound"', section)
        self.assertIn('rtGallery.ink.owner!=mainevent', section)
        sound = self.sounds["SE465"]
        self.assertLess(section.index("d.setVisible(true)"), section.index('playSound("SE465")'))
        self.assertLess(section.index('playSound("SE465")'), section.index('s.next++;'))
        self.assertEqual(sound["wav"], "/resource/snd/rt_silk_brush.wav")
        self.assertEqual((sound["src3d"], sound["info"]["ch"]), ("NORMAL", 1))
        self.assertLess(1000 * sound["info"]["length"] / sound["info"]["freq"], 43 * 33.45)

    def test_hoshi_rooftop_contacts(self):
        code = (PLUGIN / "RokuganInnWindow.sk").read_text(encoding="utf-8")
        marks = re.findall(r'\[(\d+)\.,\s*"(SE\d+)"\]', code)
        stems = ["pack", "tube", "scuttle", "jump", "ridge", "vault", "strap", "slide", "heel", "line"]
        # The case clears the pack before the bolt. The second slide sound is the landing.
        self.assertEqual([int(ms) for ms, _ in marks], [114, 539, 925, 1104, 1276, 980, 1562, 846, 1695, 662])
        for i, ((start, sid), stem, end) in enumerate(zip(marks, stems,
                [1260, 850, 1760, 1610, 1920, 1350, 2280, 1695, 2310, 1660])):
            self.assertEqual(sid, f"SE{447 + i}")
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_eaves_{stem}.wav")
            self.assertEqual((sound["src3d"], sound["info"]["ch"]), ("NORMAL", 1))
            duration = 1000 * sound["info"]["length"] / sound["info"]["freq"]
            self.assertLess(int(start) + duration, end)
        self.assertIn('st.mainevent._setstopfunc("rt_window_foley"', code)
        self.assertIn("::isNoSound() || ::soundmanager.pause || ::soundmanager.sevol<=0.", code)
        self.assertIn("before>=c[0] || s.ms<c[0]", code)
        self.assertIn("shot.stop()", code)

    def test_pitchwood_materials(self):
        raw = (PROJECT / "data/map.json").read_bytes()
        for n, material, gain in [(2, "cedar", .685185), (3, "nails", .634259), (4, "resin", .712963)]:
            event = self.maps["M495"]["event"][f"#{n}#"]
            sid = f"SE{442 + n}"
            sound = self.sounds[sid]
            self.assertEqual(sound["wav"], f"/resource/snd/rt_pitchwood_{material}.wav")
            self.assertEqual((sound["src3d"], sound["gain"], sound["info"]["ch"]), ("NORMAL", gain, 1))
            self.assertEqual(len(event["page"]), 2 if n == 4 else 1)
            self.assertEqual(raw.count(f'"{sid}"'.encode()), len(event["page"]))
            for page_no, page in enumerate(event["page"]):
                claimed = f"G{1760 + n}"
                required = {"G1761": True, claimed: False}
                if page_no:
                    required["G1766"] = False
                self.assertEqual(page["reqs"], [dict(lvar=k, op="==", rvar=v) for k, v in required.items()])
                block = page["cmdblock"]
                if page_no:
                    self.assertEqual(block[1]["cmd"], "cmd_battle2")
                    self.assertEqual(block[1]["bgmid"], "MU118")
                    self.assertEqual(block[2], dict(cmd="cmd_compute", lvar="G1766", op="=", rvar=True))
                self.assertEqual(block[-5]["cmd"], "cmd_showmsg")
                self.assertEqual(block[-4], dict(cmd="cmd_itemop", itemid=f"I{573 + n}", LV=1, num=1, op=0))
                self.assertEqual(block[-3], dict(cmd="cmd_snd", sndid=sid, who=2, ch=0, vol=100))
                self.assertEqual(block[-2]["cmd"], "cmd_showmsg")
                self.assertEqual(block[-1], dict(cmd="cmd_compute", lvar=claimed, op="=", rvar=True))

    def test_stable_supply_pickup(self):
        sound = self.sounds["SE337"]
        self.assertEqual(sound["wav"], "/resource/snd/rt_supply_crate.wav")
        self.assertEqual((sound["src3d"], sound["gain"], sound["info"]["ch"]), ("NORMAL", .8, 1))
        cue = {"cmd": "cmd_snd", "sndid": "SE337", "who": 2, "ch": 0, "vol": 100}
        yards = ("M536", "M547", "M558", "M569", "M580", "M591", "M602", "M613")
        for mid, site in self.maps.items():
            events = site.get("event", {})
            self.assertEqual(json.dumps(events).count('"SE337"'), int(mid in yards), mid)
            if mid not in yards:
                continue
            pickups = [(event, page) for event in events.values() for page in event.get("page", [])
                       if cue in page["cmdblock"]]
            self.assertEqual(len(pickups), 1)
            event, page = pickups[0]
            block = page["cmdblock"]
            self.assertEqual((page["trigger"], block[0]), (1, cue))
            self.assertIn("The marked crate contains", block[1]["text"])
            self.assertEqual(block[2]["cmd"], "cmd_itemop")
            found = next(c["lvar"] for c in block if c["cmd"] == "cmd_compute")
            self.assertIn({"lvar": found, "op": "==", "rvar": False}, event["reqs0"])

    def test_coastal_placements(self):
        for m in ("M220", "M304", "M630", "M633", "M634", "M750", "M753"):
            self.assertEqual(self.maps[m]["bgmid"], "MU139", m)
        self.assertEqual(self.maps["M101"]["bgmid"], "MU134")
        self.assertEqual(self.music["MU134"]["wav"], "/resource/bgm/rt_watch.ogg")
        self.assertEqual(self.maps["M102"]["bgmid"], "MU108")
        self.assertEqual(self.music["MU108"]["info"]["length"], 3681391)
        for m in ("M304", "M343"):
            events = json.dumps(self.maps[m]["event"])
            self.assertEqual(events.count('"SE310"'), 1, m)
            self.assertLess(events.index('"SE310"'), events.index("The ferryman pushes off."))

    def test_snowy_passes(self):
        for m in ("M254", "M269", "M270", "M283", "M284", "M422", "M431", "M432", "M433", "M473"):
            self.assertEqual(self.maps[m]["bgmid"], "MU141", m)
        self.assertEqual(self.music["MU141"]["wav"], "/resource/bgm/rt_snowlight.ogg")
        self.assertEqual(self.maps["M434"]["bgmid"], "MU110")  # castle story music

    def test_shrine_courts(self):
        courts = {m for m, data in self.maps.items() if data.get("bgmid") == "MU142"}
        self.assertEqual(courts, {"M542", "M553", "M564", "M575", "M586", "M597", "M608", "M619"})
        self.assertEqual(self.music["MU142"]["wav"], "/resource/bgm/rt_vermilion.ogg")
        self.assertEqual(self.sounds["SE320"]["wav"], "/resource/snd/rt_basin.ogg")
        self.assertEqual(self.maps["M223"]["bgmid"], "MU107")

    def test_environment_and_clock(self):
        script = (PLUGIN / "RokuganAmbience.sk").read_text(encoding="utf-8")
        effects = set(re.findall(r'"(SE\d+)"', script))
        self.assertTrue({f"SE{i}" for i in range(311, 318)} <= effects)
        self.assertIn("SE320", effects)
        for key in effects:
            self.assertEqual(self.sounds[key]["src3d"], "3D_OFF", key)
            self.assertEqual(self.sounds[key]["memcache"], 0, key)
        clock = (PLUGIN / "RokuganDayNight.sk").read_text(encoding="utf-8")
        pairs = re.findall(r'(MU\d+) = "(MU\d+)"', clock)
        for code in ("MU108", "MU139"):
            self.assertEqual(dict(pairs)[code], "MU140")
        self.assertEqual(self.music["MU140"]["wav"], "/resource/bgm/rt_moonwake.ogg")
        self.assertEqual(dict(pairs)["MU141"], "MU137")
        self.assertEqual(dict(pairs)["MU142"], "MU137")
        for day, night in pairs:
            self.assertIn(day, self.music)
            self.assertIn(night, self.music)


if __name__ == "__main__":
    unittest.main()
