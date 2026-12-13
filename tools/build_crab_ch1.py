"""Build Crab Chapter 1's opening (S01 the Wall, S02 Tomoe's office): cast, foes, dialogue and greybox levels.

Run inside the editor (headless is fine):
    UnrealEditor-Cmd.exe RokuganTraveler.uproject -run=pythonscript -script="D:/TravelerUnreal/tools/build_crab_ch1.py"

Everything here is this project's own: the dialogue is the new script in docs/dialogue/crab-ch1.md, and the levels
are greybox blockouts (grey shapes for layout and staging) that the art pass will dress. Re-running updates in place.
"""
import unreal

ROOT = "/Game/Story/Crab/Ch1"
CHARS = "/Game/Characters"
WALL_MAP = ROOT + "/Maps/L_KaiuWall_Watchtower"
OFFICE_MAP = ROOT + "/Maps/L_Garrison_TomoeOffice"

assets = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
E = unreal.TravelerEmotion
Cue = unreal.TravelerCueType


# -------------------------------------------------------------------------------------------- helpers

def asset(name, path, cls):
    full = f"{path}/{name}"
    if eal.does_asset_exist(full):
        found = unreal.load_asset(full)
        if isinstance(found, cls):
            return found
        eal.delete_asset(full)
        unreal.SystemLibrary.collect_garbage()
    made = assets.create_asset(name, path, cls, unreal.DataAssetFactory())
    if made is None:
        raise RuntimeError(f"could not create {full}")
    return made


def save(*items):
    for item in items:
        eal.save_loaded_asset(item)


def stats(**values):
    st = unreal.TravelerStats()
    for key, value in values.items():
        st.set_editor_property(key, value)
    return st


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def cue(kind, actor=None, target=None, duration=0.0, wait=False):
    c = unreal.TravelerStageCue()
    props(c, type=kind, duration=duration, wait=wait)
    if actor:
        c.set_editor_property("actor", actor)
    if target:
        c.set_editor_property("target", target)
    return c


def line(text, speaker=None, emotion=E.NEUTRAL, cues=(), effects=(), title=False):
    l = unreal.TravelerDialogueLine()
    props(l, text=text, emotion=emotion, cues=list(cues), effects=list(effects), title_card=title)
    if speaker:
        l.set_editor_property("speaker", speaker)
    return l


def party(kind, who):
    e = unreal.TravelerEffect()
    props(e, type=kind, character=who)
    return e


def node(node_id, lines=(), battle=None, branches=(), next_node="None"):
    n = unreal.TravelerDialogueNode()
    props(n, id=node_id, lines=list(lines), branches=list(branches), next=next_node)
    if battle:
        n.set_editor_property("battle", battle)
    return n


def won_branch(next_node):
    b = unreal.TravelerDialogueBranch()
    c = unreal.TravelerCondition()
    props(c, type=unreal.TravelerConditionType.FLAG, flag="Battle.Won", compare=unreal.TravelerCompare.NOT_EQUAL, value=0)
    props(b, conditions=[c], next=next_node)
    return b


def rotator(pitch, yaw, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, location, rotation=(0, 0), label=None, tags=()):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*location), rotator(*rotation))
    if label:
        a.set_actor_label(label)
    if tags:
        a.set_editor_property("tags", list(tags))
    return a


CUBE = "/Engine/BasicShapes/Cube"


def box(label, center, size, rotation=(0, 0)):
    """A greybox block: center and size in cm."""
    a = spawn(unreal.StaticMeshActor, center, rotation, label)
    a.static_mesh_component.set_static_mesh(unreal.load_asset(CUBE))
    a.set_actor_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    return a


def fresh_level(path):
    if eal.does_asset_exist(path):
        if not levels.load_level(path):
            raise RuntimeError("could not load " + path)
        for old in actors.get_all_level_actors():
            if not isinstance(old, (unreal.WorldSettings, unreal.Brush)):
                actors.destroy_actor(old)
    elif not levels.new_level(path):
        raise RuntimeError("could not create " + path)


def npc(label, character, location, yaw, dialogue=None):
    a = spawn(unreal.TravelerNPC, location, (0, yaw), label, tags=[label])
    a.set_editor_property("character", character)
    a.set_editor_property("hide_while_in_party", False)
    if dialogue:
        a.set_editor_property("dialogue", dialogue)
    return a


def camera(tag, location, pitch, yaw, fov=40.0):
    a = spawn(unreal.CameraActor, location, (pitch, yaw), tag, tags=[tag])
    a.camera_component.set_editor_property("field_of_view", fov)
    return a


