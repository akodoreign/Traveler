"""Cash, Charm, current hires and every active Rensei line on his nine contracts."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

import hire_departure
import hirelings

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"

# Existing event signature, including every character line, mood, quest and placement gate.
SITES = {
    11: ("M202", 23, "42560b85d0be3fb1144d2b1bdd55c13efb84869e2ad501b96fbb131dad49017e"),
    12: ("M202", 24, "a890667528debaeb75a98db010f23a5156f5b01b2ca76a17ad4a3ee561e3900c"),
    13: ("M205", 16, "28e02c202e06c6872824c011669b3432d1fe29fb1b7bcdd39f595433d3975734"),
    14: ("M210", 19, "cf748324a912f85ea0707c6ad37e18365e966c41f9c512ce72eb0760da9d44e6"),
    15: ("M210", 20, "0d314cfb5e58dc3bc2ec5729a6b8ebd518de05d23832d1cc27343b8056d09303"),
    16: ("M220", 30, "ee8db32e66ce0f757ca0d34e4eb0f1985ab42e8a2510d3e51ae9f989d2c75300"),
    17: ("M220", 31, "4e98427c3284a440ad9adf4b5b895ede09147a658b2af96b5de9250b6cc0db2f"),
    18: ("M228", 26, "80366364ffa3bc8d33375e289b9b8849937ed9be3ce703d7dde8ba2bb760824d"),
    19: ("M228", 27, "5f99e704fb990f0af27b0dc03620be3cd564204fcdf1e933ea92f362c831ca52"),
}


def fingerprint(ev):
    data = json.dumps(ev, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf8")).hexdigest()


def select(ev, state):
    def pass_all(rules):
        return all((state[q["lvar"]] == q["rvar"]) == (q["op"] == "==") for q in rules or [])
    if not pass_all(ev.get("reqs0")):
        return None
    return next(p["cmdblock"] for p in reversed(ev["page"]) if pass_all(p["reqs"]))


def exercise(body, option, state):
    speech, calls = [], []
    def run(block):
        for cmd in block:
            kind = cmd["cmd"]
            if kind == "cmd_showmsg":
                speech.append(cmd)
            elif kind == "cmd_choices":
                run(cmd["cmdblocks"][option])
            elif kind == "cmd_if":
                rule, = cmd["reqs"]
                assert rule["op"] == ">="
                met = state[rule["lvar"]] >= rule["rvar"]
                if met or len(cmd["cmdblocks"]) > 1:
                    run(cmd["cmdblocks"][int(not met)])
            elif kind == "cmd_moneyop":
                assert cmd["op"] == 1
                state["MONEY"] -= cmd["amount"]
            elif kind == "cmd_compute":
                assert cmd["op"] == "=" and cmd["lvar"] in ("G293", "G294")
                state[cmd["lvar"]] = cmd["rvar"]
            elif kind == "cmd_script":
                calls.append(cmd["code"])
            else:
                raise AssertionError(kind)
    run(body)
    return speech, calls


class Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.jobs = {h["n"]: h for h in hirelings.HIRELINGS if h.get("leader") == "Rensei" and h["charm"]}

    def setUp(self):
        self.assertEqual(set(self.jobs), set(SITES))

    def event(self, n):
        mid, i, _ = SITES[n]
        return self.world[mid]["event"][f"#{i}#"]

    def test_signed_routes_and_exclusions(self):
        for n, (mid, eid, digest) in SITES.items():
            h = self.jobs[n]
            ev = self.event(n)
            self.assertEqual(len(ev["page"]), 2)
            self.assertEqual(fingerprint(dict(ev, page=ev["page"][:1])), digest)
            self.assertEqual(ev["page"][1]["reqs"], [{"lvar": "G1321", "op": "==", "rvar": False}])
            initial = dict(h.get("reqs") or ())
            for slot in range(-1, 8):
                with self.subTest(n=n, slot=slot):
                    state = dict(initial, G1321=slot >= 0, G293=0)
                    self.assertIs(select(ev, state), ev["page"][slot < 0]["cmdblock"])
                    self.assertIsNone(select(ev, dict(state, G293=n)))
                    for gate in initial:
                        self.assertIsNone(select(ev, dict(state, **{gate: not initial[gate]})))
            self.assertIn("%d%%" % h["charm"], ev["page"][0]["cmdblock"][1]["text1"])

    def test_unaccompanied_transactions(self):
        for n, h in self.jobs.items():
            ev = self.event(n)
            old, new = [p["cmdblock"] for p in ev["page"]]
            self.assertEqual((old[1]["text0"], old[1]["text2"]), (new[1]["text0"], new[1]["text2"]))
            self.assertEqual(new[1]["text1"], "Charm (requires Rensei).")
            self.assertEqual(old[1]["cmdblocks"][0][0]["cmdblocks"][0][:-1],
                             new[1]["cmdblocks"][0][0]["cmdblocks"][0][:-1])
            if n in (16, 17, 19):
                self.assertEqual(old[0], new[0])
            else:
                self.assertEqual(new[0]["name"], "")
            for budget in (h["price"] - 1, h["price"]):
                for hired in (0, 8):
                    for option in range(3):
                        with self.subTest(n=n, budget=budget, hired=hired, option=option):
                            state = dict(h.get("reqs") or ())
                            state.update(G1321=False, G293=hired, G294=3 if hired else 0, MONEY=budget)
                            state[h["town"]] = 0
                            goal = state.copy()
                            success = option == 0 and budget >= h["price"]
                            if success:
                                goal.update(G293=n, G294=h["charges"], MONEY=budget-h["price"])
                            speech, calls = exercise(select(ev, state), option, state)
                            self.assertEqual(state, goal)
                            self.assertEqual(calls, ["::Rokugan.hireFarewell(false);", "::Rokugan.hireFarewell(true);"]
                                             if hired and success else [])
                            for c in speech:
                                self.assertNotIn("Kakita-sama", c["text"])
                                self.assertNotIn("follows Rensei", c["text"])
                                self.assertNotEqual(c["name"], "Kakita Rensei")
                            if success:
                                self.assertIn(h["home"], speech[-1]["text"])
                                self.assertIn("%d uses" % h["charges"], speech[-1]["text"])
                                self.assertIsNone(select(ev, state))
                                self.assertEqual(speech[-2]["text"], h["joined"])
                            elif option == 0:
                                self.assertIn("%d zeni" % h["price"], speech[-1]["text"])
                            elif option == 1:
                                self.assertEqual(speech[-1]["text"], "Bring Kakita Rensei to try Charm.")
                            else:
                                self.assertEqual(speech, [new[0]])

    def test_rebuild_absent_page(self):
        import gen_maps as gm

        class Capture:
            def talk(self, x, z, model, pages, reqs):
                self.model, self.pages, self.gates = model, pages, reqs

        for n, h in self.jobs.items():
            ev = self.event(n)
            stub = Capture()
            gm.hire_npc(stub, *ev["pos"][::2], h)
            self.assertEqual(stub.model, ev["mdlid"])
            self.assertEqual(stub.gates, ev["reqs0"])
            self.assertEqual(len(stub.pages), 2)
            snapshot = deepcopy(ev["page"][0]["cmdblock"])
            absent = gm.hire_without_rensei(h, ev["page"][0]["cmdblock"])
            self.assertEqual(ev["page"][0]["cmdblock"], snapshot)
            self.assertEqual(absent, ev["page"][1]["cmdblock"])
            self.assertEqual(stub.pages[1][0], ev["page"][1]["reqs"])
            p = dict(ev["page"][1], cmdblock=stub.pages[1][1])
            fresh = dict(ev, page=[p])
            hire_departure.apply({"road": {"event": {"#1#": fresh}}})
            self.assertEqual(p["cmdblock"][1]["text1"], ev["page"][1]["cmdblock"][1]["text1"])
            self.assertEqual(p["cmdblock"][1]["cmdblocks"][1:], ev["page"][1]["cmdblock"][1]["cmdblocks"][1:])
            rebuilt = p["cmdblock"][1]["cmdblocks"][0][0]["cmdblocks"]
            current = ev["page"][1]["cmdblock"][1]["cmdblocks"][0][0]["cmdblocks"]
            self.assertEqual(rebuilt[0][:-2], current[0][:-2])
            self.assertEqual(rebuilt[0][-1], current[0][-1])
            self.assertEqual(rebuilt[1], current[1])


if __name__ == "__main__":
    unittest.main()
