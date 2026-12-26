# Where the story moves while the player stands still

For current branch findings, open [the review ledger guide](scene-findings.md). The totals below describe the earlier inventory snapshot.

The priority is to keep the story. If the scene calls for an evening rendezvous, a gift passed between two people or a search in another building, let the player reach the place and see it happen. Preserve the original lines, choices, named actors, gates, consequences and next destination. Offer a way to wait locally or come back later. Test a saved game on both sides of each new step.

## Reproduce the inventory

Run from the repository root with Python 3.11 or newer. No game launch, asset generation or network access is needed.

```sh
python -E tools/audit_scene_staging.py --strict --out ../scene-inventory --zip ../scene-inventory.zip
python -E tools/test_scene_staging_audit.py
```

The baseline at `23aa0e14` includes the governor, Phoenix and Journal changes. Regenerate after each build. Counts below are a snapshot. The generated `summary.json` describes the exact checkout scanned.

* **755 maps, 44,671 events and 12 common macros.** 5,737 pages and macro roots include repeat, optional, failure, alternate and empty branches. The visitor independently checks its command totals against a recursive census of both databases. It counted 12,708 message commands and 12,405 other commands including 2,207 conditional branches, 1,142 choice prompts with 2,715 labels, 19 loops and two iterators.
* **126 Journal entries, 347 progress links.** All listed phases had a writer and every numeric map assignment to the tracking variable G1244 resolved. These are static links. A writer might still be unreachable, late or behind the wrong condition.
* **Speech outside the message commands.** There are 38,427 populated event message fields, including 37,690 follower slots and 593 distinct texts across all slots. There are also 7,636 phrases for 1,242 residents on 103 town maps. The inventory keeps every placement, schedule variant and gift answer even when the same words appear elsewhere.
* **Scripts and source material.** The scan records 34,795 string occurrences from 123 top-level Rokugan scripts and the trial, Sadane and sumai resources. It indexes 12,767 nonblank lines in 104 production documents, scripts, storyboards and side stories. Strings include labels, logs and internal values. Computed sentences, nested templates, text produced by the engine and branches that require runtime state still need review.
* **1,747 stretches to check.** These comprise 1,472 with narration, 112 requests and 163 drawn from spoken lines. Only the examples below and the specific controls listed here received a directed review. Remaining candidates and unflagged material are open for inspection. No candidate count represents confirmed defects or completed playthroughs.

### Read a branch

`M349/#7#/0` means map, event and zero-based page. In `1.0/0.0/1` follow command 1, answer 0, command 0, block 0, then command 1. Check the gate, look for the matching commands on that branch, then check the next page and map. Originally this branch described the room immediately after taking the money. Now G1950 records the payment and the player can visit the room. The other answer and the insufficient-money response must not inherit that trip or charge.

| File | Question it answers |
| --- | --- |
| `maps.csv` and `events.csv` | Which set, actor, position, door, eligibility rules and script references exist here? Positions use installed map coordinates. |
| `pages.csv` | What starts this page, what can run here and which commands may stage the action? The two sides of the gates column are event and page requirements. |
| `lines.csv` and `choices.csv` | What does each speaker or narrator say, and which answer, condition and command address lead there? Check ignored rows too. A clock match uses the existing first 60 characters of a narrator line. |
| `commands.csv` | What actually happens between those lines, including tests, variables, waits, movement, battles, party changes, item transfers and map changes? Combine with lines by ref and command address. |
| `journal.csv` | Which flags are written for taking, advancing and completing each main or optional request? References include prerequisites. The seamstress uses an indirect phase writer. |
| `direct.csv` and `townfolk.csv` | Who can speak without a message command? Check each day's schedule, late and night answers, gifts, repeated villagers and follower slots. |
| `literals.csv` and `authoring.csv` | Where is a hardcoded line or an instruction outside the event database? The source index compares long text after light speaker and markup cleanup. Rewriting or splitting a line can break an exact match. |
| `review.csv` | Which uninterrupted branches contain cues for movement, meetings, time, locations, requests or objects? Sort by road and score. Check actor, clock, inventory and destination evidence before planning work. |

