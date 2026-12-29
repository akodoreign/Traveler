<h1 align="center"><img src="docs/journey/rokugan-traveler.png" alt="Rokugan Traveler" width="100%"></h1>

<p align="center">
  <strong>A free, single-player RPG for Windows set in the world of <em>Legend of the Five Rings</em></strong><br>
  <a href="#play-on-windows">Play on Windows</a> · <a href="#choose-your-first-traveler">Meet the travelers</a> · <a href="#on-the-road">Gameplay</a> · <a href="HOW%20TO%20PLAY.txt">Player guide</a> · <a href="https://github.com/akodoreign/Traveler/issues">Report a bug</a>
</p>

A scout on the Kaiu Wall, a court agent shopping for a new face, a magistrate who would rather trust a footprint than a witness. **You decide whose story to follow first.**

Each traveler has four chapters. Finish one road and start another on the same save. Your travelers keep their levels and gear for the day they meet on the Plains of Thunder. After the credits, you can take the party beyond the Wall.

## Play on Windows

> **Downloaded before [1.01](https://github.com/akodoreign/Traveler/releases/tag/v1.01)?** Download the full ZIP once more. The in-game updater skips the new graphics DLLs. Close the game, back up `_tools\rpgcobo-tool\savedata`, then extract the ZIP into a **new folder**. Copy just your savedata folder into the same location there. Confirm that **Continue** loads your save before deleting the old copy. After that, use **Update / Verify** on the title screen.

1. [Download the Windows player ZIP from the latest release](https://github.com/akodoreign/Traveler/releases/latest). Allow about **19 GB** for the extracted game plus space for the ZIP. The [development build](https://github.com/akodoreign/Traveler/archive/refs/heads/main.zip) also includes source art and tools.
2. Use **Extract All** and open the extracted folder. Keep the launcher beside the `_tools` folder.
3. Run **`Play Rokugan Traveler.bat`** and choose **New Game**. Togashi Yosai offers a voiced practice session, or you can head straight into the story.

The regular launcher targets **1920×1080** on first launch. If the screen stays black or you want a smaller window, run **`Play Traveler - Laptop.bat`**. It uses low graphics and writes `Traveler-startup.txt` beside the launcher.

In **Config → Video Setting**, **Auto** at Normal quality measures how long your GPU takes to draw the scene. It can render above screen resolution for smoother edges. When the scene needs upscaling, Auto can use AMD FSR 3, FSR 2 or FSR 1 on supported desktops. **Native** locks 3D to screen resolution. You can switch screen-space reflections on or off separately.

For extra texture detail on a desktop, try **Config → Video Setting → Neural detail → High**. It runs locally on the GPU before the game draws text and menus. It starts **Off** and stays off in laptop mode. Leave it off if fine patterns shimmer or movement slows.

To choose a mode yourself, open **3D upscaling**. **FSR 2 Quality** and **FSR 3 Quality** use earlier frames to reconstruct the scene. If moving characters leave trails, try **Native** or **FSR 1 Ultra Quality**. Laptop mode bypasses the new effects. [Graphics requirements and testing](tools/traveler_fsr/README.md)

See [asset permissions](#credits-and-permissions) for regional restrictions.

## Choose your first traveler

| Traveler | Clan | On the road |
|:--|:--|:--|
| **Hiruma Natsuko** | Crab | Scout beyond the Kaiu Wall and test your grip in an open-air wrestling ring. |
| **Kakita Rensei** | Crane | Put a duelist’s training to work as a bodyguard in the service of the court. |
| **Kitsuki Gendo** | Dragon | Follow the evidence when a witness’s story fails to add up. |
| **Akodo Shizue** | Lion | Think several moves ahead, whether you’re commanding a party or facing the Ikoma Bard. |
| **Isawa Haruki** | Phoenix | Investigate the silence of the spirits in a castle of five towers. |
| **Shosuro Mitsue** | Scorpion | Listen at the garden wall and learn what a borrowed face can buy you. |
| **Ide Tamotsu** | Unicorn | Rely on an emissary’s charm to win over people who have good reason to distrust you. |
| **Sayo** | Ronin | See the Empire through the eyes of a wandering herbalist born on a rice barge. |

## On the road

All six scenes below were captured in the game. Open any image for a closer look.

| Garden Under Shadow City | Mountains’ Cloak Forest |
|:--|:--|
| [![Lanterns light the waterfront after dark](docs/journey/waterfront.jpg)](docs/journey/waterfront.jpg) | [![Natsuko and her party face three forest bandits in turn-based combat](docs/journey/forest-ambush.jpg)](docs/journey/forest-ambush.jpg) |
| **Watch the hour.** Residents follow their own routines. Track a lead in the journal or rest at an inn until morning. | **Break their Resolve.** Hit a weakness to strip a shield. When the last one falls, spend Void Points to make the opening count. |

| The mask carver | A duel of insults |
|:--|:--|
| [![Ichiro Itami offers Mitsue a choice of four masks](docs/journey/mask-carver.jpg)](docs/journey/mask-carver.jpg) | [![Mitsue lands a Metal barb against the carver’s Cedar Mask](docs/journey/sadane.jpg)](docs/journey/sadane.jpg) |
| **Pick one free mask.** Iron, Cedar, Ink or Silk? The other merchants will make you earn theirs. | **Play Sadane.** Choose a barb, time the delivery and shake your rival’s composure. Your masks gain experience as you play. |

| The Ikoma Grand Sumai | The shrine maiden’s dance |
|:--|:--|
| [![Shizue throws salt before the bout at the Ikoma Grand Sumai](docs/journey/grand-sumai.jpg)](docs/journey/grand-sumai.jpg) | [![Natsuko dances before three Crab judges at Kyuden Hida](docs/journey/miko.jpg)](docs/journey/miko.jpg) |
| **Step into the ring.** Wait for the drum, then find your footing and force your opponent over the straw. | **Keep the beat.** Follow the arrows and watch the judges’ expressions as your chain builds. |

## At the controls

Move with the **arrow keys**. Press **Z** to talk or confirm, **X** to go back, **C** to open your bag and journal, **Space** to jump and **Esc** to pause. Save at a shrine, waystone or inn.

Playing with a controller? Follow the on-screen prompts. In battle, tap the **right shoulder** to add a Void Point to your next action or the **left shoulder** to take one back.

<details>
<summary><strong>Having trouble?</strong></summary>

If the game closes during startup, try the laptop launcher and check the last lines of `Traveler-startup.txt`. When [reporting a bug](https://github.com/akodoreign/Traveler/issues/new), include the game version from `version.json`, the traveler, where you were and what you did just before it happened. Remove personal folder names from logs before sharing them.

</details>

## Credits and permissions

Rokugan Traveler is an unofficial, non-commercial fan project built with **RPG-Cobo**. *Legend of the Five Rings* belongs to its respective rights holders. They do not sponsor or endorse this project.

The [Apache 2.0 license](LICENSE) covers the project’s own work. Third-party assets have separate terms. Read the [credits and asset notices](NOTICE.md) before redistributing. In particular, the [Hunyuan3D 2.0 license](https://huggingface.co/tencent/Hunyuan3D-2/blob/main/LICENSE) restricts use and distribution of its output in the European Union, the United Kingdom and South Korea.

[Support the creator](https://buymeacoffee.com/akodoreign) · [Player guide](HOW%20TO%20PLAY.txt) · [Report an issue](https://github.com/akodoreign/Traveler/issues)