# -------------------------------------------------------------------------------------------- cast and kit

def weapon(name, label, kind, attack):
    item = asset(name, ROOT + "/Items", unreal.TravelerItemDefinition)
    props(item, display_name=label, category=unreal.TravelerItemCategory.EQUIPMENT, equip_type=kind, bonus=stats(attack=attack))
    save(item)
    return item


def skill(name, label, mp, power, kind, text):
    s = asset(name, ROOT + "/Skills", unreal.TravelerSkillDefinition)
    props(s, display_name=label, description=text, mp_cost=mp, power=power, damage_type=kind)
    save(s)
    return s


def character(name, display, base, growth, gear, skills):
    c = asset(f"CHR_{name}", f"{CHARS}/{name}", unreal.TravelerCharacterDefinition)
    learned = []
    for level, sk in skills:
        entry = unreal.TravelerLearnedSkill()
        props(entry, level=level, skill=sk)
        learned.append(entry)
    props(c, display_name=display, base_stats=base, growth_per_level=growth, skills=learned,
          starting_equipment={unreal.TravelerEquipSlot.WEAPON: gear})
    save(c)
    return c


D = unreal.TravelerDamageType
yari = weapon("ITM_ScoutYari", "Scout's Yari", unreal.TravelerEquipType.YARI, 10)
bow = weapon("ITM_WallBow", "Wall Bow", unreal.TravelerEquipType.YUMI, 8)
club = weapon("ITM_GarrisonTetsubo", "Garrison Tetsubo", unreal.TravelerEquipType.TETSUBO, 12)

thrust = skill("SKL_LowThrust", "Low Thrust", 4, 150, D.SPEAR, "A thrust under the guard.")
pin = skill("SKL_PinningShot", "Pinning Shot", 4, 140, D.BOW, "An arrow through the sleeve, into the wood.")
crush = skill("SKL_StoneFall", "Stone Fall", 5, 150, D.CLUB, "Brings the tetsubo down like a dropped stone.")

natsuko = character("Natsuko", "Hiruma Natsuko",
                    stats(max_hp=130, max_mp=18, attack=16, defense=9, spirit=6, resistance=7, speed=13, evasion=12, critical=5),
                    stats(max_hp=14, max_mp=2, attack=2, defense=1, spirit=1, resistance=1, speed=1), yari, [(1, thrust)])
ryoichi = character("Ryoichi", "Hiruma Ryoichi",
                    stats(max_hp=100, max_mp=14, attack=13, defense=6, spirit=5, resistance=6, speed=12, evasion=6, critical=8),
                    stats(max_hp=11, max_mp=2, attack=2, defense=1, spirit=1, resistance=1, speed=1), bow, [(1, pin)])
sachiko = character("Sachiko", "Hida Sachiko",
                    stats(max_hp=160, max_mp=12, attack=18, defense=13, spirit=4, resistance=6, speed=8, evasion=2, critical=4),
                    stats(max_hp=17, max_mp=1, attack=2, defense=2, spirit=1, resistance=1, speed=1), club, [(1, crush)])
tomoe = asset("CHR_Tomoe", f"{CHARS}/Tomoe", unreal.TravelerCharacterDefinition)
props(tomoe, display_name="Hida Tomoe")
save(tomoe)

# -------------------------------------------------------------------------------------------- foes


def foe(name, label, st, shields, weak, xp, zeni):
    f = asset(name, ROOT + "/Foes", unreal.TravelerEnemyDefinition)
    props(f, display_name=label, stats=st, shields=shields, weaknesses=set(weak), attack_type=D.CLUB, experience=xp, money=zeni)
    save(f)
    return f


raider = foe("ENM_GoblinRaider", "Goblin Raider", stats(max_hp=70, attack=15, defense=5, speed=10), 2, [D.SPEAR, D.FIRE], 15, 12)
hat = foe("ENM_GoblinInAHat", "Goblin in a Straw Hat", stats(max_hp=150, attack=18, defense=8, speed=11), 4, [D.SPEAR, D.BOW], 40, 30)
raid = asset("ENC_GoblinRaid", ROOT + "/Foes", unreal.TravelerEncounterDefinition)
props(raid, enemies=[raider, hat, raider], can_flee=False)
save(raid)

# -------------------------------------------------------------------------------------------- cinematics

