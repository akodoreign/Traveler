"""Install event staging on the final map data. Safe to repeat after partial builds."""
import json
from copy import deepcopy
from pathlib import Path

import kudo_staging as kudo
import phoenix_rendezvous as phoenix
import dreaming_carp
import megu_room
import shutai_encounters
import floating_flowers
import willow_teahouse
import kanemori_proposal
import hire_departure
import temple_hospital
import fever_watch
import last_hunt
import hoshi_cart
import drop_soup
import drop_soup_motion
import cellar_barrel
import squid_retreat
import beach_terms
import cove_rope
import archive_quest
import tidal_letter
import crane_camp
import ridge_farewell
import turning_tide
import third_step
import garden_rehearsal
import pulley_forest
import ram_road
import shrine_relief
import dry_cave
import forest_fire
import pearl_road
import carved_word
import brood_roots
import walking_fire
import duty_plaque
import eight_shields
import smoke_court
import damned_time
import last_orbit
import crane_return
import flight_road
import plum_field
import votive_road
import valley_road
import last_roads
import falling_glaze
import morning_root
import hida_marker
import kitsuki_desk
import lion_board
import phoenix_shade
import caravan_feast
import last_supper
import mitsue_return
import end_lanterns
import moss_case
import hana_post
import fence_post
import tide_chart
import letter_fan
import salt_confession
import borrowed_poem
import crab_crossing
import paper_rain
import harvest_bow
import pitchback_snap
import cove_posts
import cove_tax
import cove_seam
import white_sash
import tide_toast
import village_sake
import granary_gift
import ebisu_trail
import ridge_riders
import camp_shadows
import falcon_read
import miya_ford
import broken_order
import pass_writ
import hermit_pine
import ridge_ambush
import karo_ridge
import sealed_audience
import loyal_question
import twice_read
import camp_arrival
import wax_reading
import shrine_reeds
import picnic_siege
import camp_letters
import truce_post
import stone_prayer
import rider_watch
import lion_challenge
import ford_morning
import mist_defence
import white_signal
import burning_spars
import fifth_wave
import hunger_breaks
import river_table
import shinomen_trace
import orochi_water
import orochi_return
import shrine_return
import shrine_routes
import hiruma_home
import hiruma_return
import shahai_promise
import shahai_steps
import shahai_sleeve
import well_and_petal
import camp_fire
import stockade_dusk
import shrine_welcome
import roads_together
import nashiko_flight
import forest_march
import first_stance
import duel_sand
import border_report
import yasuki_sake
import six_lights
import road_companion
import guest_pavilion
import masanori_letter
import white_silk
import morishu_dawn
import screen_tea
import port_dispatch
import sanae_recall
import port_boarding
import island_find
import island_return
import castle_find
import castle_return
import wall_shore
import wall_rites
import wall_dawn
import wall_letter
import shrine_vigil
import shrine_lantern
import shrine_discovery
import winter_hearing
import donjon_trail
import quick_throw
import filed_chains
import winter_verdict
import dojo_lesson
import hachiman_rites
import wall_watch
import tomoe_report
import forty_hens
import hoshi_gifts
import hiruma_trail
import storm_witness
import unicorn_road
import ide_inn
import yotomo_pass
import garden_toast
import goroso_hall
import white_squid_port
import yosuke_storm
import first_swell
import asahina_ward
import two_swords
import ronin_tea
import quarry_camp
import field_sumai
import quarry_motion
import night_road
import inn_window
import hoshi_roofs
import egg_altar
import egg_return
import pup_den
import pleasant_eaves
import ushimo_house
import court_frames
import court_gallery
import hoju_motion
import hoju_study
import hoju_history
import magonojo
import magonojo_art
import lion_road
import lion_road_art
import kamatori
import kamatori_art
import jade_tanto
import seal_dance
import history_dinner
import bushido_debate
import sorrow_banner
import isawa_petition
import camellia_dawn
import torii_gift
import dream_estate
import kuzushi_seal
import sealed_library
import coast_scriptorium
import coast_tide
import untouched_tea
import envoy_house
import lake_witnesses
import treaty_wicket
import frost_lantern
import snow_window
import sadahisa
import torch_claims
import ridge_torches
import consumer_scroll
import lantern_memorial
import sober_by_dusk
import same_dojo
import guarded_archive
import ice_duel
import bring_back_maps
import garden_round
import twelfth_name
import before_cold
import jade_ceremony
import wall_return
import bent_sword
import poisoned_tea
import silk_pier
import muika_dump
import kumpei_boathouse
import iaijutsu_advice
import cakon_dock
import cakon_monk
import cakon_alley
import snow_reeds
import lion_toll
import oracle_race
import shrine_town

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent / "_tools/rpgcobo-tool/project"
STEPS = kudo.OBJECTIVES + phoenix.OBJECTIVES + ("Leave the governor's rooms by the southwest stair.", phoenix.ESCORT)
STEPS += dreaming_carp.OBJECTIVES
STEPS += floating_flowers.OBJECTIVES
STEPS += willow_teahouse.OBJECTIVES
STEPS += fever_watch.OBJECTIVES
STEPS += last_hunt.OBJECTIVES
STEPS += wall_return.OBJECTIVES
STEPS += bent_sword.OBJECTIVES
STEPS += poisoned_tea.OBJECTIVES
STEPS += silk_pier.OBJECTIVES
STEPS += muika_dump.OBJECTIVES
STEPS += kumpei_boathouse.OBJECTIVES
STEPS += drop_soup.OBJECTIVES
STEPS += quarry_camp.OBJECTIVES
STEPS += night_road.OBJECTIVES
STEPS += inn_window.OBJECTIVES
STEPS += egg_altar.OBJECTIVES
STEPS += egg_return.OBJECTIVES
STEPS += pleasant_eaves.OBJECTIVES
STEPS += ushimo_house.OBJECTIVES
STEPS += court_gallery.OBJECTIVES
STEPS += hoju_study.OBJECTIVES
STEPS += hoju_history.OBJECTIVES
STEPS += magonojo.OBJECTIVES
STEPS += jade_tanto.OBJECTIVES
STEPS += seal_dance.OBJECTIVES
STEPS += history_dinner.OBJECTIVES
STEPS += bushido_debate.OBJECTIVES
STEPS += sorrow_banner.OBJECTIVES
STEPS += isawa_petition.OBJECTIVES
STEPS += camellia_dawn.OBJECTIVES
STEPS += torii_gift.OBJECTIVES
STEPS += kuzushi_seal.OBJECTIVES
STEPS += sealed_library.OBJECTIVES
STEPS += coast_scriptorium.OBJECTIVES
STEPS += untouched_tea.OBJECTIVES
STEPS += snow_window.OBJECTIVES
STEPS += sadahisa.OBJECTIVES
STEPS += torch_claims.OBJECTIVES
STEPS += ridge_torches.OBJECTIVES
STEPS += consumer_scroll.OBJECTIVES
STEPS += lantern_memorial.OBJECTIVES


