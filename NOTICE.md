Rokugan Traveler (fan project, non-commercial)

WHAT THE LICENSE COVERS
The Apache License 2.0 in LICENSE applies to this project's own code, tools and original assets
(tools/, the plugin scripts in _tools/rpgcobo-tool/project/plugin/rokugan/, generated music, generated sprites and busts).

WHAT IT DOES NOT COVER
Legend of the Five Rings, including its setting, clans, canon characters, names and story material, belongs to its
rights holders and is NOT licensed here. Dialogue, characters and plot in this project that come from or are adapted
from Legend of the Five Rings are included for a non-commercial fan project only. Nothing here grants any right to them.
This project is not affiliated with or endorsed by the owners of Legend of the Five Rings.

Boss sprites and banners on this branch are plain placeholders. The art used locally for them came from third parties
and is deliberately not included.

GRAPHICS
Neural detail adapts Anime4K v4.0 Restore CNN S by bloc97 (2019-2021).
The embedded weights and shader carry the MIT notice in
_tools/rpgcobo-tool/project/system/shader/travelerdetail.skfx.
Source https://github.com/bloc97/Anime4K/blob/master/glsl/Restore/Anime4K_Restore_CNN_S.glsl

The FSR 2 and 3 modes use the AMD FidelityFX Super Resolution runtime.
See _tools/rpgcobo-tool/addon/AMD-FSR-NOTICE.txt for its license and source.
The spatial upscaler adapts AMD FidelityFX Super Resolution 1. The shader includes
the AMD copyright and MIT license notice in
_tools/rpgcobo-tool/project/system/shader/travelerfx.skfx.

ENGINE AND STOCK ASSETS
RPG-Cobo and its default assets (rpgcobo-assets) are Apache-2.0, by their authors. See _tools/rpgcobo-tool/LICENSE and
_tools/rpgcobo-tool/NOTICE.txt, which also list the third-party libraries the engine uses.
Engine files known to be changed for this project carry a notice at the top (earlier changes may not be listed):
  _tools/rpgcobo-tool/project/src/rpg/action/PlayerMoveAction.sk
  _tools/rpgcobo-tool/project/src/rpg/RPGMain.sk
  _tools/rpgcobo-tool/project/src/rpg/RPGObjects.sk
  _tools/rpgcobo-tool/project/src/rpg/RPGEvent.sk
  _tools/rpgcobo-tool/project/src/rpg/battle/BattleRunnerBase.sk
  _tools/rpgcobo-tool/project/system/ui/GPUI.sk
  _tools/rpgcobo-tool/project/testplay.sk
Binary UI layouts changed by tools/patch_ui.py: battleui.ui, battleui_cmditem.ui, message_talk.ui, message_talk_pic.ui,
message_big.ui, dialog_confirm.ui, misc_levelup.ui, parts/choiceitem.ui, parts/dialogback.ui, and the atlas uiimg.ss.webp.

AI-GENERATED ART
Sprites and dialog busts were generated locally in ComfyUI with the WAI-Illustrious SDXL checkpoint and the Pixel-Art-XL
LoRA (CreativeML OpenRAIL-M, whose use restrictions continue to apply). Their terms were not reviewed by a lawyer, and
AI-generated images may not be protected by copyright in every country.

MUSIC AND SOUND
The soundtrack is this project's own work: composed and synthesized by tools/gen_music.py, with its own layering system
(every instrument is a separate layer that can be measured, balanced or left out). Apache-2.0 like the rest of our code.
Only the kabuki rehearsal (MU128-MU131) and the miko dances (MU126, MU127) also play short single hits and notes cut from
recordings of real instruments on Freesound (tools/real_samples.py). Credit required by their licences:
  "125-Tsuzumi.wav" and "123-Taiko-Open.wav" by klemmy, CC BY 3.0
      https://freesound.org/people/klemmy/sounds/203346/   https://freesound.org/people/klemmy/sounds/203344/
      https://creativecommons.org/licenses/by/3.0/
  "TAIKO DRUM 001.wav" by sandyrb, CC BY 4.0
      https://freesound.org/people/sandyrb/sounds/82712/   https://creativecommons.org/licenses/by/4.0/
  Changes made: cut into single hits, some pitched, mixed into the music.
  CC0 (no credit required, with thanks): RutgerMuller, claywh, Mondschein90, .Andre_Onate, Anuj_Shrestha1, bergentroll, DiSK.
The full list with links is in _art/sources/real_instruments/CREDITS.md.

VOICES
All spoken lines are computer-made. No real person's voice was copied: the sample voice of each character was designed from
a written description with Qwen3-TTS (Apache-2.0), and the lines were spoken with Step-Audio-EditX by StepFun (code and model Apache-2.0) and VoxCPM2 by OpenBMB (Apache-2.0).
The models are not part of the game; only the finished recordings are. Scripts: tools/voice_recorder/.
Voices and music are free and clear for release: docs/AUDIO_RELEASE_CLEARANCE.md.

TEXTURES
ambientCG (CC0): Grass004, IndoorEnvironmentHDRI004, Paper002, PavingStones127, Planks023A, Plaster001, Rock001,
RoofingTiles006, ThatchedRoof001A, Wood051, WoodFloor043. Poly Haven (CC0): rock_01.

OTHER AI MODELS USED ON THE WAY (none is shipped with the game)
  Z-Image Turbo (Apache-2.0): painted backdrops behind the maps. BiRefNet (MIT): cutting out portraits.
  Whisper (Apache-2.0): checking the recorded lines.

3D MODELS
Buildings, terrain, map borders, cave mouths, barricades and the travelers' heads are built by this project's own scripts
(tools/, tools/blender/). Some creatures, other characters' heads, weapons and furniture began as meshes generated with
Tencent Hunyuan3D 2.0, then cleaned, fitted and animated here.
  Tencent Hunyuan 3D 2.0 Community License: https://huggingface.co/tencent/Hunyuan3D-2/blob/main/LICENSE
  Tencent claims no rights in the generated models, but section 5(c) says that output may not be used, distributed or
  displayed in the European Union, the United Kingdom or South Korea. OPEN POINT: until those models are replaced, the
  game is not cleared by that licence for these places. See "Licence check" in NOTES.md.
The eight travelers' heads were later reshaped to match their portraits, measured against reference meshes from Microsoft
TRELLIS.2 (MIT, https://github.com/microsoft/TRELLIS.2) and Google GNM (Apache-2.0, https://github.com/google/GNM).

FONT
Source Han Sans (Adobe), SIL Open Font License 1.1, comes with RPG-Cobo.