def crane_sequence(name, frames, start, end, fps=30):
    """A Level Sequence with one spawned cine camera moving from start to end ((x, y, z), (pitch, yaw)).
    Returns None (and logs why) if the Sequencer scripting API refuses, so the chapter still builds."""
    try:
        path = ROOT + "/Cinematics"
        full = f"{path}/{name}"
        if eal.does_asset_exist(full):
            eal.delete_asset(full)
            unreal.SystemLibrary.collect_garbage()
        seq = assets.create_asset(name, path, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
        seq.set_display_rate(unreal.FrameRate(fps, 1))
        seq.set_playback_start(0)
        seq.set_playback_end(frames)
        cam = seq.add_spawnable_from_class(unreal.CineCameraActor)
        cut = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
        cut.set_range(0, frames)
        binding_id = seq.get_binding_id(cam) if hasattr(seq, "get_binding_id") else seq.make_binding_id(cam, unreal.MovieSceneObjectBindingSpace.LOCAL)
        cut.set_camera_binding_id(binding_id)
        move = cam.add_track(unreal.MovieScene3DTransformTrack).add_section()
        move.set_range(0, frames)
        channels = move.get_all_channels()
        # Channels: location x y z, rotation roll pitch yaw, scale x y z.
        for frame, (loc, (pitch, yaw)) in ((0, start), (frames, end)):
            values = [loc[0], loc[1], loc[2], 0.0, pitch, yaw]
            for channel, value in zip(channels[:6], values):
                channel.add_key(unreal.FrameNumber(frame), value)
        eal.save_loaded_asset(seq)
        return seq
    except Exception as error:  # noqa: BLE001 - authoring must not stop the chapter build
        unreal.log_error(f"Cinematic {name} not built: {error}")
        return None


H = 1200
cold_open = crane_sequence("SEQ_ColdOpen_Wall", 240,
                           ((-150, -1500, H + 150), (-4, 90)),     # low by a torch, looking along the walkway
                           ((-1900, -2700, H + 1150), (-22, 55)))  # up and back: the Wall receding into the night


def sequence_cue(seq):
    c = unreal.TravelerStageCue()
    props(c, type=Cue.SEQUENCE)
    c.set_editor_property("sequence", seq)
    return c


# -------------------------------------------------------------------------------------------- dialogue

J, L = unreal.TravelerEffectType.JOIN_PARTY, unreal.TravelerEffectType.LEAVE_PARTY
s01 = asset("DLG_S01_LongGreyLine", ROOT + "/Dialogue", unreal.TravelerDialogue)
props(s01, notes="Crab Ch1 S01 (main M100). New script: docs/dialogue/crab-ch1.md. Night, rain (rain pending art).",
      start_node="open", outfit="Night")
s01.set_editor_property("nodes", [
    node("open", [
        line("The Kaiu Wall\n\nIt has never once been quiet for a whole night.", title=True,
             cues=[sequence_cue(cold_open)] if cold_open else [cue(Cue.CAMERA, target="CamWall")]),
        line("Hiruma! Company on the north stair!", sachiko,
             cues=[cue(Cue.CAMERA, target="CamTrio", duration=1.2, wait=True), cue(Cue.LOOK_AT, "Player", "Sachiko")]),
        line("Count?", natsuko),
        line("A dozen, give or take a nose. One's wearing a hat.", sachiko),
        line("...A hat.", natsuko),
        line("Straw. Wide brim. Honestly, it suits him.", sachiko),
        line("Then he's mine. Nobody climbs my Wall better dressed than me.", natsuko, E.HAPPY),
        line("Natsuko, the left!", ryoichi, cues=[cue(Cue.LOOK_AT, "Player", "Ryoichi")]),
        line("I see them. Keep behind me.", natsuko, E.DETERMINED),
        line("Behind you is where I live.", ryoichi, effects=[party(J, ryoichi), party(J, sachiko)]),
    ], next_node="raid"),
    node("raid", battle=raid, branches=[won_branch("after")], next_node="fallen"),
    node("fallen", [line("Natsuko drags herself up off the stones. The goblins are still coming.")], next_node="raid"),
    node("after", [
        line("Look at that. You knocked the style clean off him.", sachiko,
             effects=[party(L, ryoichi), party(L, sachiko)], cues=[cue(Cue.CAMERA, target="CamTrio")]),
        line("He never had style. He had a hat.", natsuko, E.HAPPY),
        line("You're bleeding.", ryoichi, cues=[cue(Cue.LOOK_AT, "Player", "Ryoichi")]),
        line("Most of it's his.", natsuko, E.HURT),
        line("The map case is soaked through.", ryoichi, cues=[cue(Cue.CAMERA, target="CamMapCase", duration=0.8, wait=True)]),
        line("It's oiled. Nothing gets in. Nothing ever has.", natsuko, E.WORRIED),
        line("You'll still open it tonight. You always do.", ryoichi),
        line("Get some sleep, Ryoichi. I'll take the watch.", natsuko,
             cues=[cue(Cue.WAIT, duration=1.5), cue(Cue.CAMERA, target="CamTrio", duration=0.8)]),
        line("You always take the watch.", ryoichi),
        line("Then nothing's changed. Goodnight.", natsuko),
    ]),
])
save(s01)

s02 = asset("DLG_S02_LeaveUnwanted", ROOT + "/Dialogue", unreal.TravelerDialogue)
props(s02, notes="Crab Ch1 S02 (main M110). New script: docs/dialogue/crab-ch1.md.", start_node="office")
s02.set_editor_property("nodes", [
    node("office", [
        line("Ninety-one nights on the Wall. Not one of them off.", tomoe,
             cues=[cue(Cue.CAMERA, target="CamDesk", duration=1.0, wait=True), cue(Cue.LOOK_AT, "Player", "Tomoe")]),
        line("The Wall didn't take any off either, Tomoe-sama.", natsuko),
        line("And a cracked rib the surgeon heard about from your sergeant. Not from you.", tomoe),
        line("It was a small crack.", natsuko, E.DETERMINED),
        line("You're on leave. As of now.", tomoe, cues=[cue(Cue.LOOK_AT, "Tomoe", "Player")]),
        line("With respect, Tomoe-sama, I'm needed here.", natsuko, E.DETERMINED),
        line("You're needed alive. A supply cart leaves for Hoshi-no-Ichi this morning. Ride with it, see it gets there, "
             "then stay a week. Sleep in a bed. Eat something hot.", tomoe),
        line("And if I say no?", natsuko, E.DETERMINED),
        line("Then I'll find you a post counting latrine buckets until you change your mind.", tomoe),
        line("...I'll take the cart.", natsuko),
        line("Good. And Hiruma: try to enjoy it.", tomoe),
        line("I'm not sure I remember how.", natsuko, E.WORRIED),
        line("That's the Wall's fault, not yours. Go.", tomoe),
    ]),
])
save(s02)

new_game = asset("NG_CrabCh1", ROOT, unreal.TravelerNewGameDefinition)
props(new_game, starting_party=[natsuko], starting_money=100, starting_party_cap=4)
save(new_game)

# -------------------------------------------------------------------------------------------- the Wall (night)

fresh_level(WALL_MAP)
# The walkway runs along Y; the Shadowlands side is +X (dark), the Empire side -X. 50 m long, 6 m wide, 12 m up (H).
box("Walkway", (0, 0, H - 50), (600, 5000, 100))
box("WallBody", (0, 0, (H - 100) / 2), (900, 5000, H - 100))
for side, x in (("Outer", 330), ("Inner", -330)):
    box(f"Parapet{side}", (x, 0, H + 40), (60, 5000, 80))
for i in range(-12, 13):
    box(f"Merlon{i + 12}", (330, i * 200, H + 130), (70, 90, 100))
box("Watchtower", (0, 2700, H + 300), (900, 400, 800))
box("TowerRoof", (0, 2700, H + 760), (1100, 600, 120))
box("Stair", (-200, -2400, H - 150), (200, 300, 100), (0, 0))
box("Ground", (-3000, 0, -20), (6000, 12000, 40))
box("Shadowlands", (6000, 0, -600), (8000, 12000, 40))

moon = spawn(unreal.DirectionalLight, (0, 0, H + 2000), (-35, 150), "Moon")
moon.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
props(moon.light_component, intensity=0.6, light_color=unreal.Color(r=150, g=170, b=255, a=255), atmosphere_sun_light=True)
sky = spawn(unreal.SkyLight, (0, 0, H + 1000), label="SkyLight")
sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
props(sky.light_component, real_time_capture=True, intensity=0.35)
spawn(unreal.SkyAtmosphere, (0, 0, 0), label="SkyAtmosphere")
fog = spawn(unreal.ExponentialHeightFog, (0, 0, H - 400), label="Fog")
props(fog.component, fog_density=0.06)
for i, y in enumerate(range(-2000, 2400, 800)):
    torch = spawn(unreal.PointLight, (290, y, H + 220), label=f"Torch{i}")
    torch.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    props(torch.light_component, intensity=1200.0, attenuation_radius=700.0,
          light_color=unreal.Color(r=255, g=150, b=70, a=255))
    box(f"TorchPost{i}", (300, y, H + 120), (12, 12, 180))

settings = spawn(unreal.TravelerLevelSettings, (0, 0, H + 300), label="LevelSettings")
props(settings, camera_yaw=0.0, new_game_for_testing=new_game)
spawn(unreal.PlayerStart, (-60, 300, H + 100), (0, 0), "PlayerStart")
npc("Sachiko", sachiko, (120, 1100, H + 100), -100)
npc("Ryoichi", ryoichi, (-180, -350, H + 100), 60)
camera("CamWall", (-2600, -2600, H + 900), -14, 40, 55)
# The three stand along the walkway (Ryoichi y -350, Natsuko y 300, Sachiko y 1100): frame them from the inner side.
camera("CamTrio", (-1500, 375, H + 650), -20, 0, 55)
# Close on Natsuko and the case on her back, from behind her shoulder on the inner side.
camera("CamMapCase", (-260, 120, H + 210), -10, 42, 35)
scene = spawn(unreal.TravelerSceneTrigger, (0, 0, H + 100), label="Scene_S01")
props(scene, dialogue=s01, auto_start=True, done_flag="Crab.Ch1.S01")
scene.set_editor_property("next_level", unreal.SoftObjectPath(OFFICE_MAP + "." + OFFICE_MAP.rsplit("/", 1)[1]))  # a World path
scene.set_editor_property("next_spawn", "Door")
levels.save_current_level()

# -------------------------------------------------------------------------------------------- Tomoe's office

fresh_level(OFFICE_MAP)
box("Floor", (0, 0, -10), (900, 700, 20))
for label, center, size in (("WallN", (450, 0, 160), (20, 700, 340)), ("WallS", (-450, 0, 160), (20, 700, 340)),
                            ("WallE", (0, 350, 160), (900, 20, 340)), ("WallW", (0, -350, 160), (900, 20, 340))):
    box(label, center, size)
box("Desk", (250, 0, 40), (120, 260, 80))
box("Shelf", (430, -200, 120), (30, 200, 240))
box("ReportScroll", (220, 20, 85), (30, 50, 6))
lamp = spawn(unreal.PointLight, (150, 0, 260), label="Lamp")
lamp.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
props(lamp.light_component, intensity=1800.0, attenuation_radius=900.0, light_color=unreal.Color(r=255, g=200, b=140, a=255))
window = spawn(unreal.DirectionalLight, (0, 0, 800), (-40, -60), "DawnLight")
window.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
props(window.light_component, intensity=0.8, light_color=unreal.Color(r=255, g=200, b=160, a=255))
office_sky = spawn(unreal.SkyLight, (0, 0, 500), label="SkyLight")
office_sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
props(office_sky.light_component, real_time_capture=True, intensity=0.6)
spawn(unreal.SkyAtmosphere, (0, 0, 0), label="SkyAtmosphere")
# A small room makes auto-exposure push the image bright; pull it back so the lamp reads as the light source.
office_post = spawn(unreal.PostProcessVolume, (0, 0, 150), label="Exposure")
office_post.set_editor_property("unbound", True)
office_settings_pp = office_post.get_editor_property("settings")
office_settings_pp.set_editor_property("override_auto_exposure_bias", True)
office_settings_pp.set_editor_property("auto_exposure_bias", -1.5)
office_post.set_editor_property("settings", office_settings_pp)
office_settings = spawn(unreal.TravelerLevelSettings, (0, 0, 300), label="LevelSettings")
props(office_settings, view_height=800.0)
door_start = spawn(unreal.PlayerStart, (-300, 0, 100), (0, 0), "PlayerStart_Door")
door_start.set_editor_property("player_start_tag", "Door")
npc("Tomoe", tomoe, (330, 0, 100), 180)
camera("CamDesk", (-250, -230, 190), -8, 25, 45)
office_scene = spawn(unreal.TravelerSceneTrigger, (0, 0, 100), label="Scene_S02")
props(office_scene, dialogue=s02, auto_start=True, required_flag="Crab.Ch1.S01", done_flag="Crab.Ch1.S02")
# After S02 the cart takes her up the coast (built by build_crab_ch1_town.py).
office_scene.set_editor_property("next_level", unreal.SoftObjectPath(ROOT + "/Maps/L_HoshiNoIchi_Town.L_HoshiNoIchi_Town"))
office_scene.set_editor_property("next_spawn", "Cart")
levels.save_current_level()

unreal.log("Crab Ch1 opening built: " + WALL_MAP + ", " + OFFICE_MAP)
