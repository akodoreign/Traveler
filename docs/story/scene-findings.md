# Checking story actions against play

Run `python -E tools/audit_scene_staging.py --strict --out PATH`. Open `review.csv` and filter by route and finding. Match a row to its underlying commands using `ref` and the branch addresses. The larger inventory and its limits are described in [the staging guide](scene-staging.md).

## What the findings mean

| Finding | Reading the entry |
| --- | --- |
| expand | A specific action, location or passage of time needs an encounter. The evidence says which part to stage. |
| partial | Some part works, such as a battle, transfer or actor entrance. Check the remaining action separately. |
| verify | The script alone is inconclusive. Check the named interaction or runtime behavior. |
| staged | The particular cue has supporting events or runtime behavior. This does not certify the rest of the conversation. |
| context | The cue is a greeting, explanation, recap, invitation or other passage where a new action would change its meaning. |
| unreviewed | No individual assessment has been recorded for this passage. |
| recheck | A previously reviewed page changed. Inspect it again before relying on the old conclusion. |

`summary.json` lists counts within each route and totals. Shared routes have their own rows. A high score prioritizes inspection. A low score still merits checking, especially on optional branches. Review the complete line, choice, quest, direct speech and source inventories for omissions. The candidate table covers only dialogue flagged by the scanner.

## First review after Willow Teahouse

The 3cabbe9e inventory covered 759 maps and 1,764 flagged passages. The first 87 individual checks included the top 40 by score, optional jobs, all route groups, common services and controls where following an instruction is already possible in play. The findings were 25 to expand, 26 partial, 2 needing verification, 22 staged and 12 contextual. The other 1,677 were still unreviewed. These are script reviews with selected engine checks. They do not represent 87 complete playthroughs.

The Crane farewell at M210, Lion reception at M511, Crab rooftop pursuit from M120, Phoenix shrine visit from M253 and Scorpion infiltration at M371 all need separate locations or further participation. For example, the Crane event already chooses evening and releases Natsuko from the party. The player still needs a walk to mid-span and a chance to give her the cup before she leaves. The quest flags and party release belong at the end of that meeting.

## Maintaining the record

The hand-written notes in `tools/_scene_reviews.json` use the page reference, start address, page digest, finding and evidence in that order. Copy those first three fields from the current `review.csv` after verifying the page. The digest includes the full page's spoken lines, stage directions, choices, conditions and commands. A change on the same page can invalidate several decisions. Cross-map or plugin-only changes still need manual verification.

`decisions.csv` preserves previous notes when an address disappears or a page changes. A missing address may mean a scene was rewritten or the scanner changed. Check replacement events and the old branch independently. Each unrecognized new candidate starts as unreviewed. The inventory fails on duplicate decision addresses and duplicate candidate locations. Keep evidence concrete, especially for the two branches of a choice with different consequences.
