return {
modeldata = "m183_cm_ground.mdl"
bnd = [34.5, 2.781367540359497, 19.5, 34.5, 2.4011118412017822, 19.5]
material = [
  {
    name = "crpe_m183_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_m183_floor.png"
    texture1 = "tex/crpe_m183_floor_sfn.png"
    texture2 = "tex/crpe_m183_floor_sfs.png"
  }
  {
    name = "crpe_m183_rounded_ridge"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9200
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/crpe_m183_rounded_ridge.png"
    texture1 = "tex/crpe_m183_rounded_ridge_n.png"
    texture2 = null
  }
  {
    name = "crab_rich_lip"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crab_rich_lip.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
  {
    name = "crab_rich_recess"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crab_rich_recess.png"
    texture1 = "tex/sf_rock1_n.png"
    texture2 = "tex/sf_rock1_s.png"
  }
  {
    name = "crab_rich_depth"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/crab_rich_depth.png"
    texture1 = "tex/crpe_granite_normal.png"
    texture2 = null
  }
  {
    name = "crpe_basalt"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_basalt.png"
    texture1 = "tex/sf_rock1_n.png"
    texture2 = "tex/sf_rock1_s.png"
  }
  {
    name = "crpe_dark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_dark.png"
    texture1 = "tex/sf_rock2_n.png"
    texture2 = "tex/sf_rock2_s.png"
  }
  {
    name = "crpe_mineral"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9000
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/crpe_mineral.png"
    texture1 = "tex/crpe_granite_normal.png"
    texture2 = null
  }
  {
    name = "crpe_slate"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_slate.png"
    texture1 = "tex/sf_rock2_n.png"
    texture2 = "tex/sf_rock2_s.png"
  }
  {
    name = "crpe_cedar"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_cedar.png"
    texture1 = "tex/sf_wood0_n.png"
    texture2 = "tex/sf_wood0_s.png"
  }
  {
    name = "crpe_blue"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_blue.png"
    texture1 = "tex/sf_cloth1_n.png"
    texture2 = "tex/sf_cloth1_s.png"
  }
  {
    name = "crpe_red"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_red.png"
    texture1 = "tex/sf_lacquer0_n.png"
    texture2 = "tex/sf_lacquer0_s.png"
  }
  {
    name = "crpe_bronze"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_bronze.png"
    texture1 = "tex/sf_gold2_n.png"
    texture2 = "tex/sf_gold2_s.png"
  }
  {
    name = "crpe_iron"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_iron.png"
    texture1 = "tex/sf_iron1_n.png"
    texture2 = "tex/sf_iron1_s.png"
  }
  {
    name = "crpe_wet_lip"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_wet_lip.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
  {
    name = "crpe_fiber"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_fiber.png"
    texture1 = "tex/sf_cloth2_n.png"
    texture2 = "tex/sf_cloth2_s.png"
  }
]
}
