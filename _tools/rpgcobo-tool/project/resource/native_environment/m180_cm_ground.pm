return {
modeldata = "m180_cm_ground.mdl"
bnd = [38.0, 4.492175102233887, 20.0, 38.0, 2.82749605178833, 20.0]
material = [
  {
    name = "crpe_m180_floor"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_m180_floor.png"
    texture1 = "tex/crpe_m180_floor_sfn.png"
    texture2 = "tex/crpe_m180_floor_sfs.png"
  }
  {
    name = "crpe_m180_rounded_ridge"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.9200
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/crpe_m180_rounded_ridge.png"
    texture1 = "tex/crpe_m180_rounded_ridge_n.png"
    texture2 = null
  }
  {
    name = "crpe_bell_cliff"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_bell_cliff.png"
    texture1 = "tex/sf_rock2_n.png"
    texture2 = "tex/sf_rock2_s.png"
  }
  {
    name = "crpe_bellmouth_recess_0"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_bellmouth_recess_0.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
  }
  {
    name = "crpe_bellmouth_recess_1"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_bellmouth_recess_1.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
  }
  {
    name = "crpe_bellmouth_recess_2"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_bellmouth_recess_2.png"
    texture1 = "tex/sf_rock3_n.png"
    texture2 = "tex/sf_rock3_s.png"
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
    name = "crpe_moss"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_moss.png"
    texture1 = "tex/sf_moss1_n.png"
    texture2 = "tex/sf_moss1_s.png"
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
    name = "crpe_boards"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_boards.png"
    texture1 = "tex/sf_wood1_n.png"
    texture2 = "tex/sf_wood1_s.png"
  }
  {
    name = "crpe_cedar_bark"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_cedar_bark.png"
    texture1 = "tex/sf_bark1_n.png"
    texture2 = "tex/sf_bark1_s.png"
  }
  {
    name = "crpe_wood_cut"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_wood_cut.png"
    texture1 = "tex/sf_wood2_n.png"
    texture2 = "tex/sf_wood2_s.png"
  }
  {
    name = "crpe_ivory"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/crpe_ivory.png"
    texture1 = "tex/sf_lacquer2_n.png"
    texture2 = "tex/sf_lacquer2_s.png"
  }
]
}