The score ranks combinations of cues. It never merges sibling answers. It splits at control-flow boundaries, battles, movement, transfers and selected runtime helpers. That can hide a journey spread across several blocks. Search the full inventories as well. Check especially meetings expressed as a place heading, a reply that presupposes an errand, a single gesture, and a promise whose payoff occurs in another chapter. Marker-based road names can overlap. The shared tribunal, prologue, Unicorn endgame and finale are tagged explicitly. There are also 391 other/shared messages, 24 in the prologue or tutorial, and 13 in common events.

## Changes verified in game

* **Scorpion, Kudo.** The Fox pillar, kitchen handoff, stair and governor's quarters on M352 and M373 precede the river summons on M351 and report on M353. Check hearing the whisper, the clothing change, carrying and serving the plate, Hana leaving, the runner arriving and the mark on the chart. The meal and river encounters have evening windows. A declined wait or interrupted delivery must retain the next marker.
* **Phoenix, White Gravel.** M297 goes from dawn to Mieko on the jetty, then to the sea shrine and a noon rider. Gendo enters the inn on M940 in the evening. Keep M653 and its verdict separate. Both new and earlier post-dawn saves can reach the investigation.
* **Scorpion, the Dreaming Carp.** Added after the baseline. `M354/#5#/1` now starts a six-step sequence. Meet Hana at the table at dawn. Sleep on the west futon after 22:00, examine the open box on the pillow and shut the hinged lid. Receive Norie's letter from the courier at the entrance at dawn, read it beside the box and go to Hana at the door. Run `python -E tools/test_dreaming_carp.py --engine` with Rui, then run it again with `--solo` for the other branch. A return visit at 01:00 retains that night and the open lid.
* **Crab, coast errands.** IDs 271–274 now appear in the Journal. Mio on `M630/#83#` sends the player to the upper wheel, then the lower shelf on M183, then back to her. Kenta and the Hida gate follow. Preserve the original three completions alongside the current route and level gate. Repeated turn-ins must never pay twice.
* **Scorpion, Megu's optional clue.** Added after the baseline. Pay 20 zeni at `M349/#7#/0`, climb beside the sign and enter M478. On the upper floor, examine the spatter and follow it to the unfinished lines. G843 changes after the investigation. `python -E tools/test_megu_room.py --engine` exercises declining, a short purse, the stair, leaving midway and a return without another charge. The main quest marker resumes after leaving.
* **Scorpion, Shutai street.** Added after the baseline. Noburo follows Mitsue along the street and catches her at the red-curtained doorway. The innkeeper's wife leaves her desk to talk to him at dusk. Visit the lantern later or wait. Refusal preserves the one attempt. The original 70% roll still costs one Honor on failure. `python -E tools/test_shutai_encounters.py --engine` checks the moving actor, marker changes and timing. Run it a second time with `--failure` for the failed attempt. The test fixture controls the roll for each case.

## Highest-priority playable expansions

These references describe the baseline. Keep the branch and the dialogue together when shifting the action. Counts are installed message commands tagged to each road.

