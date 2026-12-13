"""Build /Game/Dev/Maps/Dev_Field: a small test level for the field systems (walking, camera, talking, doors).

Run inside the editor (headless is fine):
    UnrealEditor-Cmd.exe RokuganTraveler.uproject -run=pythonscript -script="D:/TravelerUnreal/tools/build_dev_field.py"

Re-running replaces the level and its dev assets. Nothing here is game content: it exists to check systems.
"""
import unreal

DEV = "/Game/Dev"
MAP = DEV + "/Maps/Dev_Field"

assets = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def fresh_asset(name, path, cls):
    """The asset, created if missing. Existing assets are updated in place: deleting and recreating one with the same
    name in one session collides with the deleted copy still in memory."""
    full = f"{path}/{name}"
    if eal.does_asset_exist(full):
        asset = unreal.load_asset(full)
        if isinstance(asset, cls):
            return asset
        eal.delete_asset(full)
        unreal.SystemLibrary.collect_garbage()
    asset = assets.create_asset(name, path, cls, unreal.DataAssetFactory())
    if asset is None:
        raise RuntimeError(f"could not create {full}")
    return asset


def line(text, speaker=None, emotion=unreal.TravelerEmotion.NEUTRAL, name=None):
    l = unreal.TravelerDialogueLine()
    l.set_editor_property("text", text)
    l.set_editor_property("emotion", emotion)
    if speaker:
        l.set_editor_property("speaker", speaker)
    if name:
        l.set_editor_property("speaker_name", name)
    return l


def choice(text, next_node):
    c = unreal.TravelerDialogueChoice()
    c.set_editor_property("text", text)
    c.set_editor_property("next", next_node)
    return c


def cue(kind, actor=None, target=None, duration=0.0, wait=False):
    c = unreal.TravelerStageCue()
    c.set_editor_property("type", kind)
    if actor:
        c.set_editor_property("actor", actor)
    if target:
        c.set_editor_property("target", target)
    c.set_editor_property("duration", duration)
    c.set_editor_property("wait", wait)
    return c


def staged(text, speaker=None, emotion=unreal.TravelerEmotion.NEUTRAL, cues=()):
    l = line(text, speaker, emotion)
    l.set_editor_property("cues", list(cues))
    return l


def node(node_id, lines, choices=(), next_node="None"):
    n = unreal.TravelerDialogueNode()
    n.set_editor_property("id", node_id)
    n.set_editor_property("lines", list(lines))
    n.set_editor_property("choices", list(choices))
    n.set_editor_property("next", next_node)
    return n


def rotator(pitch_yaw_roll):
    # unreal.Rotator's positional order is (roll, pitch, yaw); name them to avoid mix-ups.
    pitch, yaw, roll = pitch_yaw_roll
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, location, rotation=(0, 0, 0), label=None, tags=()):
    """rotation is (pitch, yaw, roll) in degrees."""
    actor = actors.spawn_actor_from_class(cls, unreal.Vector(*location), rotator(rotation))
    if tags:
        actor.set_editor_property("tags", list(tags))
    if label:
        actor.set_actor_label(label)
    return actor


def mesh_actor(mesh_path, location, scale, label, rotation=(0, 0, 0)):
    actor = spawn(unreal.StaticMeshActor, location, rotation, label)
    actor.static_mesh_component.set_static_mesh(unreal.load_asset(mesh_path))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    return actor


# -------------------------------------------------------------------------------------------- dev assets

monk = fresh_asset("CHR_DevMonk", DEV + "/Characters", unreal.TravelerCharacterDefinition)
monk.set_editor_property("display_name", "Wandering Monk")
eal.save_loaded_asset(monk)

talk = fresh_asset("DLG_DevMonk", DEV + "/Dialogue", unreal.TravelerDialogue)
talk.set_editor_property("notes", "Dev test conversation; not game content.")
talk.set_editor_property("start_node", "greet")
talk.set_editor_property("nodes", [
    node("greet", [
        line("The road east is long, traveler. Rest a while?", monk, unreal.TravelerEmotion.HAPPY),
        line("(The monk sets down his staff and waits.)"),
    ], [choice("Ask about the road", "road"), choice("Ask his name", "name"), choice("Walk on", "None")]),
    node("road", [line("Bandits watch the pass at dusk. Travel by day.", monk, unreal.TravelerEmotion.WORRIED)], next_node="bye"),
    node("name", [line("A name is a heavy thing to carry. I set mine down years ago.", monk)], next_node="bye"),
    node("bye", [line("Fortune walk with you.", monk, unreal.TravelerEmotion.HAPPY)]),
])
eal.save_loaded_asset(talk)

