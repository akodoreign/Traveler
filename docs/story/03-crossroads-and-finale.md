# Story Bible — 03: Crossroads Chapters & Finale (DRAFT v0.1)

## Crossroads (shared two-traveler chapters, Octopath 2 style)
✅ **Structure (session 2, `OCTOPATH-FIT.md` §2):** each crossroads is **a chapter owned by one traveler**, with bonus
scenes for the partner. Without the partner, a story NPC stands in.
| Crossroads | Owner chapter | Partner bonus | Stand-in if the partner is absent |
|---|---|---|---|
| Two Faces of the Border | **Crane Ch2** "The Iron Cranes" | Natsuko (after Crab Ch2) | **Hiruma Goro** (guest; Crab bodyguard) plays the Yasuki side |
| The Bloodspeaker's Skull | **Lion Ch1 and Phoenix Ch1** (co-owned) | each other | Akodo Ijako / Shiba Ashimita |
| Fortunes Lost | **Unicorn Ch2 = Scorpion Ch3** (co-owned; two viewpoints of the tribunal) | each other | Shinjo Tsune's team / Shosuro Norie's team |
| Tamori's Furnace | **Scorpion Ch4** "The Eve" | Gendo (after Dragon Ch2) | **Togashi Yosai** guides Mitsue to the volcano |

Original premises (kept for reference):

| Crossroads | Travelers | Source | Premise | Payoff |
|---|---|---|---|---|
| **Two Faces of the Border** | Crab (Natsuko) + Crane (Rensei) — after Crab Ch2 & Crane Ch1 | Of Family and Honor R1 | Natsuko arrives at Yasuki Yashiki, Rensei at Garden Under Shadow City. Each finds a beautiful woman inflaming the generals — **Kuni Miyubi** on the Crab side, **Doji Miyako** on the Crane side. Clues only make sense combined: she never flinches at scalding sake; she uses the same trick twice. A border conference; a night of tents; two armies mobilising. | Prevent the battle; unmask Miyako, who opens six portals showing children she threatens — the travelers refuse her bargain; she flees. **First proof the two travelers chase the same woman.** |
| **The Bloodspeaker's Skull** | Lion (Shizue) + Phoenix (Haruki) | The Blood of Family | The two Ch1s seen from both sides; the crossroads is the **binding** — one of them must volunteer as the host the jade chains bind O-Tamai into, or find another way. | O-Tamai bound; a Lion–Phoenix non-aggression pact that the war will soon break. |
| **Fortunes Lost** | Unicorn (Tamotsu) + Scorpion (Mitsue) | Fortune's Lost II | The tribunal from both teams; Mitsue's general commits seppuku to hide evidence while Tamotsu's general salted the fields. They must agree on a single verdict. | A verdict that names *both* sides' crimes; a friendship across the line. |
| **Tamori's Furnace** | Scorpion (Mitsue) + Dragon (Gendo) | Blood and Iron epilogue + orig. | The Iron Box of Iuchiban can only be destroyed in the volcano in Dragon lands. Gendo knows the way and the monks; Mitsue carries the Box and its whispers. | The Box is destroyed; Gendo sees the dying courier's message to Mitsue and keeps her secret. |

## The shared journey and ending

**Direction agreed 2026-11-28; implementation pending.** After all eight roads, Togashi Yosai gathers the travelers
at an inn. He explains that he brought them together to travel Rokugan, help its people and stabilize the country
before more serious events come. The player navigates the world to find and complete a defined set of regional story
tasks, rather than being sent directly through the ending fights.

The journey combines the Shrine of Osano-Wo and Nashiko's story with the existing Shiro Hiruma and Orochi routes,
Hiro's promised cure, and Gendo's Akuro story. The shrine is another task, not the automatic end of the game.
Completing the required journey tasks leads to the existing codas, final scene and credits. Other existing side quests
remain available but are not all mandatory: some are missable during earlier chapters.

The current implementation still starts the shrine finale immediately and opens Hiruma and Orochi after the credits.
The playable Hiro and Akuro quest events have not yet been verified. Reordering this content requires real map routes,
quest completion and retry states, a shared objective list, and a safe transition for existing saves; do not make
the ending depend on unimplemented or missable events.

## The shrine and Nashiko: "The Empress of Nothing"
One of the shared journey's required story tasks, after all eight Chapter 4s.