| Road | What to expand | What must survive |
| --- | --- | --- |
| Scorpion (1,952) | `M348`. In Traitor's Grove, taking a purse leads to a line that every mask and helmet has turned south. Inspect the posts from both directions, turn the hanging masks on the take branch and preserve their orientation after re-entry. | Check the existing scenery first. Keep G841 and the 80 zeni on the take branch. Leaving the purse must remain possible. |
| Crab (1,881) | `M120/#2#/2`, overnight answer `1.0/8–19`. Squeak rummages in the pack, takes the case and goes through the window. Natsuko gives chase over roofs, a drainpipe and a laundry line. Make the window, route and recovery playable before the existing night transfer to M105. | Leave the decline answer alone. Keep the real coast transition and the night's progression. |
| Crane (1,802) | `M210/#18#/1` resolves a city scene and a land-bridge farewell in the same event. Move `0.0/6.0` to the sand at evening, walk Rensei and Natsuko into the middle, exchange the oiled paper and cup and let the tide come in. `6.1` instead needs Goro at low tide. | Use the M212/M236 tide pair and the existing tide scheduler. Leave a safe way off the sand. Preserve the different party and Guest outcomes and award Heaven's Glory once. |
| Lion (1,749) | `M513/#16#/0` goes from a battle in the South Dojo to the garden at dawn, a noon wedding and a quiet evening in the North Dojo before transferring to M560. Give the player the garden, formal hall and North Dojo in order. | Retain Kafu kneeling or in chains under G508, Nishi's acceptance or refusal and the existing courtyard transition. Check the castle siege night override on M513. The go puzzle alone does not stage the wedding. |
| Phoenix (1,621) | `M285/#5#/1`, G628 before G642. Release Hoju's lantern on the black lake, then let the player reach the guest house to learn of the two dead envoys the next morning. | Keep the existing morning hook, the investigators' attention on Mieko and Courage of Seven Thunders. Avoid revealing the trial before its time. |
| Ronin (1,216) | `M424/#7#/1`, rest answer `1.0/3–5`. On the second night Jinnai is missing. Follow wet footprints from the inn across the street to the harbor master's house. Slide the low table, lift the mat and open the trapdoor. | Keep the rest refusal and the real M425 transfer at `1.0/12`. A return to the inn midway must resume the search. |
| Dragon (970) | `M306/#4#/1` at 22:00. Show Oharu sipping and dropping the tea, Gendo inspecting it and Tadayasu at the doorway the next morning. In `M306/#5#/1` the party pays a fisherman at the docks while still in the guest house. Send them to M304 for the transaction. | Retain the time hooks, absent healer, seal, fisherman payment and original G710/G711 and G726/G727 boundaries. |
| Unicorn (920) | `M388/#8#/1`, after three progress counts. The toast at 22:00 becomes a blast at the east wall. Let Tamotsu make the trips for the judge, clerk, child, cat and pigeon. Bring Rin through the opening. | Keep P132 handling and Rin's recruitment. On `M388/#9#/1` preserve the tribunal name choice and the G985-dependent envoy with the telescope. |
| Finale (844) | `M445/#17#/1` gives the returning pair a cup of hot sake on the stockade at dusk. In page 5's loss branch `1.0/7.0/0` the monks carry an injured abbot into the hall. Show the monk filling the cup, then stage the doorway rescue only on that loss. | Keep the G1660 reunion condition, real battles, wave order, formation and lost blessing. |

### Smaller, conditional and recurring scenes

* **Escorts.** `M102/#12#/1` under G049 before G051 brings a cloaked Seppun Ryozo out of the cave at dawn. Stage the short escort to Squeak and the huddled young nezumi. Keep the charm and the alternate branch. On `M147/#84#/1` the women's shrine and transfer already exist. Review Kage's exit and Natsuko's choice to kneel or leave.
* **Shared locations.** On `M370/#9#/1` check the messenger running up the stairs separately from each route's completion. A shared map can have different party leaders and different prerequisites.
* **Partial staging.** The hens in M103 already send the player to M104 and back. Inspect the procession after the return. The small nezumi hunt on M130/M132, inn rest in `macro/X014/0`, the trial, dance and seamstress all have enacted steps. Check those before adding another prompt.
* **Routine or history.** The third-bell conversation at `M349/#10#` and the leaves in `M103/1/say/0` warrant a schedule check before treating them as errands. A cooking joke, a field-system recap, a memory, a rumor, a hypothetical and a future objective all need context. Keep them in the inventory even when they warrant no change.

## Acceptance checks for the next scene

1. Start before the old gate. Visit early, decline, leave, return in the window, miss the window and use the next one. Verify the actual clock and light after a line that also triggers a time preset.
2. Check the floor, path, entrance, exit, names, party visibility, object attachment and handoff in game. The goal marker must point at something usable from the player's side of a door.
3. Save and reload after each handoff and before each reward. Test older saves with no new flags, both companion variants, failure and retry, an already cleared save and a repeated visit.
4. Rebuild the source map alone, the destination alone and both together. Reapply the pass. Verify event identities, optional quests, rewards, tracking, connected exits and the next chapter. Regenerate the inventory afterwards.