# A staged scene: the camera blends to a close shot while the elder walks to her mark, then they face each other.
elder = fresh_asset("CHR_DevElder", DEV + "/Characters", unreal.TravelerCharacterDefinition)
elder.set_editor_property("display_name", "Village Elder")
eal.save_loaded_asset(elder)

Cue = unreal.TravelerCueType
scene = fresh_asset("DLG_DevElderScene", DEV + "/Dialogue", unreal.TravelerDialogue)
scene.set_editor_property("notes", "Dev test of staging cues; not game content.")
scene.set_editor_property("start_node", "scene")
scene.set_editor_property("nodes", [
    node("scene", [
        staged("(An old woman makes her way over, leaning on her stick.)", cues=[
            cue(Cue.CAMERA, target="CloseCam", duration=1.0, wait=True),
            cue(Cue.MOVE_TO, actor="Elder", target="Mark_A", wait=True),
        ]),
        staged("So you're the one the crows spoke of.", elder, cues=[
            cue(Cue.LOOK_AT, actor="Elder", target="Player"),
            cue(Cue.LOOK_AT, actor="Player", target="Elder"),
        ]),
        staged("Come. There's a story you should hear, and this road is no place for it.", elder, unreal.TravelerEmotion.WORRIED,
               cues=[cue(Cue.WAIT, duration=0.5)]),
    ]),
])
eal.save_loaded_asset(scene)

# A party and a battle to test with: a scout with a yari, and goblins weak to spears.
def stats(**values):
    st = unreal.TravelerStats()
    for key, value in values.items():
        st.set_editor_property(key, value)
    return st

yari = fresh_asset("ITM_DevYari", DEV + "/Battle", unreal.TravelerItemDefinition)
yari.set_editor_property("display_name", "Training Yari")
yari.set_editor_property("category", unreal.TravelerItemCategory.EQUIPMENT)
yari.set_editor_property("equip_type", unreal.TravelerEquipType.YARI)
yari.set_editor_property("bonus", stats(attack=12))
eal.save_loaded_asset(yari)

herb = fresh_asset("ITM_DevHerb", DEV + "/Battle", unreal.TravelerItemDefinition)
herb.set_editor_property("display_name", "Field Herb")
herb.set_editor_property("restore_hp", 40)
eal.save_loaded_asset(herb)

lunge = fresh_asset("SKL_DevLunge", DEV + "/Battle", unreal.TravelerSkillDefinition)
lunge.set_editor_property("display_name", "Long Lunge")
lunge.set_editor_property("mp_cost", 4)
lunge.set_editor_property("power", 160)
lunge.set_editor_property("damage_type", unreal.TravelerDamageType.SPEAR)
eal.save_loaded_asset(lunge)

scout = fresh_asset("CHR_DevScout", DEV + "/Characters", unreal.TravelerCharacterDefinition)
scout.set_editor_property("display_name", "Dev Scout")
scout.set_editor_property("base_stats", stats(max_hp=120, max_mp=20, attack=18, defense=8, spirit=6, resistance=6, speed=14, evasion=8, critical=5))
scout.set_editor_property("growth_per_level", stats(max_hp=12, max_mp=2, attack=2, defense=1, spirit=1, resistance=1, speed=1))
learned = unreal.TravelerLearnedSkill()
learned.set_editor_property("level", 1)
learned.set_editor_property("skill", lunge)
scout.set_editor_property("skills", [learned])
scout.set_editor_property("starting_equipment", {unreal.TravelerEquipSlot.WEAPON: yari})
eal.save_loaded_asset(scout)

goblin = fresh_asset("ENM_DevGoblin", DEV + "/Battle", unreal.TravelerEnemyDefinition)
goblin.set_editor_property("display_name", "Goblin")
goblin.set_editor_property("stats", stats(max_hp=60, attack=14, defense=4, speed=9))
goblin.set_editor_property("shields", 2)
goblin.set_editor_property("weaknesses", {unreal.TravelerDamageType.SPEAR, unreal.TravelerDamageType.FIRE})
goblin.set_editor_property("experience", 12)
goblin.set_editor_property("money", 20)
eal.save_loaded_asset(goblin)

