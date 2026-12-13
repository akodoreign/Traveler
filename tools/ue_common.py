"""Shared helpers for the editor-Python content builders (run inside the Unreal editor)."""
import unreal

assets = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
E = unreal.TravelerEmotion
Cue = unreal.TravelerCueType
Effect = unreal.TravelerEffectType
D = unreal.TravelerDamageType

CUBE = "/Engine/BasicShapes/Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder"


# -------------------------------------------------------------------------------------------- assets

def asset(name, path, cls, factory=None):
    """The asset, created if missing; existing ones are updated in place."""
    full = f"{path}/{name}"
    if eal.does_asset_exist(full):
        found = unreal.load_asset(full)
        if isinstance(found, cls):
            return found
        eal.delete_asset(full)
        unreal.SystemLibrary.collect_garbage()
    made = assets.create_asset(name, path, cls, factory or unreal.DataAssetFactory())
    if made is None:
        raise RuntimeError(f"could not create {full}")
    return made


def save(*items):
    for item in items:
        eal.save_loaded_asset(item)


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def character(name, display):
    """A speaking character without battle stats (townsfolk)."""
    c = asset(f"CHR_{name}", f"/Game/Characters/{name}", unreal.TravelerCharacterDefinition)
    props(c, display_name=display)
    save(c)
    return c


# -------------------------------------------------------------------------------------------- dialogue

def cue(kind, actor=None, target=None, duration=0.0, wait=False):
    c = unreal.TravelerStageCue()
    props(c, type=kind, duration=duration, wait=wait)
    if actor:
        c.set_editor_property("actor", actor)
    if target:
        c.set_editor_property("target", target)
    return c


def line(text, speaker=None, emotion=None, cues=(), effects=(), name=None, title=False, conditions=()):
    l = unreal.TravelerDialogueLine()
    props(l, text=text, emotion=emotion or E.NEUTRAL, cues=list(cues), effects=list(effects), title_card=title,
          conditions=list(conditions))
    if speaker:
        l.set_editor_property("speaker", speaker)
    if name:
        l.set_editor_property("speaker_name", name)
    return l


def flag_is(flag, compare=None, value=0):
    c = unreal.TravelerCondition()
    props(c, type=unreal.TravelerConditionType.FLAG, flag=flag, compare=compare or unreal.TravelerCompare.NOT_EQUAL, value=value)
    return c


def flag_unset(flag):
    return flag_is(flag, unreal.TravelerCompare.EQUAL, 0)


def chance(percent):
    c = unreal.TravelerCondition()
    props(c, type=unreal.TravelerConditionType.CHANCE, value=percent)
    return c


def set_flag(flag, value=1):
    e = unreal.TravelerEffect()
    props(e, type=Effect.SET_FLAG, flag=flag, value=value)
    return e


def add_flag(flag, value=1):
    e = unreal.TravelerEffect()
    props(e, type=Effect.ADD_TO_FLAG, flag=flag, value=value)
    return e


def objective(text):
    e = unreal.TravelerEffect()
    props(e, type=Effect.SET_OBJECTIVE, text=text)
    return e


def party(kind, who):
    e = unreal.TravelerEffect()
    props(e, type=kind, character=who)
    return e


def choice(text, next_node, effects=(), conditions=()):
    c = unreal.TravelerDialogueChoice()
    props(c, text=text, next=next_node, effects=list(effects), conditions=list(conditions))
    return c


def branch(conditions, next_node):
    b = unreal.TravelerDialogueBranch()
    props(b, conditions=list(conditions), next=next_node)
    return b


def node(node_id, lines=(), choices=(), branches=(), next_node="None", battle=None):
    n = unreal.TravelerDialogueNode()
    props(n, id=node_id, lines=list(lines), choices=list(choices), branches=list(branches), next=next_node)
    if battle:
        n.set_editor_property("battle", battle)
    return n


def dialogue(name, path, notes, nodes, start=None, outfit=None):
    d = asset(name, path, unreal.TravelerDialogue)
    props(d, notes=notes, start_node=start or nodes[0].get_editor_property("id"), nodes=nodes)
    if outfit:
        d.set_editor_property("outfit", outfit)
    problems = d.validate() if hasattr(d, "validate") else []
    if problems:
        raise RuntimeError(f"{name}: " + "; ".join(problems))
    save(d)
    return d