def put(path, body):
    if not path.exists() or path.read_bytes() != body:
        path.write_bytes(body)


def write_objectives(project):
    registry = HERE / "_objectives.json"
    rows = json.loads(registry.read_bytes())
    for n, text in enumerate(STEPS, 250):
        if n == len(rows) + 1:
            rows.append(text)
        if n > len(rows) or rows[n-1] != text:
            raise ValueError(f"Resolve story objective ID {n} before rebuilding")
    put(registry, json.dumps(rows, ensure_ascii=False, indent=0).replace("\n", "\r\n").encode())
    out = project / "plugin/rokugan/RokuganObjectives.sk"
    head = out.read_text(encoding="utf-8").splitlines()[:2]
    put(out, ("\r\n".join(head + ["\t" + json.dumps(t, ensure_ascii=False) + "," for t in rows] + ["];", ""])).encode())


def stage_winter_court(maps):
    # gen_maps.py reaches the hearing before the standalone dialogue pass.
    # Apply its original edits only to the compact hearing, preserving rtfx tags
    # so that the later pass recognizes both menus and leaves the cues intact.
    if "M504" in maps and len(winter_hearing.body(maps["M504"])) in (6, 7):
        from apply_dialog_fixes import FIXES, apply_edits
        event = maps["M504"]["event"]["#22#"]
        apply_edits({"M504": {"event": {"#22#": event}}},
                    (fx for fx in FIXES if fx[1] == "M504" and fx[0] in ("before", "after", "dir")))
    winter_hearing.stage(maps)


