# Victory celebration lines

To be recorded as voices. **Nothing here is ever shown on screen.** The clips themselves are in
`tools/celebrations.py`; rebuild them with `tools/chara3d_celebrate_all.py`.

Voice hook: `::Rokugan.onCelebration <- function( key, variant){ ... }` in
`plugin/rokugan/RokuganNativeChara.sk` is called once when a character's celebration starts, after
`::Rokugan.pickCelebration( key)` has chosen the variant. It is not defined yet; define it to play a
line. `key` is the actor key below. Times are milliseconds after that call, for the usual weapon of the
character (pole/spear for Natsuko). With other weapons a few beats move by up to about a second
(Natsuko's `drop` is shorter unarmed, Rensei's `noto` with a sword).

A variant of "any" fits every variant. Play at most one line per character per win, and preferably
one voice in the party at a time.

## Hiruma Natsuko (`trav_natsuko`): `cool` 60%, `bangs` 22%, `drop` 18%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Natsuko | "Too easy." | flat, practised cool | cool: the spear planted, chin up | 2000 |
| Natsuko | "Did anyone see that? ...Good angle, right?" | cool, then hopeful | cool: held pose | 3200 |
| Natsuko | "I scouted that one. Personally." | smug | cool: held pose | 2400 |
| Natsuko | "Hold still... just... pff." | strained, not moving her mouth | bangs: before she blows | 2500 |
| Natsuko | "Stupid hair." | muttered | bangs: after the blow | 3900 |
| Natsuko | "That was deliberate." | very fast | drop: spear hits the ground | 2000 |
| Natsuko | "Nobody saw that." | a threat | drop: looking left and right | 2500 |
| Natsuko | "It's a Hiruma technique. Very old." | recovering dignity | drop: cool pose again | 4600 |

## Kakita Rensei (`trav_rensei`): `noto` 75%, `fluster` 25%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Rensei | "You fought well. I fought better." | composed | noto: the bow | 2400 |
| Rensei | "One cut would have done. I was being polite." | dry | noto: fan open | 3500 |
| Rensei | "The Kakita thank you for the exercise." | formal | noto: the bow | 2300 |
| Rensei | "Please don't applaud. ...You may applaud a little." | modest, then not | noto: fanning himself | 4200 |
| Rensei | "Is my collar straight?" | genuinely anxious | noto: held fan | 5600 |
| Rensei | "I am not smiling." | muffled behind the fan | fluster: hiding the grin | 4400 |
| Rensei | "You saw nothing. My apologies. Twice." | flustered | fluster: the two quick bows | 5800 |

## Kitsuki Gendo (`trav_gendo`): `deduce` 75%, `mutter` 25%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Gendo | "Observe the footprints." | absorbed | deduce: peering at the ground | 1300 |
| Gendo | "Cause of defeat: us." | pleased with himself | deduce: finger up | 3700 |
| Gendo | "As I suspected. They were hostile." | solemn | deduce: finger up | 3700 |
| Gendo | "I'll want that in writing." | brisk | deduce: writing | 2400 |
| Gendo | "Note: left-handed. Possibly. Or surprised." | to himself | mutter: pacing | 700 |
| Gendo | "That doesn't add up. That doesn't add up at all." | puzzled | mutter: scratching his head | 1900 |
| Gendo | "Ah. You're all still here." | caught out | mutter: looks up | 3100 |

## Akodo Shizue (`trav_shizue`): `command` 75%, `recount` 25%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Shizue | "Left flank. Centre. Done." | crisp | command: three pointing strikes | 350 |
| Shizue | "Your move. Oh. You can't." | quiet satisfaction | command: places the stone | 2400 |
| Shizue | "Precisely as planned." | calm | command: standing, hand behind back | 3600 |
| Shizue | "Akodo-sama would have done it in two. We took three." | self-critical | command: held pose | 4500 |
| Shizue | "Acceptable losses: none. Good." | relieved under the discipline | any: held pose | 4500 |
| Shizue | "No. That's one point out." | bothered | recount: studying the board | 4200 |
| Shizue | "...There. Now we've won." | at peace | recount: after the nudge | 6300 |

## Isawa Haruki (`trav_haruki`): `elements` 75%, `miscount` 25%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Haruki | "Earth, air, fire, water... and the other one." | sing-song | elements: counting the motes | 1900 |
| Haruki | "Did you feel that? The kami are dancing." | delighted | elements: the spin | 4200 |
| Haruki | "Thank you. All of you. Even the small ones." | gentle, to the spirits | elements: the bow | 5400 |
| Haruki | "Ha! Oh! I get it now." | late laughter | any: held pose | 6700 |
| Haruki | "I only set a few things on fire." | proud | any: held pose | 7800 |
| Haruki | "...Five. Six? There's a sixth one." | mystified | miscount: the extra mote | 5800 |
| Haruki | "I'm sure it's friendly." | shrugging | miscount: the shrug | 7200 |