# -------------------------------------------------------------------------------------------- levels

def rotator(pitch, yaw, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def spawn(cls, location, rotation=(0, 0), label=None, tags=()):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*location), rotator(*rotation))
    if label:
        a.set_actor_label(label)
    if tags:
        a.set_editor_property("tags", list(tags))
    return a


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


def world_path(map_path):
    return unreal.SoftObjectPath(map_path + "." + map_path.rsplit("/", 1)[1])


def movable(light_actor):
    light_actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return light_actor


def sky_and_sun(sun_pitch=-45, sun_yaw=-30, sun_intensity=3.0, sky_intensity=1.0, fog_density=0.02):
    sun = movable(spawn(unreal.DirectionalLight, (0, 0, 1500), (sun_pitch, sun_yaw), "Sun"))
    props(sun.light_component, intensity=sun_intensity, atmosphere_sun_light=True)
    sky = movable(spawn(unreal.SkyLight, (0, 0, 1200), label="SkyLight"))
    props(sky.light_component, real_time_capture=True, intensity=sky_intensity)
    spawn(unreal.SkyAtmosphere, (0, 0, 0), label="SkyAtmosphere")
    fog = spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Fog")
    props(fog.component, fog_density=fog_density)


def point_light(label, location, intensity, radius, rgb):
    light = movable(spawn(unreal.PointLight, location, label=label))
    props(light.light_component, intensity=intensity, attenuation_radius=radius,
          light_color=unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    return light


def npc(label, character_def, location, yaw, dialogue_asset=None):
    a = spawn(unreal.TravelerNPC, location, (0, yaw), label, tags=[label])
    if character_def:
        a.set_editor_property("character", character_def)
    a.set_editor_property("hide_while_in_party", False)
    if dialogue_asset:
        a.set_editor_property("dialogue", dialogue_asset)
    return a


def camera(tag, location, pitch, yaw, fov=45.0):
    a = spawn(unreal.CameraActor, location, (pitch, yaw), tag, tags=[tag])
    a.camera_component.set_editor_property("field_of_view", fov)
    return a


def player_start(location, yaw=0, tag=None):
    start = spawn(unreal.PlayerStart, location, (0, yaw), f"PlayerStart_{tag}" if tag else "PlayerStart")
    if tag:
        start.set_editor_property("player_start_tag", tag)
    return start


def door(label, location, target_map, target_spawn, size=(60, 200, 150), interact=False):
    d = spawn(unreal.TravelerDoor, location, label=label)
    d.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*size))
    if target_map:
        d.set_editor_property("target_level", world_path(target_map))
    props(d, target_spawn=target_spawn, require_interact=interact)
    return d


def scene_trigger(label, location, dialogue_asset, auto=False, required=None, done=None, next_map=None, next_spawn=None,
                  size=(150, 150, 120)):
    t = spawn(unreal.TravelerSceneTrigger, location, label=label, tags=[label])
    t.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(*size))
    props(t, dialogue=dialogue_asset, auto_start=auto)
    if required:
        t.set_editor_property("required_flag", required)
    if done:
        t.set_editor_property("done_flag", done)
    if next_map:
        t.set_editor_property("next_level", world_path(next_map))
    if next_spawn:
        t.set_editor_property("next_spawn", next_spawn)
    return t


def examine(label, location, dialogue_asset, hide_when=None, required=None):
    x = spawn(unreal.TravelerExamine, location, label=label)
    x.set_editor_property("dialogue", dialogue_asset)
    if hide_when:
        x.set_editor_property("hide_when_flag", hide_when)
    if required:
        x.set_editor_property("required_flag", required)
    return x


def level_settings(location, view_height=None, new_game=None, yaw=0.0):
    s = spawn(unreal.TravelerLevelSettings, location, label="LevelSettings")
    s.set_editor_property("camera_yaw", yaw)
    if view_height:
        s.set_editor_property("view_height", view_height)
    if new_game:
        s.set_editor_property("new_game_for_testing", new_game)
    return s