def apply(maps, gvars):
    kudo.apply(maps, gvars)
    phoenix.apply(maps, gvars)
    dreaming_carp.apply(maps, gvars)
    megu_room.apply(maps, gvars)
    shutai_encounters.apply(maps, gvars)
    floating_flowers.apply(maps, gvars)
    willow_teahouse.apply(maps, gvars)
    kanemori_proposal.apply(maps, gvars)
    hire_departure.apply(maps)
    temple_hospital.apply(maps, gvars)
    fever_watch.apply(maps, gvars)
    last_hunt.apply(maps, gvars)
    wall_return.apply(maps, gvars)
    hoshi_cart.hitch(maps["M101"]["event"])
    hoshi_cart.market(maps)
    drop_soup.apply(maps,gvars)
    cellar_barrel.stage(maps)
    squid_retreat.stage(maps)
    beach_terms.stage(maps)
    cove_rope.stage(maps)
    archive_quest.stage(maps)
    tidal_letter.stage(maps)
    crane_camp.stage(maps)
    ridge_farewell.stage(maps)
    turning_tide.stage(maps,gvars)
    third_step.practice(maps,gvars)
    garden_rehearsal.stage(maps)
    pulley_forest.stage(maps)
    ronin_tea.stage(maps)
    shrine_welcome.stage(maps)
    stockade_dusk.stage(maps)
    ram_road.stage(maps)
    shrine_relief.stage(maps)
    dry_cave.stage(maps)
    forest_fire.stage(maps)
    pearl_road.stage(maps)
    carved_word.stage(maps)
    brood_roots.stage(maps)
    walking_fire.stage(maps)
    duty_plaque.stage(maps)
    eight_shields.stage(maps)
    smoke_court.stage(maps)
    damned_time.stage(maps)
    last_orbit.stage(maps)
    crane_return.stage(maps)
    flight_road.stage(maps)
    plum_field.stage(maps)
    votive_road.stage(maps)
    valley_road.stage(maps)
    last_roads.stage(maps)
    falling_glaze.stage(maps)
    morning_root.stage(maps)
    hida_marker.stage(maps)
    kitsuki_desk.stage(maps)
    lion_board.stage(maps)
    phoenix_shade.stage(maps)
    caravan_feast.stage(maps)
    last_supper.stage(maps)
    mitsue_return.stage(maps)
    end_lanterns.stage(maps)
    moss_case.stage(maps)
    hana_post.stage(maps)
    fence_post.stage(maps)
    tide_chart.stage(maps)
    letter_fan.stage(maps)
    salt_confession.stage(maps)
    borrowed_poem.stage(maps)
    crab_crossing.stage(maps)
    paper_rain.stage(maps)
    harvest_bow.stage(maps)
    pitchback_snap.stage(maps)
    cove_posts.stage(maps)
    cove_tax.stage(maps)
    cove_seam.stage(maps)
    white_sash.stage(maps)
    tide_toast.stage(maps)
    village_sake.stage(maps)
    granary_gift.stage(maps)
    ebisu_trail.stage(maps)
    ridge_riders.stage(maps)
    camp_shadows.stage(maps)
    falcon_read.stage(maps)
    miya_ford.stage(maps)
    broken_order.stage(maps)
    pass_writ.stage(maps)
    hermit_pine.stage(maps)
    ridge_ambush.stage(maps)
    karo_ridge.stage(maps)
    sealed_audience.stage(maps)
    loyal_question.stage(maps)
    twice_read.stage(maps)
    camp_arrival.stage(maps)
    wax_reading.stage(maps)
    shrine_reeds.stage(maps)
    picnic_siege.stage(maps)
    camp_letters.stage(maps)
    truce_post.stage(maps)
    stone_prayer.stage(maps)
    rider_watch.stage(maps)
    lion_challenge.stage(maps)
    ford_morning.stage(maps)
    mist_defence.stage(maps)
    white_signal.stage(maps)
    burning_spars.stage(maps)
    fifth_wave.stage(maps)
    hunger_breaks.stage(maps)
    river_table.stage(maps)
    shinomen_trace.stage(maps)
    orochi_water.stage(maps)
    orochi_return.stage(maps)
    shrine_return.stage(maps)
    shrine_routes.stage(maps)
    storm_witness.stage(maps)
    hiruma_home.stage(maps)
    hiruma_trail.stage(maps)
    hiruma_return.stage(maps)
    unicorn_road.stage(maps)
    ide_inn.stage(maps)
    yotomo_pass.stage(maps)
    shahai_promise.stage(maps)
    shahai_steps.stage(maps)
    shahai_sleeve.stage(maps)
    well_and_petal.stage(maps)
    camp_fire.stage(maps)
    roads_together.stage(maps)
    nashiko_flight.stage(maps)
    forest_march.stage(maps)
    first_stance.stage(maps)
    duel_sand.stage(maps)
    border_report.stage(maps)
    yasuki_sake.stage(maps)
    six_lights.stage(maps,gvars)
    road_companion.stage(maps,gvars)
    guest_pavilion.stage(maps,gvars)
    masanori_letter.stage(maps)
    white_silk.stage(maps,gvars)
    morishu_dawn.stage(maps,gvars)
    screen_tea.stage(maps,gvars)
    port_dispatch.stage(maps)
    sanae_recall.stage(maps)
    port_boarding.stage(maps)
    island_find.stage(maps)
    island_return.stage(maps)
    castle_find.stage(maps)
    castle_return.stage(maps)
    wall_shore.stage(maps)
    wall_rites.stage(maps)
    wall_dawn.stage(maps)
    wall_letter.stage(maps)
    shrine_vigil.stage(maps)
    shrine_lantern.stage(maps)
    shrine_discovery.stage(maps)
    stage_winter_court(maps)
    garden_toast.stage(maps,gvars)
    goroso_hall.stage(maps)
    white_squid_port.stage(maps)
    yosuke_storm.stage(maps)
    first_swell.stage(maps)
    asahina_ward.stage(maps)
    two_swords.stage(maps)
    quarry_camp.apply(maps,gvars)
    field_sumai.apply(maps)
    quick_throw.stage(maps)
    donjon_trail.stage(maps)
    filed_chains.stage(maps)
    winter_verdict.stage(maps)
    dojo_lesson.stage(maps)
    hachiman_rites.stage(maps)
    wall_watch.stage(maps)
    tomoe_report.stage(maps)
    forty_hens.stage(maps)
    hoshi_gifts.stage(maps)
    night_road.apply(maps,gvars)
    inn_window.apply(maps,gvars)
    egg_altar.apply(maps,gvars)
    egg_return.apply(maps,gvars)
    pup_den.apply(maps,gvars)
    pleasant_eaves.apply(maps,gvars)
    ushimo_house.apply(maps,gvars)
    court_gallery.apply(maps,gvars)
    jade_tanto.apply(maps,gvars)
    seal_dance.apply(maps,gvars)
    history_dinner.apply(maps,gvars)
    bushido_debate.apply(maps,gvars)
    sorrow_banner.apply(maps,gvars)
    isawa_petition.apply(maps,gvars)
    camellia_dawn.apply(maps,gvars)
    torii_gift.apply(maps,gvars)
    dream_estate.apply(maps)
    kuzushi_seal.apply(maps,gvars)
    sealed_library.apply(maps,gvars)
    coast_scriptorium.apply(maps,gvars)
    coast_tide.apply(maps,gvars)
    envoy_house.apply(maps,gvars)
    lake_witnesses.apply(maps,gvars)
    treaty_wicket.apply(maps)
    frost_lantern.apply(maps)
    snow_window.apply(maps,gvars)
    sadahisa.apply(maps,gvars)
    torch_claims.apply(maps,gvars)
    ridge_torches.apply(maps,gvars)
    consumer_scroll.apply(maps,gvars)
    lantern_memorial.apply(maps,gvars)
    sober_by_dusk.apply(maps,gvars)
    same_dojo.apply(maps,gvars)
    guarded_archive.apply(maps,gvars)
    ice_duel.apply(maps,gvars)
    bring_back_maps.apply(maps,gvars)
    garden_round.apply(maps,gvars)
    twelfth_name.apply(maps,gvars)
    before_cold.apply(maps,gvars)
    hoju_study.apply(maps,gvars)
    hoju_history.apply(maps,gvars)
    magonojo.apply(maps,gvars)
    lion_road.apply(maps,gvars)
    kamatori.apply(maps,gvars)
    bent_sword.apply(maps, gvars)
    poisoned_tea.apply(maps, gvars)
    silk_pier.apply(maps, gvars)
    muika_dump.apply(maps, gvars)
    kumpei_boathouse.apply(maps, gvars)
    iaijutsu_advice.stage(maps)
    cakon_dock.stage(maps)
    cakon_monk.stage(maps)
    cakon_alley.stage(maps)
    snow_reeds.stage(maps)
    lion_toll.stage(maps)
    oracle_race.stage(maps)
    shrine_town.stage(maps)