raid = fresh_asset("ENC_DevGoblins", DEV + "/Battle", unreal.TravelerEncounterDefinition)
raid.set_editor_property("enemies", [goblin, goblin])
eal.save_loaded_asset(raid)

new_game = fresh_asset("NG_Dev", DEV, unreal.TravelerNewGameDefinition)
new_game.set_editor_property("starting_party", [scout])
new_game.set_editor_property("starting_items", {herb: 3})
eal.save_loaded_asset(new_game)

# -------------------------------------------------------------------------------------------- level

if eal.does_asset_exist(MAP):
    if not levels.load_level(MAP):
        raise RuntimeError("could not load " + MAP)
    # Clear it and build again; the world settings and default brush can't be removed and needn't be.
    for old in actors.get_all_level_actors():
        if not isinstance(old, (unreal.WorldSettings, unreal.Brush)):
            actors.destroy_actor(old)
elif not levels.new_level(MAP):
    raise RuntimeError("could not create " + MAP)

mesh_actor("/Engine/BasicShapes/Plane", (0, 0, 0), (40, 40, 1), "Ground")
for i, (x, y, h) in enumerate([(600, -500, 2), (-400, 700, 3), (900, 600, 1), (-800, -700, 4)]):
    mesh_actor("/Engine/BasicShapes/Cube", (x, y, h * 50), (2, 2, h), f"Block{i}")
# A 0.5 m step and a 1 m ledge, to check the step-up rule (one should climb, one shouldn't).
mesh_actor("/Engine/BasicShapes/Cube", (300, 400, 25), (3, 3, 0.5), "Step50cm")
mesh_actor("/Engine/BasicShapes/Cube", (300, 800, 50), (3, 3, 1), "Ledge100cm")

sun = spawn(unreal.DirectionalLight, (0, 0, 800), (-50, -30, 0), "Sun")
sun.light_component.set_editor_property("atmosphere_sun_light", True)
sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky = spawn(unreal.SkyLight, (0, 0, 600), label="SkyLight")
sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky.light_component.set_editor_property("real_time_capture", True)
spawn(unreal.SkyAtmosphere, (0, 0, 0), label="SkyAtmosphere")
spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Fog")

settings = spawn(unreal.TravelerLevelSettings, (0, 0, 200), label="LevelSettings")
settings.set_editor_property("new_game_for_testing", new_game)
spawn(unreal.PlayerStart, (-200, 0, 100), label="PlayerStart")
east = spawn(unreal.PlayerStart, (1400, -1400, 100), (0, 180, 0), "PlayerStart_East")
east.set_editor_property("player_start_tag", "East")

npc = spawn(unreal.TravelerNPC, (200, 0, 100), (0, 180, 0), "Monk")
npc.set_editor_property("dialogue", talk)
npc.set_editor_property("character", monk)

grandmother = spawn(unreal.TravelerNPC, (-200, -900, 100), (0, 90, 0), "Elder", tags=["Elder"])
grandmother.set_editor_property("dialogue", scene)
grandmother.set_editor_property("character", elder)
spawn(unreal.TargetPoint, (-200, -260, 10), label="Mark_A", tags=["Mark_A"])
# Low and close, on the field camera's side of the scene so a blend to it doesn't swing round: it looks along +X at
# the player and the elder's mark. (Blending between cameras facing opposite ways sweeps the view through the level.)
spawn(unreal.CameraActor, (-950, -130, 260), (-12, 0, 0), "CloseCam", tags=["CloseCam"])

door = spawn(unreal.TravelerDoor, (-1500, 1500, 120), label="WarpToEast")
door.set_editor_property("target_spawn", "East")
mesh_actor("/Engine/BasicShapes/Cylinder", (-1500, 1500, 5), (2.4, 2.4, 0.1), "WarpPad")

levels.save_current_level()

basic = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
unreal.log("BasicShapeMaterial vector parameters: " + ", ".join(
    str(n) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(basic)))
unreal.log(f"Dev_Field built: {MAP}")