### Act 1 — The Shrine of Osano-Wo
A Shadowlands host marches out of the Shinomen Mori across the Plains of Thunder against the Shrine of Osano-Wo (monks,
peasants, powdered jade stores). **Party-wide defence battle** with event waves (adapted from Of Family and Honor R2):
goblin swarm → hold the breach → burning goblin fanatics → ogre battering ram → save the abbot → close the breach → a
spidery horror. After the battle, a herald with blue eyes: "The Empress congratulates you. She awaits you in Shinomen.
Four days — or this shrine burns."

### Act 2 — Shinomen Mori
- A one-handed nezumi guide (**Stich'Kik**) who begs to be killed when it's over (the party can instead free him; he
  joins the Crab's nezumi friends from Ch1).
- Drag marks of enormous serpents — the Naga are waking.
- A mock seppuku scene carved with "Such is the true nature of your precious bushido."
- **Mamoru the Kumo**: an old hermit by the fire — courtesy test; rudeness spawns a spider fight.
- The corrupted glade.

### Act 3 — The debate
Nashiko (in her loveliest form, on a mat of leathery hide) attacks bushido tenet by tenet. Each answer is given by one
traveler (from their story's lived experience). Each strong answer **breaks one of her eight shields** (seven tenets + Sayo's answer) for the battle. Full
script: `scripts/finale-the-empress-of-nothing.md`.
A weak answer leaves the shield up — the final fight is harder but still winnable.

| Tenet | Nashiko's attack (paraphrased) | Answered by |
|---|---|---|
| Courage (Yū) | "Following the path everyone walks is cowardice." | Natsuko (Crab) |
| Courtesy (Rei) | "Etiquette is a mask for knives." | Rensei (Crane) |
| Sincerity (Makoto) | "Every clan expects its samurai to lie; sincerity is only lying well." | Gendo (Dragon) |
| Honor (Meiyo) | "A word lords use to keep you in line." | Shizue (Lion) |
| Righteousness (Gi) | "Where is justice when the guilty lord walks free and his retainer dies for him?" | Haruki (Phoenix) |
| Duty & Loyalty (Chūgi) | "Lords never pay for their failures." | Mitsue (Scorpion) |
| Compassion (Jin) | "Lords starve villages and sell daughters." | Tamotsu (Unicorn) |
| *"Bushido is a child's dream."* | (her last word) | **Sayo (Ronin)** — "Nobody made me swear to it. I chose it." |

✅ **Verified** against the L5R 5e core rulebook, ch. 7 "The Clans' Views of Bushidō": Crab—Courage, Crane—Courtesy,
Dragon—Sincerity, Lion—Honor, Phoenix—Righteousness, Scorpion—Duty and Loyalty, Unicorn—Compassion.
**Design twist available:** the same page lists each clan's *least-valued* tenet (Crab—Courtesy, Crane—Courage,
Dragon—Duty, Lion—Compassion, Phoenix—Sincerity, Scorpion—Honor & Righteousness, Unicorn—Courtesy). Nashiko can
first attack each traveler through their clan's *weak* tenet (a mid-debate "doubt" beat), before they answer with
their clan's paramount one.

### Act 4 — The battle
- Phase 1: Nashiko flies and turns invisible; **crystal/thin jade** reveals her (items earned in Crane Ch4, Lion Ch2,
  Unicorn Ch3–4). Her seduced champions shield her (Blood Shouting — damage transfers to them).
- Phase 2: **Body of Damned Time** — an inky starfield; a turn timer ages the party (stat drain).
- Phase 3: true form — a black-edged wound in her throat pulsing with Fu Leng's glowing blood, empty blue-glowing
  sockets. Weak to jade, crystal and obsidian. Exploits from the stories: colour-blind (a smooth stone decoy), phobia of
  disfigurement (a disfiguring strike staggers her), vanity (calling her "Empress" baits her to drop guard for one turn).
- She tries to flee — and finds every path blocked by the allies the travelers made across eight stories (a callback
  montage: Kage's Crab, Toturi's Lion, the Mirumoto army, the Phoenix shugenja, the eta of Cakon…).
- **Death:** her body fades into an inky void; a white jewelled porcelain mask breaks into motes of light — the souls she
  drank go free. Something under the Shadowlands bellows in grief.

### Epilogue — The Eve
- Each traveler's short coda (seen in their home region).
- Mitsue alone, on the road to Otosan Uchi, knowing.
- Gendo murmuring Akuro's prophecy.
- Final image: a lantern festival in the capital; a masked figure in red on a rooftop; the first notes of a war drum.
  Title card: *The year is 1123.*