def retain_coast(mid, fresh, previous):
    """Keep the installed coast extensions when replacing either parent map.

    The four cave maps, the two trails into them and their givers were added
    directly to map.json. gen_maps.make still ends at the old town limits.
    """
    anchors = {
        "M104": {94: "G2521"},
        "M202": {155: "G303",156: "G321",157: "G321",158: "G321"},
        "M130": {91: "G2526"},
        "M132": {92: "G2527"},
        "M470": {164: "M180", 165: "G1770", 166: "G1300", 167: "G1301", 168: "G2524"},
        "M630": {82: "M182", 83: "G1773", 84: "G1776"},
    }
    lion_road.retain(mid,fresh,previous)
    kamatori.retain(mid,fresh,previous)
    isawa_petition.retain(mid,fresh,previous)
    camellia_dawn.retain(mid,fresh,previous)
    torii_gift.retain(mid,fresh,previous)
    dream_estate.retain(mid,fresh,previous)
    kuzushi_seal.retain(mid,fresh,previous)
    sealed_library.retain(mid,fresh,previous)
    coast_scriptorium.retain(mid,fresh,previous)
    coast_tide.retain(mid,fresh,previous)
    cove_rope.retain(mid,fresh,previous)
    if mid=="M153" and previous:
        cellar_barrel.retain(fresh,previous)
    untouched_tea.retain(mid,fresh,previous)
    envoy_house.retain(mid,fresh,previous)
    lake_witnesses.retain(mid,fresh,previous)
    sober_by_dusk.retain(mid,fresh,previous)
    if mid=="M250":
        magonojo.retain(fresh,previous)
    if mid in hoju_history.EDITED:
        hoju_history.retain(mid,fresh,previous)
    if mid in hoju_study.EDITED:
        hoju_study.retain(mid,fresh,previous)
    if mid in ("M511","M512"):
        court_gallery.retain(mid,fresh,previous)
    if mid=="M511":
        jade_tanto.retain(fresh,previous)
    seal_dance.retain(mid,fresh,previous)
    if mid=="M511":
        history_dinner.retain(fresh,previous)
        sorrow_banner.retain(fresh,previous)
    if mid=="M513" and previous and sorrow_banner.STEP in str(previous["event"].get("#11#")):
        sorrow_banner.library(fresh)
    bushido_debate.retain(mid,fresh,previous)
    if mid == "M327":
        ushimo_house.retain(fresh,previous)
    if mid == "M202":
        pleasant_eaves.retain(fresh,previous)
    if mid == "M304" and previous is not None:
        silk_pier.retain(fresh, previous["event"])
        kumpei_boathouse.retain(fresh, previous["event"])
    if mid not in anchors or previous is None:
        return
    prior = previous["event"]
    if mid == "M630" and "G2402" in str(fresh.get("#82#")):
        # The generator allocates the barrel at 82. In shipped saves it is
        # 85, and 82 is the marsh trail. Keep both identities.
        if "#85#" in fresh or "G2402" not in str(prior.get("#85#")):
            raise ValueError("Check the Harbor Ward barrel and trail slots")
        fresh["#85#"] = fresh.pop("#82#")
    for n, identity in anchors[mid].items():
        eid = f"#{n}#"
        if identity in str(fresh.get(eid)):
            continue
        if eid in fresh or identity not in str(prior.get(eid)):
            raise ValueError(f"Check coast event {mid} {eid} ({identity}) before rebuilding")
        fresh[eid] = deepcopy(prior[eid])