## Shosuro Mitsue (`trav_mitsue`): `curtain` 70%, `mimic` 30%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Mitsue | "And... scene." | theatrical | curtain: the mie | 1750 |
| Mitsue | "Please, no flowers. Coin is fine." | gracious | curtain: curtain call | 2900 |
| Mitsue | "You never saw me. Except just now. I was wonderful." | playful | curtain: final pose | 3800 |
| Mitsue | "Which face would you like to thank?" | sly | curtain: held pose, mask up | 4700 |
| Mitsue | "HARRUMPH. I defeated them with my LINEAGE." | pompous, deep voice | mimic: the strut | 1500 |
| Mitsue | "Hold my fan. No, hold it more humbly." | pompous | mimic: the strut | 700 |
| Mitsue | "Don't tell him. He's paying me on Tuesday." | giggling | mimic: behind the mask | 2900 |

## Ide Tamotsu (`trav_tamotsu`): `friends` 70%, `pony` 30%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Tamotsu | "Hup! Hup! The caravan step!" | jolly | friends: the dance | 300 |
| Tamotsu | "Hear that? That's the sound of not being dead." | warm | friends: jingling the pouch | 2300 |
| Tamotsu | "Friends! We are still all friends!" | expansive | friends: arm flung wide | 3200 |
| Tamotsu | "They could have just bought something." | regretful | friends: held pose | 5200 |
| Tamotsu | "Dinner is on me. Lunch was also on me." | cheerful, slightly pained | any: held pose | 5000 |
| Tamotsu | "Persimmon does it like THIS!" | gleeful | pony: galloping | 300 |
| Tamotsu | "Persimmon... is much... fitter than I am." | wheezing | pony: bent over | 2100 |
| Tamotsu | "Never better! Never. Better." | gasping, smiling | pony: the wave | 3700 |

## Sayo (`trav_sayo`): `river` 70%, `sneeze` 30%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Sayo | "Heh. Still got knees." | cheerful | river: the hop dance | 700 |
| Sayo | "Thank you, thank you. That's all you get." | lazy | river: the little bow | 2700 |
| Sayo | "Anyone hurt? Please say it's small." | relaxed, caring | river: hands behind head | 3400 |
| Sayo | "Willow bark for you. Nap for me." | drowsy | any: held pose | 4600 |
| Sayo | "Ooh. That one's new." | curious | sneeze: sniffing | 900 |
| Sayo | "Ah... ah..." | building | sneeze: head back | 1700 |
| Sayo | "...CHOO! Don't eat that one." | sudden, then matter of fact | sneeze: the sneeze | 2670 |

## Hida Sachiko (`side_sachiko`): `toast` 75%, `chug` 25%

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Sachiko | "KANPAI!" | roaring | toast: gourd raised | 900 |
| Sachiko | "HAAAA! That's the stuff." | deeply satisfied | toast: after the gulps | 3100 |
| Sachiko | "Is that all? I barely got thirsty." | booming | toast: held pose | 4600 |
| Sachiko | "Told you. Bigger wins." | grinning | toast: held pose | 4800 |
| Sachiko | "Again! I'll wait." | eager | toast: belly laugh | 4500 |
| Sachiko | "One more for the other guy." | generous | chug: second drink | 4700 |
| Sachiko | "HIC! ...Who moved the ground?" | surprised | chug: hiccup and stagger | 5700 |

## Togashi Yosai (`side_yosai`): `riceball` 45%, `daikon` 30%, `crane` 25%

Every variant starts with 1.8 s of silent, solemn crossed arms. **Say nothing before 1800 ms.**

| Speaker | Line | Emotion | Pose / variant | ms |
|---|---|---|---|---|
| Yosai | "Who's hungry?!" | suddenly thrilled | any: the arms fly open | 1850 |
| Yosai | "I've had this rice ball since Tuesday. Which Tuesday is private." | confiding | riceball: offering it | 4700 |
| Yosai | "It was in my sleeve. I don't have sleeves." | amazed at himself | riceball: offering it | 4700 |
| Yosai | "That's the fourteenth time today the Fortunes have missed." | bright | riceball: held pose | 5600 |
| Yosai | "BEHOLD. Radish." | reverent, huge | daikon: lifted high | 2500 |
| Yosai | "I'm naming him Gerald." | tender | daikon: cradling | 5000 |
| Yosai | "He's asleep. Keep your voices down." | whisper | daikon: cradling | 5600 |
| Yosai | "Forbidden technique: the Damp Crane!" | grand | crane: one leg | 2300 |
| Yosai | "Hop. Hop. Enlightenment." | serene | crane: the three hops | 3300 |
| Yosai | "You didn't see it because it worked." | deadpan | crane: arms folded again | 4400 |
| Yosai | "Was anyone impressed? Blink twice." | hushed | crane: the peek | 5300 |
| Yosai | "My left elbow was not involved. It knows why." | solemn | any: held pose | 5200 |
| Yosai | "I once lost a debate to a bench." | wistful | any: held pose | 5200 |
| Yosai | "Soup is just a lake that has given up." | profound | any: held pose | 5400 |
| Yosai | "If anyone asks, I was a much taller monk." | secretive | any: held pose | 5400 |
| Yosai | "I have the soul of a dragon and the schedule of a duck." | proud | any: held pose | 5600 |
| Yosai | "Nobody touch my tattoo. It's ticklish. All of it." | warning | any: held pose | 5600 |
