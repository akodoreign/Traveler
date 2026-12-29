return {
modeldata = "m351_rs1_ground_rim.mdl"
bnd = [41.0, 1.25, 16.0, 41.0, 1.25, 16.0]
material = [
  {
    name = "rs1_earth"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_earth.png"
    texture1 = "tex/sf_earth0_n.png"
    texture2 = "tex/sf_earth0_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "rs1_meadow"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_meadow.png"
    texture1 = "tex/sf_grass0_n.png"
    texture2 = "tex/sf_grass0_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "castle_rs1_scorpion_floor"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/castle_rs1_scorpion_floor.png"
    texture1 = "tex/sf_floor2_n.png"
    texture2 = "tex/sf_floor2_s.png"
    texture3 = "tex/sf_ground.png"
  }
  {
    name = "rs1_rock_s"
    tec = "pbr.fringe"
    mtype = 0
    basecol = 0xffffffff
    rough = 1.0
    metal = 1.0
    mparam = 0xff000000
    texmap = 0x00020300
    texture0 = "tex/rs1_detail_rock.png"
    texture1 = "tex/sf_rock0_n.png"
    texture2 = "tex/sf_rock0_s.png"
    texture3 = "tex/sf_ground.png"
  }
]
}