def register(maps, root):
    project = Path(root)
    flags = project / "data/gvar.json"
    gvars = json.loads(flags.read_bytes())
    apply(maps, gvars)
    put(flags, json.dumps(gvars, ensure_ascii=False, indent=2).encode())
    write_objectives(project)
    kudo.write_room(project)
    dreaming_carp.write_box(project)
    megu_room.write_room(project)
    floating_flowers.write_rooms(project)
    willow_teahouse.write_room(project)
    kanemori_proposal.write_hat(project)
    last_hunt.write_room(project)
    wall_return.write_props(project)
    bent_sword.write_blades(project)
    poisoned_tea.write_kama(project)
    muika_dump.write_props(project)
    drop_soup_motion.write_props(project)
    cellar_barrel.write_props(project)
    quarry_motion.write_props(project)
    night_road.write_props(project)
    hoshi_roofs.write_props(project)
    egg_altar.write_props(project)
    egg_return.write_props(project)
    pup_den.write_props(project)
    pleasant_eaves.write_props(project)
    ushimo_house.write_props(project)
    court_frames.write_props(project)
    hoju_motion.write_props(project)
    magonojo_art.write_props(project)
    lion_road_art.write_props(project)
    kamatori_art.write_props(project)
    jade_ceremony.write_props(project)


def install(project=PROJECT):
    data = project / "data"
    files = [data / name for name in ("map.json", "gvar.json")]
    values = [json.loads(f.read_bytes()) for f in files]
    apply(*values)
    write_objectives(project)
    kudo.write_room(project)
    dreaming_carp.write_box(project)
    megu_room.write_room(project)
    floating_flowers.write_rooms(project)
    willow_teahouse.write_room(project)
    kanemori_proposal.write_hat(project)
    last_hunt.write_room(project)
    wall_return.write_props(project)
    bent_sword.write_blades(project)
    poisoned_tea.write_kama(project)
    muika_dump.write_props(project)
    drop_soup_motion.write_props(project)
    cellar_barrel.write_props(project)
    quarry_motion.write_props(project)
    night_road.write_props(project)
    hoshi_roofs.write_props(project)
    egg_altar.write_props(project)
    egg_return.write_props(project)
    pup_den.write_props(project)
    pleasant_eaves.write_props(project)
    ushimo_house.write_props(project)
    court_frames.write_props(project)
    hoju_motion.write_props(project)
    magonojo_art.write_props(project)
    lion_road_art.write_props(project)
    kamatori_art.write_props(project)
    jade_ceremony.write_props(project)
    for path, value in zip(files, values):
        put(path, json.dumps(value, ensure_ascii=False, indent=2).encode())


if __name__ == "__main__":
    install()
